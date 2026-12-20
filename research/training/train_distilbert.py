import csv
import json
import random
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np
import torch
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    precision_recall_fscore_support,
)
from torch.utils.data import Dataset
from transformers import (
    AutoModelForSequenceClassification,
    AutoTokenizer,
    EarlyStoppingCallback,
    Trainer,
    TrainingArguments,
)
from transformers.trainer_utils import get_last_checkpoint


MODEL_NAME = "distilbert-base-uncased"
SEED = 20260820
MAX_LENGTH = 256
TRAIN_BATCH_SIZE = 8
EVAL_BATCH_SIZE = 8
LEARNING_RATE = 2e-5
EPOCHS = 4
WEIGHT_DECAY = 0.01

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BACKEND_DIR / "private" / "datasets"
OUTPUT_DIR = BACKEND_DIR / "ml_outputs"
MODEL_DIR = BACKEND_DIR / "models" / "uda_distilbert"
TRAIN_CSV = DATASET_DIR / "uda_train.csv"
VALIDATION_CSV = DATASET_DIR / "uda_validation.csv"
TEST_CSV = DATASET_DIR / "uda_test.csv"


class UdaTextDataset(Dataset):
    def __init__(self, rows, tokenizer, label2id):
        self.rows = rows
        self.tokenizer = tokenizer
        self.label2id = label2id

    def __len__(self):
        return len(self.rows)

    def __getitem__(self, index):
        row = self.rows[index]
        encoding = self.tokenizer(
            row["text"],
            truncation=True,
            max_length=MAX_LENGTH,
            padding="max_length",
            return_tensors="pt",
        )
        item = {key: value.squeeze(0) for key, value in encoding.items()}
        item["labels"] = torch.tensor(self.label2id[row["label"]], dtype=torch.long)
        return item


