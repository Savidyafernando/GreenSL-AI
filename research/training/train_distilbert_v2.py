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
from torch.utils.data import DataLoader, Dataset, WeightedRandomSampler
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
EPOCHS = 5
WEIGHT_DECAY = 0.01
PUBLIC_SOURCE_WEIGHT = 3.0
SYNTHETIC_SOURCE_WEIGHT = 1.0

BACKEND_DIR = Path(__file__).resolve().parents[1]
DATASET_DIR = BACKEND_DIR / "private" / "datasets"
OUTPUT_DIR = BACKEND_DIR / "ml_outputs" / "v2"
MODEL_DIR = BACKEND_DIR / "models" / "uda_distilbert_v2"
V1_MODEL_DIR = BACKEND_DIR.parent / "backend" / "green_assessment" / "models" / "uda_distilbert"
V1_RESULTS_PATH = BACKEND_DIR / "results" / "v1" / "uda_training_results.json"
V1_PUBLIC_HOLDOUT_PATH = BACKEND_DIR / "private" / "predictions" / "uda_public_test_predictions.csv"
TRAIN_CSV = DATASET_DIR / "uda_v2_train.csv"
VALIDATION_CSV = DATASET_DIR / "uda_v2_validation.csv"
TEST_CSV = DATASET_DIR / "uda_v2_test.csv"

FOCUS_LABELS = ["OTHER", "EE1", "EE4", "EE5", "EQ5", "EQ6", "EQ7", "EQ3"]
KEY_CONFUSIONS = [
    ("EE1", "EQ7"),
    ("EE1", "EQ6"),
    ("EE1", "EQ5"),
    ("OTHER", "EE4"),
    ("EE4", "EQ3"),
]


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


class SourceAwareTrainer(Trainer):
    def get_train_dataloader(self):
        if self.train_dataset is None:
            raise ValueError("Trainer requires a train_dataset.")
        sampler = WeightedRandomSampler(
            weights=self.train_dataset.sample_weights,
            num_samples=len(self.train_dataset),
            replacement=True,
        )
        return DataLoader(
            self.train_dataset,
            batch_size=self.args.train_batch_size,
            sampler=sampler,
            collate_fn=self.data_collator,
            drop_last=self.args.dataloader_drop_last,
            num_workers=self.args.dataloader_num_workers,
            pin_memory=self.args.dataloader_pin_memory,
        )


class SourceAwareDataset(UdaTextDataset):
    def __init__(self, rows, tokenizer, label2id):
        super().__init__(rows, tokenizer, label2id)
        self.sample_weights = source_aware_weights(rows)