def main():
    start_time = time.time()
    set_seed(SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    train_rows = load_csv(TRAIN_CSV)
    validation_rows = load_csv(VALIDATION_CSV)
    test_rows = load_csv(TEST_CSV)
    labels = stable_labels(train_rows, validation_rows, test_rows)
    label2id = {label: index for index, label in enumerate(labels)}
    id2label = {index: label for label, index in label2id.items()}

    validate_datasets(train_rows, validation_rows, test_rows, label2id)
    device_info = get_device_info()
    print(f"Device: {device_info['device']}")
    if device_info["gpu_name"]:
        print(f"GPU: {device_info['gpu_name']}")
    else:
        print("WARNING: CUDA is unavailable. Training will run on CPU and may be slow.")
    print(f"Training rows: {len(train_rows)}")
    print(f"Validation rows: {len(validation_rows)}")
    print(f"Test rows: {len(test_rows)}")
    print(f"Number of labels: {len(labels)}")

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, use_fast=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=len(labels),
        id2label=id2label,
        label2id=label2id,
    )

    train_dataset = UdaTextDataset(train_rows, tokenizer, label2id)
    validation_dataset = UdaTextDataset(validation_rows, tokenizer, label2id)
    test_dataset = UdaTextDataset(test_rows, tokenizer, label2id)

    training_args = make_training_args(device_info)
    trainer = Trainer(
        model=model,
        args=training_args,
        train_dataset=train_dataset,
        eval_dataset=validation_dataset,
        processing_class=tokenizer,
        compute_metrics=lambda prediction: compute_metrics(prediction, labels),
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)],
    )

    resume_checkpoint = get_last_checkpoint(str(OUTPUT_DIR / "trainer_checkpoints"))
    if resume_checkpoint:
        print(f"Resuming training from checkpoint: {resume_checkpoint}")

    train_result = trainer.train(resume_from_checkpoint=resume_checkpoint)
    epochs_completed = float(train_result.metrics.get("epoch", EPOCHS))
    best_checkpoint = trainer.state.best_model_checkpoint
    print(f"Best checkpoint: {best_checkpoint}")

    trainer.save_model(MODEL_DIR)
    tokenizer.save_pretrained(MODEL_DIR)
    save_label_mapping(MODEL_DIR, label2id, id2label)

    validation_metrics = trainer.evaluate(validation_dataset)
    print_metrics("Validation", validation_metrics)

    full_test = evaluate_subset(trainer, test_dataset, test_rows, labels, "all")
    public_rows, public_indices = subset_rows(test_rows, lambda row: row["source_type"] == "public_document")
    synthetic_rows, synthetic_indices = subset_rows(test_rows, lambda row: row["source_type"] != "public_document")
    public_test = evaluate_indices(trainer, test_rows, test_dataset, public_indices, labels, "public")
    synthetic_test = evaluate_indices(trainer, test_rows, test_dataset, synthetic_indices, labels, "synthetic")

    all_predictions = full_test["predictions"]
    export_predictions(OUTPUT_DIR / "uda_all_test_predictions.csv", test_rows, all_predictions, labels)
    export_predictions(
        OUTPUT_DIR / "uda_public_test_predictions.csv",
        public_rows,
        [all_predictions[index] for index in public_indices],
        labels,
    )
    export_confusion_matrix(
        OUTPUT_DIR / "uda_confusion_matrix.csv",
        full_test["true_ids"],
        full_test["predicted_ids"],
        labels,
    )

    report = classification_report(
        full_test["true_ids"],
        full_test["predicted_ids"],
        labels=list(range(len(labels))),
        target_names=labels,
        output_dict=True,
        zero_division=0,
    )
    top_classes, bottom_classes = class_performance(report)
    confusion_pairs = common_confusions(full_test["true_ids"], full_test["predicted_ids"], labels)
    baseline = keyword_baseline_public_accuracy(public_rows)

    duration_seconds = round(time.time() - start_time, 2)
    results = {
        "model_name": MODEL_NAME,
        "training_parameters": {
            "max_length": MAX_LENGTH,
            "train_batch_size": TRAIN_BATCH_SIZE,
            "eval_batch_size": EVAL_BATCH_SIZE,
            "learning_rate": LEARNING_RATE,
            "epochs": EPOCHS,
            "weight_decay": WEIGHT_DECAY,
            "seed": SEED,
            "fp16": bool(device_info["cuda"]),
        },
        "device": device_info,
        "epochs_completed": epochs_completed,
        "best_checkpoint": best_checkpoint,
        "best_validation_metric": trainer.state.best_metric,
        "validation_metrics": normalize_metric_keys(validation_metrics),
        "overall_test_metrics": full_test["metrics"],
        "public_only_test_metrics": public_test["metrics"],
        "synthetic_only_test_metrics": synthetic_test["metrics"],
        "keyword_baseline_public": baseline,
        "class_count": len(labels),
        "train_size": len(train_rows),
        "validation_size": len(validation_rows),
        "test_size": len(test_rows),
        "top_5_f1_classes": top_classes,
        "bottom_5_f1_classes": bottom_classes,
        "common_confusion_pairs": confusion_pairs,
        "training_duration_seconds": duration_seconds,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "model_save_path": str(MODEL_DIR),
        "outputs": {
            "results_json": str(OUTPUT_DIR / "uda_training_results.json"),
            "confusion_matrix_csv": str(OUTPUT_DIR / "uda_confusion_matrix.csv"),
            "all_test_predictions": str(OUTPUT_DIR / "uda_all_test_predictions.csv"),
            "public_test_predictions": str(OUTPUT_DIR / "uda_public_test_predictions.csv"),
        },
    }
    (OUTPUT_DIR / "uda_training_results.json").write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    reload_check(MODEL_DIR)
    print_summary(results)


def load_csv(path):
    with path.open("r", encoding="utf-8", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def stable_labels(*datasets):
    labels = sorted({row["label"] for rows in datasets for row in rows if row["label"]})
    if "OTHER" in labels:
        labels = [label for label in labels if label != "OTHER"] + ["OTHER"]
    return labels


def validate_datasets(train_rows, validation_rows, test_rows, label2id):
    for name, rows in [("train", train_rows), ("validation", validation_rows), ("test", test_rows)]:
        if any(not row["text"].strip() for row in rows):
            raise ValueError(f"{name} contains empty text.")
        unknown = {row["label"] for row in rows if row["label"] not in label2id}
        if unknown:
            raise ValueError(f"{name} contains unknown labels: {sorted(unknown)}")
    for name, rows in [("train", train_rows), ("validation", validation_rows), ("test", test_rows)]:
        count = len({row["label"] for row in rows})
        if count != 45:
            raise ValueError(f"{name} should contain 45 labels, found {count}.")
    train_texts = {row["text"].strip().lower() for row in train_rows}
    validation_texts = {row["text"].strip().lower() for row in validation_rows}
    test_texts = {row["text"].strip().lower() for row in test_rows}
    if train_texts & test_texts:
        raise ValueError("Train and test contain exact text overlap.")
    if validation_texts & test_texts:
        raise ValueError("Validation and test contain exact text overlap.")


def get_device_info():
    cuda = torch.cuda.is_available()
    return {
        "cuda": cuda,
        "device": "cuda" if cuda else "cpu",
        "gpu_name": torch.cuda.get_device_name(0) if cuda else None,
    }


def make_training_args(device_info):
    common = dict(
        output_dir=str(OUTPUT_DIR / "trainer_checkpoints"),
        num_train_epochs=EPOCHS,
        per_device_train_batch_size=TRAIN_BATCH_SIZE,
        per_device_eval_batch_size=EVAL_BATCH_SIZE,
        learning_rate=LEARNING_RATE,
        weight_decay=WEIGHT_DECAY,
        seed=SEED,
        fp16=bool(device_info["cuda"]),
        logging_steps=20,
        save_total_limit=2,
        load_best_model_at_end=True,
        metric_for_best_model="eval_macro_f1",
        greater_is_better=True,
        gradient_accumulation_steps=1,
        report_to=[],
    )
    try:
        return TrainingArguments(
            **common,
            eval_strategy="epoch",
            save_strategy="epoch",
        )
    except TypeError:
        return TrainingArguments(
            **common,
            evaluation_strategy="epoch",
            save_strategy="epoch",
        )


def compute_metrics(prediction, labels):
    logits, true_ids = prediction
    predicted_ids = np.argmax(logits, axis=1)
    precision, recall, macro_f1, _ = precision_recall_fscore_support(
        true_ids,
        predicted_ids,
        average="macro",
        zero_division=0,
    )
    weighted_f1 = precision_recall_fscore_support(
        true_ids,
        predicted_ids,
        average="weighted",
        zero_division=0,
    )[2]
    return {
        "accuracy": accuracy_score(true_ids, predicted_ids),
        "macro_precision": precision,
        "macro_recall": recall,
        "macro_f1": macro_f1,
        "weighted_f1": weighted_f1,
    }


def evaluate_subset(trainer, dataset, rows, labels, name):
    output = trainer.predict(dataset)
    logits = output.predictions
    true_ids = output.label_ids
    predicted_ids = np.argmax(logits, axis=1)
    probabilities = softmax(logits)
    predictions = []
    for index, predicted_id in enumerate(predicted_ids):
        predictions.append(
            {
                "predicted_id": int(predicted_id),
                "confidence": float(np.max(probabilities[index])),
            }
        )
    metrics = metric_dict(true_ids, predicted_ids, labels, len(rows), name)
    return {
        "metrics": metrics,
        "true_ids": true_ids,
        "predicted_ids": predicted_ids,
        "predictions": predictions,
    }


def evaluate_indices(trainer, all_rows, all_dataset, indices, labels, name):
    if not indices:
        return {"metrics": metric_dict([], [], labels, 0, name)}
    subset = torch.utils.data.Subset(all_dataset, indices)
    subset_rows_data = [all_rows[index] for index in indices]
    return evaluate_subset(trainer, subset, subset_rows_data, labels, name)


def subset_rows(rows, predicate):
    selected = []
    indices = []
    for index, row in enumerate(rows):
        if predicate(row):
            selected.append(row)
            indices.append(index)
    return selected, indices


def metric_dict(true_ids, predicted_ids, labels, sample_count, name):
    if sample_count == 0:
        return {
            "subset": name,
            "sample_count": 0,
            "accuracy": 0,
            "macro_precision": 0,
            "macro_recall": 0,
            "macro_f1": 0,
            "weighted_f1": 0,
        }
    precision, recall, macro_f1, _ = precision_recall_fscore_support(
        true_ids,
        predicted_ids,
        average="macro",
        zero_division=0,
    )
    weighted_f1 = precision_recall_fscore_support(
        true_ids,
        predicted_ids,
        average="weighted",
        zero_division=0,
    )[2]
    return {
        "subset": name,
        "sample_count": sample_count,
        "accuracy": float(accuracy_score(true_ids, predicted_ids)),
        "macro_precision": float(precision),
        "macro_recall": float(recall),
        "macro_f1": float(macro_f1),
        "weighted_f1": float(weighted_f1),
    }


def export_predictions(path, rows, predictions, labels):
    with path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(
            csv_file,
            fieldnames=[
                "text",
                "true_label",
                "predicted_label",
                "confidence",
                "source_document",
                "page_number",
                "correct",
            ],
        )
        writer.writeheader()
        for row, prediction in zip(rows, predictions):
            predicted_label = labels[prediction["predicted_id"]]
            writer.writerow(
                {
                    "text": row["text"],
                    "true_label": row["label"],
                    "predicted_label": predicted_label,
                    "confidence": round(prediction["confidence"], 6),
                    "source_document": row["source_document"],
                    "page_number": row["page_number"],
                    "correct": row["label"] == predicted_label,
                }
            )


def export_confusion_matrix(path, true_ids, predicted_ids, labels):
    matrix = confusion_matrix(true_ids, predicted_ids, labels=list(range(len(labels))))
    with path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.writer(csv_file)
        writer.writerow(["true_label/predicted_label"] + labels)
        for label, row in zip(labels, matrix):
            writer.writerow([label] + row.tolist())


def softmax(logits):
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=1, keepdims=True)