def main():
    start_time = time.time()
    set_seed(SEED)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    MODEL_DIR.mkdir(parents=True, exist_ok=True)

    train_rows = load_csv(TRAIN_CSV)
    validation_rows = load_csv(VALIDATION_CSV)
    test_rows = load_csv(TEST_CSV)
    v1_public_holdout_rows = load_v1_public_holdout(V1_PUBLIC_HOLDOUT_PATH)
    train_rows, train_holdout_overlap_removed = remove_holdout_overlap(
        train_rows, v1_public_holdout_rows
    )
    validation_rows, validation_holdout_overlap_removed = remove_holdout_overlap(
        validation_rows, v1_public_holdout_rows
    )
    label2id = json.loads((V1_MODEL_DIR / "label2id.json").read_text(encoding="utf-8"))
    labels = labels_from_mapping(label2id)
    id2label = {index: label for label, index in label2id.items()}

    validate_datasets(train_rows, validation_rows, test_rows, v1_public_holdout_rows, label2id)
    device_info = get_device_info()
    print_device_info(device_info)
    print(f"Training rows: {len(train_rows)}")
    print(f"Validation rows: {len(validation_rows)}")
    print(f"Test rows: {len(test_rows)}")
    print(f"Original V1 public holdout rows: {len(v1_public_holdout_rows)}")
    print(f"Removed V1 public holdout overlap from V2 train: {train_holdout_overlap_removed}")
    print(
        "Removed V1 public holdout overlap from V2 validation: "
        f"{validation_holdout_overlap_removed}"
    )
    print(f"Number of labels: {len(labels)}")
    print(
        "Source-aware sampler: public_document weight="
        f"{PUBLIC_SOURCE_WEIGHT}, synthetic weight={SYNTHETIC_SOURCE_WEIGHT}, "
        "class-frequency component clipped to 0.75-1.50."
    )

    tokenizer = AutoTokenizer.from_pretrained(MODEL_NAME, use_fast=True)
    model = AutoModelForSequenceClassification.from_pretrained(
        MODEL_NAME,
        num_labels=len(labels),
        id2label=id2label,
        label2id=label2id,
    )

    train_dataset = SourceAwareDataset(train_rows, tokenizer, label2id)
    validation_dataset = UdaTextDataset(validation_rows, tokenizer, label2id)
    test_dataset = UdaTextDataset(test_rows, tokenizer, label2id)
    holdout_dataset = UdaTextDataset(v1_public_holdout_rows, tokenizer, label2id)

    trainer = SourceAwareTrainer(
        model=model,
        args=make_training_args(device_info),
        train_dataset=train_dataset,
        eval_dataset=validation_dataset,
        processing_class=tokenizer,
        compute_metrics=lambda prediction: compute_metrics(prediction, labels),
        callbacks=[EarlyStoppingCallback(early_stopping_patience=2)],
    )

    previous_checkpoint = get_last_checkpoint(str(OUTPUT_DIR / "trainer_checkpoints"))
    if previous_checkpoint:
        print(
            "Existing V2 checkpoint found but ignored for a clean base-model run: "
            f"{previous_checkpoint}"
        )
    train_result = trainer.train(resume_from_checkpoint=None)
    epochs_completed = float(train_result.metrics.get("epoch", EPOCHS))
    best_checkpoint = trainer.state.best_model_checkpoint
    print(f"Best checkpoint: {best_checkpoint}")

    trainer.save_model(MODEL_DIR)
    tokenizer.save_pretrained(MODEL_DIR)
    save_label_mapping(MODEL_DIR, label2id, id2label)

    validation_metrics = trainer.evaluate(validation_dataset)
    full_test = evaluate_subset(trainer, test_dataset, test_rows, labels, "v2_all")
    public_rows, public_indices = subset_rows(test_rows, lambda row: row["source_type"] == "public_document")
    synthetic_rows, synthetic_indices = subset_rows(test_rows, lambda row: row["source_type"] != "public_document")
    public_test = evaluate_indices(trainer, test_rows, test_dataset, public_indices, labels, "v2_public")
    synthetic_test = evaluate_indices(trainer, test_rows, test_dataset, synthetic_indices, labels, "v2_synthetic")
    v1_holdout = evaluate_subset(trainer, holdout_dataset, v1_public_holdout_rows, labels, "v1_public_holdout")

    all_predictions = full_test["predictions"]
    public_predictions = [all_predictions[index] for index in public_indices]
    export_predictions(OUTPUT_DIR / "uda_v2_all_test_predictions.csv", test_rows, all_predictions, labels)
    export_predictions(OUTPUT_DIR / "uda_v2_public_test_predictions.csv", public_rows, public_predictions, labels)
    export_predictions(
        OUTPUT_DIR / "uda_v2_v1_public_holdout_predictions.csv",
        v1_public_holdout_rows,
        v1_holdout["predictions"],
        labels,
    )
    export_confusion_matrix(
        OUTPUT_DIR / "uda_v2_confusion_matrix.csv",
        full_test["true_ids"],
        full_test["predicted_ids"],
        labels,
    )

    full_report = classification_report(
        full_test["true_ids"],
        full_test["predicted_ids"],
        labels=list(range(len(labels))),
        target_names=labels,
        output_dict=True,
        zero_division=0,
    )
    holdout_report = classification_report(
        v1_holdout["true_ids"],
        v1_holdout["predicted_ids"],
        labels=list(range(len(labels))),
        target_names=labels,
        output_dict=True,
        zero_division=0,
    )
    top_classes, bottom_classes = class_performance(full_report)
    confusion_pairs = common_confusions(full_test["true_ids"], full_test["predicted_ids"], labels)
    holdout_confusions = common_confusions(v1_holdout["true_ids"], v1_holdout["predicted_ids"], labels)
    v1_results = load_v1_results()
    comparison = build_comparison(
        v1_results,
        full_test,
        public_test,
        synthetic_test,
        v1_holdout,
        holdout_report,
        labels,
    )
    comparison["v1_holdout_confusion_comparison"] = compare_key_confusions(
        V1_PUBLIC_HOLDOUT_PATH,
        v1_holdout["true_ids"],
        v1_holdout["predicted_ids"],
        labels,
    )
    comparison_path = OUTPUT_DIR / "uda_v1_v2_comparison.json"
    comparison_path.write_text(json.dumps(comparison, indent=2), encoding="utf-8")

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
            "source_aware_sampling": {
                "public_source_weight": PUBLIC_SOURCE_WEIGHT,
                "synthetic_source_weight": SYNTHETIC_SOURCE_WEIGHT,
                "class_frequency_component": "sqrt(avg_class_count/class_count), clipped 0.75-1.50",
                "row_duplication": False,
            },
        },
        "device": device_info,
        "epochs_completed": epochs_completed,
        "best_checkpoint": best_checkpoint,
        "best_validation_metric": trainer.state.best_metric,
        "validation_metrics": normalize_metric_keys(validation_metrics),
        "v2_overall_test_metrics": full_test["metrics"],
        "v2_public_only_test_metrics": public_test["metrics"],
        "v2_synthetic_only_test_metrics": synthetic_test["metrics"],
        "v2_on_original_v1_public_holdout_metrics": v1_holdout["metrics"],
        "v1_public_baseline_metrics": {
            "accuracy": 0.3065,
            "macro_f1": 0.2574,
            "rule_baseline_accuracy": 0.4677,
        },
        "class_count": len(labels),
        "train_size": len(train_rows),
        "validation_size": len(validation_rows),
        "test_size": len(test_rows),
        "v1_public_holdout_size": len(v1_public_holdout_rows),
        "v1_public_holdout_overlap_removed": {
            "train": train_holdout_overlap_removed,
            "validation": validation_holdout_overlap_removed,
        },
        "top_5_f1_classes": top_classes,
        "bottom_5_f1_classes": bottom_classes,
        "focus_class_performance": focus_class_performance(full_report),
        "common_confusion_pairs": confusion_pairs,
        "v1_public_holdout_confusion_pairs": holdout_confusions,
        "public_confidence_analysis": confidence_analysis(public_test["prediction_rows"]),
        "v1_holdout_confidence_analysis": confidence_analysis(v1_holdout["prediction_rows"]),
        "training_duration_seconds": duration_seconds,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "model_save_path": str(MODEL_DIR),
        "outputs": {
            "results_json": str(OUTPUT_DIR / "uda_v2_training_results.json"),
            "comparison_json": str(comparison_path),
            "confusion_matrix_csv": str(OUTPUT_DIR / "uda_v2_confusion_matrix.csv"),
            "all_test_predictions": str(OUTPUT_DIR / "uda_v2_all_test_predictions.csv"),
            "public_test_predictions": str(OUTPUT_DIR / "uda_v2_public_test_predictions.csv"),
            "v1_public_holdout_predictions": str(OUTPUT_DIR / "uda_v2_v1_public_holdout_predictions.csv"),
        },
    }
    (OUTPUT_DIR / "uda_v2_training_results.json").write_text(
        json.dumps(results, indent=2),
        encoding="utf-8",
    )

    reload_check(MODEL_DIR)
    print_summary(results)