def save_label_mapping(path, label2id, id2label):
    (path / "label2id.json").write_text(json.dumps(label2id, indent=2), encoding="utf-8")
    (path / "id2label.json").write_text(
        json.dumps({str(key): value for key, value in id2label.items()}, indent=2),
        encoding="utf-8",
    )


def class_performance(report):
    rows = []
    for label, metrics in report.items():
        if isinstance(metrics, dict) and "f1-score" in metrics:
            rows.append(
                {
                    "label": label,
                    "precision": metrics["precision"],
                    "recall": metrics["recall"],
                    "f1": metrics["f1-score"],
                    "support": metrics["support"],
                }
            )
    rows.sort(key=lambda item: (-item["f1"], item["label"]))
    return rows[:5], sorted(rows, key=lambda item: (item["f1"], item["label"]))[:5]


def common_confusions(true_ids, predicted_ids, labels):
    pairs = Counter()
    for true_id, predicted_id in zip(true_ids, predicted_ids):
        if int(true_id) != int(predicted_id):
            pairs[(labels[int(true_id)], labels[int(predicted_id)])] += 1
    return [
        {"true_label": true, "predicted_label": predicted, "count": count}
        for (true, predicted), count in pairs.most_common(10)
    ]


def keyword_baseline_public_accuracy(public_rows):
    try:
        from types import SimpleNamespace

        from green_assessment.database import SessionLocal
        from green_assessment import models
        from green_assessment.services.uda_label_suggestions import suggest_label_for_chunk

        db = SessionLocal()
        criteria = (
            db.query(models.UdaCriterion)
            .filter(models.UdaCriterion.framework == "UDA_BLUE_GREEN")
            .all()
        )
        correct = 0
        for row in public_rows:
            chunk = SimpleNamespace(
                chunk_text=row["text"],
                source_folder=row.get("source_folder") or "mixed_green_building_reports",
            )
            suggestion = suggest_label_for_chunk(chunk, criteria)
            correct += int(suggestion.label == row["label"])
        db.close()
        return {
            "sample_count": len(public_rows),
            "accuracy": correct / len(public_rows) if public_rows else 0,
            "note": "Existing deterministic suggestion engine evaluated on public test rows.",
        }
    except Exception as error:
        return {"skipped": True, "reason": str(error)}


def reload_check(path):
    AutoTokenizer.from_pretrained(path)
    AutoModelForSequenceClassification.from_pretrained(path)
    print(f"Reload check passed: {path}")


def normalize_metric_keys(metrics):
    return {key: float(value) if isinstance(value, (int, float, np.floating)) else value for key, value in metrics.items()}


def print_metrics(name, metrics):
    print(f"{name} metrics:")
    for key in ["eval_loss", "eval_accuracy", "eval_macro_f1", "eval_weighted_f1"]:
        if key in metrics:
            print(f"  {key}: {metrics[key]}")


def print_summary(results):
    print("Training complete")
    print(f"Duration seconds: {results['training_duration_seconds']}")
    print(f"Best validation macro F1: {results['best_validation_metric']}")
    print(f"Overall test: {results['overall_test_metrics']}")
    print(f"Public test: {results['public_only_test_metrics']}")
    print(f"Synthetic test: {results['synthetic_only_test_metrics']}")
    print(f"Model saved to: {results['model_save_path']}")
    print(f"Results JSON: {results['outputs']['results_json']}")


def set_seed(seed):
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


if __name__ == "__main__":
    main()