def source_aware_weights(rows):
    class_counts = Counter(row["label"] for row in rows)
    avg_count = sum(class_counts.values()) / len(class_counts)
    weights = []
    for row in rows:
        source_weight = PUBLIC_SOURCE_WEIGHT if row["source_type"] == "public_document" else SYNTHETIC_SOURCE_WEIGHT
        class_component = (avg_count / class_counts[row["label"]]) ** 0.5
        class_component = min(max(class_component, 0.75), 1.50)
        weights.append(source_weight * class_component)
    return torch.DoubleTensor(weights)


def load_csv(path):
    with path.open("r", encoding="utf-8", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def load_v1_public_holdout(path):
    rows = []
    with path.open("r", encoding="utf-8", newline="") as csv_file:
        for row in csv.DictReader(csv_file):
            rows.append(
                {
                    "text": row["text"],
                    "label": row["true_label"],
                    "source_type": "public_document",
                    "source_document": row.get("source_document", ""),
                    "source_folder": "",
                    "page_number": row.get("page_number", ""),
                    "original_chunk_id": "",
                    "is_synthetic": "False",
                    "label_source": "v1_public_holdout_ground_truth",
                }
            )
    return rows


def remove_holdout_overlap(rows, holdout_rows):
    holdout_texts = {row["text"].strip().lower() for row in holdout_rows}
    filtered = [row for row in rows if row["text"].strip().lower() not in holdout_texts]
    return filtered, len(rows) - len(filtered)


def labels_from_mapping(label2id):
    return [label for label, _ in sorted(label2id.items(), key=lambda item: item[1])]


def validate_datasets(train_rows, validation_rows, test_rows, holdout_rows, label2id):
    for name, rows in [
        ("train", train_rows),
        ("validation", validation_rows),
        ("test", test_rows),
        ("v1_public_holdout", holdout_rows),
    ]:
        if any(not row["text"].strip() for row in rows):
            raise ValueError(f"{name} contains empty text.")
        unknown = {row["label"] for row in rows if row["label"] not in label2id}
        if unknown:
            raise ValueError(f"{name} contains unknown labels: {sorted(unknown)}")
    if len(label2id) != 45:
        raise ValueError(f"Expected 45 labels from V1 mapping, found {len(label2id)}.")
    train_texts = {row["text"].strip().lower() for row in train_rows}
    test_texts = {row["text"].strip().lower() for row in test_rows}
    if train_texts & test_texts:
        raise ValueError("V2 train and test contain exact text overlap.")


def get_device_info():
    cuda = torch.cuda.is_available()
    allocated_memory_mb = (
        round(torch.cuda.memory_allocated(0) / (1024 * 1024), 2) if cuda else 0
    )
    return {
        "torch_version": torch.__version__,
        "torch_cuda": torch.version.cuda,
        "cuda": cuda,
        "device": "cuda" if cuda else "cpu",
        "gpu_name": torch.cuda.get_device_name(0) if cuda else None,
        "allocated_gpu_memory_mb": allocated_memory_mb,
    }


def print_device_info(device_info):
    print(f"Torch: {device_info['torch_version']}")
    print(f"Torch CUDA runtime: {device_info['torch_cuda']}")
    print(f"CUDA available: {device_info['cuda']}")
    print(f"Device: {device_info['device']}")
    print(f"GPU: {device_info['gpu_name']}")
    print(f"Allocated GPU memory MB: {device_info['allocated_gpu_memory_mb']}")
    if not device_info["cuda"]:
        print("WARNING: CUDA is unavailable. V2 training will run on CPU.")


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
        return TrainingArguments(**common, eval_strategy="epoch", save_strategy="epoch")
    except TypeError:
        return TrainingArguments(**common, evaluation_strategy="epoch", save_strategy="epoch")


def compute_metrics(prediction, labels):
    logits, true_ids = prediction
    predicted_ids = np.argmax(logits, axis=1)
    precision, recall, macro_f1, _ = precision_recall_fscore_support(
        true_ids, predicted_ids, average="macro", zero_division=0
    )
    weighted_f1 = precision_recall_fscore_support(
        true_ids, predicted_ids, average="weighted", zero_division=0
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
    prediction_rows = []
    for index, predicted_id in enumerate(predicted_ids):
        confidence = float(np.max(probabilities[index]))
        predictions.append({"predicted_id": int(predicted_id), "confidence": confidence})
        prediction_rows.append(
            {
                "true_label": rows[index]["label"],
                "predicted_label": labels[int(predicted_id)],
                "confidence": confidence,
                "correct": rows[index]["label"] == labels[int(predicted_id)],
            }
        )
    return {
        "metrics": metric_dict(true_ids, predicted_ids, labels, len(rows), name),
        "true_ids": true_ids,
        "predicted_ids": predicted_ids,
        "predictions": predictions,
        "prediction_rows": prediction_rows,
    }


def evaluate_indices(trainer, all_rows, all_dataset, indices, labels, name):
    if not indices:
        return {
            "metrics": metric_dict([], [], labels, 0, name),
            "prediction_rows": [],
            "predictions": [],
        }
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
        true_ids, predicted_ids, average="macro", zero_division=0
    )
    weighted_f1 = precision_recall_fscore_support(
        true_ids, predicted_ids, average="weighted", zero_division=0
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
                    "source_document": row.get("source_document", ""),
                    "page_number": row.get("page_number", ""),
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


def build_comparison(v1_results, full_test, public_test, synthetic_test, holdout, holdout_report, labels):
    v1_public = v1_results.get("public_only_test_metrics", {})
    v1_overall = v1_results.get("overall_test_metrics", {})
    rule_baseline = v1_results.get("keyword_baseline_public", {})
    holdout_metrics = holdout["metrics"]
    return {
        "v1_overall_metrics": v1_overall,
        "v1_public_metrics": v1_public,
        "rule_baseline_public_accuracy": rule_baseline.get("accuracy", 0.4677),
        "v2_v2_test_metrics": full_test["metrics"],
        "v2_public_metrics": public_test["metrics"],
        "v2_synthetic_metrics": synthetic_test["metrics"],
        "v2_on_original_v1_public_holdout": holdout_metrics,
        "v1_vs_v2_original_public_holdout": {
            "v1_accuracy": v1_public.get("accuracy", 0.3065),
            "v1_macro_f1": v1_public.get("macro_f1", 0.2574),
            "v2_accuracy": holdout_metrics["accuracy"],
            "v2_macro_f1": holdout_metrics["macro_f1"],
            "accuracy_absolute_improvement": holdout_metrics["accuracy"] - v1_public.get("accuracy", 0.3065),
            "macro_f1_absolute_improvement": holdout_metrics["macro_f1"] - v1_public.get("macro_f1", 0.2574),
            "interpretation": (
                "V2 improved real-document generalisation on the original V1 public holdout."
                if holdout_metrics["macro_f1"] > v1_public.get("macro_f1", 0.2574)
                else "V2 did not improve real-document generalisation on the original V1 public holdout."
            ),
        },
        "holdout_focus_class_performance": focus_class_performance(holdout_report),
    }


def compare_key_confusions(v1_public_predictions_path, v2_true_ids, v2_predicted_ids, labels):
    v1_rows = load_csv(v1_public_predictions_path)
    v1_counts = Counter(
        (row["true_label"], row["predicted_label"])
        for row in v1_rows
        if str(row.get("correct", "")).lower() != "true"
    )
    v2_counts = Counter()
    for true_id, predicted_id in zip(v2_true_ids, v2_predicted_ids):
        if int(true_id) != int(predicted_id):
            v2_counts[(labels[int(true_id)], labels[int(predicted_id)])] += 1
    return [
        {
            "true_label": true,
            "predicted_label": predicted,
            "v1_count": v1_counts.get((true, predicted), 0),
            "v2_count": v2_counts.get((true, predicted), 0),
            "change": v2_counts.get((true, predicted), 0) - v1_counts.get((true, predicted), 0),
        }
        for true, predicted in KEY_CONFUSIONS
    ]


def confidence_analysis(prediction_rows):
    correct_confidences = [row["confidence"] for row in prediction_rows if row["correct"]]
    incorrect_confidences = [row["confidence"] for row in prediction_rows if not row["correct"]]
    thresholds = []
    total = len(prediction_rows)
    for threshold in [0.50, 0.60, 0.70, 0.80]:
        retained = [row for row in prediction_rows if row["confidence"] >= threshold]
        thresholds.append(
            {
                "threshold": threshold,
                "retained": len(retained),
                "coverage": len(retained) / total if total else 0,
                "accuracy": (
                    sum(1 for row in retained if row["correct"]) / len(retained)
                    if retained
                    else 0
                ),
            }
        )
    return {
        "sample_count": total,
        "mean_confidence_correct": float(np.mean(correct_confidences)) if correct_confidences else 0,
        "mean_confidence_incorrect": float(np.mean(incorrect_confidences)) if incorrect_confidences else 0,
        "thresholds": thresholds,
    }


def class_performance(report):
    rows = []
    for label, metrics in report.items():
        if isinstance(metrics, dict) and "f1-score" in metrics:
            rows.append(
                {
                    "label": label,
                    "precision": float(metrics["precision"]),
                    "recall": float(metrics["recall"]),
                    "f1": float(metrics["f1-score"]),
                    "support": float(metrics["support"]),
                }
            )
    rows.sort(key=lambda item: (-item["f1"], item["label"]))
    return rows[:5], sorted(rows, key=lambda item: (item["f1"], item["label"]))[:5]


def focus_class_performance(report):
    result = {}
    for label in FOCUS_LABELS:
        metrics = report.get(label, {})
        result[label] = {
            "precision": float(metrics.get("precision", 0)),
            "recall": float(metrics.get("recall", 0)),
            "f1": float(metrics.get("f1-score", 0)),
            "support": float(metrics.get("support", 0)),
        }
    return result


def common_confusions(true_ids, predicted_ids, labels):
    pairs = Counter()
    for true_id, predicted_id in zip(true_ids, predicted_ids):
        if int(true_id) != int(predicted_id):
            pairs[(labels[int(true_id)], labels[int(predicted_id)])] += 1
    return [
        {"true_label": true, "predicted_label": predicted, "count": count}
        for (true, predicted), count in pairs.most_common(15)
    ]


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


def reload_check(path):
    AutoTokenizer.from_pretrained(path)
    AutoModelForSequenceClassification.from_pretrained(path)
    print(f"Reload check passed: {path}")


def normalize_metric_keys(metrics):
    return {
        key: float(value) if isinstance(value, (int, float, np.floating)) else value
        for key, value in metrics.items()
    }


def load_v1_results():
    return json.loads(V1_RESULTS_PATH.read_text(encoding="utf-8"))


def print_summary(results):
    print("V2 training complete")
    print(f"Duration seconds: {results['training_duration_seconds']}")
    print(f"Best validation macro F1: {results['best_validation_metric']}")
    print(f"V2 overall test: {results['v2_overall_test_metrics']}")
    print(f"V2 public test: {results['v2_public_only_test_metrics']}")
    print(f"V2 synthetic test: {results['v2_synthetic_only_test_metrics']}")
    print(f"V2 on original V1 public holdout: {results['v2_on_original_v1_public_holdout_metrics']}")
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
