import csv
import json
import math
import random
import re
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
from sqlalchemy.orm import joinedload
from transformers import AutoModelForSequenceClassification, AutoTokenizer

from green_assessment import models
from green_assessment.services.uda_balanced_dataset import RANDOM_SEED
from green_assessment.services.uda_label_suggestions import suggest_label_for_chunk


RESEARCH_DIR = Path(__file__).resolve().parents[1]
EXPORT_DIR = RESEARCH_DIR / "private" / "datasets"
MODEL_DIR = RESEARCH_DIR.parent / "backend" / "green_assessment" / "models" / "uda_distilbert"
ML_OUTPUTS_DIR = RESEARCH_DIR / "private" / "predictions"

V1_BALANCED_DATASET = EXPORT_DIR / "uda_balanced_dataset.csv"
V1_PUBLIC_PREDICTIONS = ML_OUTPUTS_DIR / "uda_public_test_predictions.csv"

REAL_AUDIT_PATH = EXPORT_DIR / "uda_real_expansion_audit.csv"
REAL_CANDIDATES_PATH = EXPORT_DIR / "uda_real_expansion_candidates.csv"
REAL_DISAGREEMENTS_PATH = EXPORT_DIR / "uda_real_disagreements.csv"
V2_DATASET_PATH = EXPORT_DIR / "uda_v2_candidate_dataset.csv"
V2_TRAIN_PATH = EXPORT_DIR / "uda_v2_train.csv"
V2_VALIDATION_PATH = EXPORT_DIR / "uda_v2_validation.csv"
V2_TEST_PATH = EXPORT_DIR / "uda_v2_test.csv"
V2_STATS_PATH = EXPORT_DIR / "uda_v2_candidate_stats.json"

MODEL_BATCH_SIZE = 16
MAX_LENGTH = 256
TARGET_MIN_PER_CLASS = 40
MAX_PER_CLASS = 65
TIER_A_TARGET_PER_CLASS = 25
RICH_PUBLIC_LABELS = {"EE4", "EQ3", "EQ5"}
RICH_TIER_A_CAP = 12
# V1 is weak on public text and produces diffuse 45-way probabilities.
# A 0.20 softmax score is still far above random chance, but only qualifies
# when paired with high-confidence deterministic evidence and rule/model agreement.
MIN_MODEL_CONFIDENCE_FOR_TIER_A = 0.20
HIGH_RULE_CONFIDENCE = "high"

DATASET_FIELDNAMES = [
    "text",
    "label",
    "split",
    "source_type",
    "source_document",
    "source_folder",
    "page_number",
    "original_chunk_id",
    "is_synthetic",
    "label_source",
]

CANDIDATE_FIELDNAMES = [
    "original_chunk_id",
    "criterion",
    "text",
    "source_document",
    "source_folder",
    "page_number",
    "rule_label",
    "rule_confidence",
    "rule_reason",
    "rule_score",
    "rule_runner_up_label",
    "rule_runner_up_score",
    "rule_strong_phrases",
    "rule_conflicts",
    "model_label",
    "model_confidence",
    "agreement",
    "candidate_tier",
    "label_source",
    "verification_status",
    "text_quality_status",
    "proposed_training_use",
]

AUDIT_FIELDNAMES = [
    "criterion",
    "text",
    "source_document",
    "page_number",
    "rule_label",
    "rule_confidence",
    "rule_reason",
    "model_label",
    "model_confidence",
    "agreement",
    "candidate_tier",
    "proposed_training_use",
]

COMMON_STOPWORDS = {
    "the",
    "and",
    "for",
    "with",
    "from",
    "that",
    "this",
    "are",
    "was",
    "were",
    "will",
    "shall",
    "building",
    "system",
    "design",
    "project",
    "section",
    "report",
    "energy",
    "water",
}


def build_v2_candidate_dataset(db):
    rng = random.Random(RANDOM_SEED)
    labels = _labels(db)
    criteria = _criteria(db)
    chunks = _source_chunks(db)
    inspected_chunks = len(chunks)

    predictions = _predict_chunks(chunks)
    candidates, rejected = _mine_candidates(chunks, criteria, predictions)
    tier_a_selected, duplicate_removals = _select_tier_a(candidates, labels, rng)

    v1_rows = _read_csv(V1_BALANCED_DATASET)
    v2_rows = _build_v2_rows(db, labels, v1_rows, tier_a_selected, rng)
    _assign_splits(v2_rows, labels, rng)
    v2_rows = _remove_train_test_exact_duplicates(v2_rows)

    _write_csv(REAL_CANDIDATES_PATH, [row for row in candidates if row["candidate_tier"] in {"A", "B"}], CANDIDATE_FIELDNAMES)
    _write_csv(REAL_DISAGREEMENTS_PATH, [row for row in candidates if row["candidate_tier"] == "C"], CANDIDATE_FIELDNAMES)
    _write_real_audit(candidates, labels, rng)
    _write_dataset_exports(v2_rows)

    stats = _stats(
        labels=labels,
        inspected_chunks=inspected_chunks,
        candidates=candidates,
        selected_tier_a=tier_a_selected,
        v2_rows=v2_rows,
        rejected=rejected,
        duplicate_removals=duplicate_removals,
    )
    V2_STATS_PATH.write_text(json.dumps(stats, indent=2), encoding="utf-8")
    return stats


def _labels(db):
    return [criterion.criterion_code for criterion in _criteria(db)] + ["OTHER"]


def _criteria(db):
    return (
        db.query(models.UdaCriterion)
        .filter(models.UdaCriterion.framework == "UDA_BLUE_GREEN")
        .order_by(models.UdaCriterion.criterion_code)
        .all()
    )


def _source_chunks(db):
    return (
        db.query(models.DatasetSourceChunk)
        .options(joinedload(models.DatasetSourceChunk.source_document))
        .order_by(models.DatasetSourceChunk.id)
        .all()
    )


def _predict_chunks(chunks):
    tokenizer = AutoTokenizer.from_pretrained(MODEL_DIR)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL_DIR)
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model.to(device)
    model.eval()

    id2label = {int(key): value for key, value in model.config.id2label.items()}
    predictions = {}
    with torch.no_grad():
        for start in range(0, len(chunks), MODEL_BATCH_SIZE):
            batch = chunks[start : start + MODEL_BATCH_SIZE]
            encoded = tokenizer(
                [chunk.chunk_text for chunk in batch],
                truncation=True,
                padding=True,
                max_length=MAX_LENGTH,
                return_tensors="pt",
            )
            encoded = {key: value.to(device) for key, value in encoded.items()}
            logits = model(**encoded).logits.detach().cpu().numpy()
            probabilities = _softmax(logits)
            indices = probabilities.argmax(axis=1)
            confidences = probabilities.max(axis=1)
            for chunk, label_id, confidence in zip(batch, indices, confidences):
                predictions[chunk.id] = {
                    "model_label": id2label[int(label_id)],
                    "model_confidence": float(confidence),
                }
    return predictions


def _mine_candidates(chunks, criteria, predictions):
    candidates = []
    rejected = Counter()
    for chunk in chunks:
        if chunk.human_label and chunk.verification_status == "verified":
            rejected["already_verified"] += 1
            continue

        quality = _text_quality(chunk.chunk_text)
        if quality != "good":
            rejected[quality] += 1
            continue

        suggestion = suggest_label_for_chunk(chunk, criteria)
        prediction = predictions.get(chunk.id, {})
        model_label = prediction.get("model_label")
        model_confidence = prediction.get("model_confidence", 0.0)
        top_candidate = suggestion.candidates[0] if suggestion.candidates else None
        runner_up = suggestion.candidates[1] if len(suggestion.candidates) > 1 else None
        agreement = bool(suggestion.label and model_label and suggestion.label == model_label)

        strong_phrases = top_candidate.strong if top_candidate else []
        conflicts = top_candidate.conflicts if top_candidate else []
        tier = _candidate_tier(
            suggestion=suggestion,
            model_label=model_label,
            model_confidence=model_confidence,
            strong_phrases=strong_phrases,
            conflicts=conflicts,
        )
        if tier == "D":
            rejected["unusable_rule_or_model_signal"] += 1

        candidates.append(
            {
                "original_chunk_id": chunk.id,
                "criterion": suggestion.label or model_label or "",
                "text": chunk.chunk_text.strip(),
                "source_document": chunk.source_document.filename,
                "source_folder": chunk.source_folder,
                "page_number": chunk.page_number or "",
                "rule_label": suggestion.label or "",
                "rule_confidence": suggestion.confidence or "",
                "rule_reason": suggestion.reason or "",
                "rule_score": suggestion.score if suggestion.score is not None else "",
                "rule_runner_up_label": runner_up.label if runner_up else "",
                "rule_runner_up_score": runner_up.score if runner_up else "",
                "rule_strong_phrases": "; ".join(strong_phrases),
                "rule_conflicts": "; ".join(conflicts),
                "model_label": model_label or "",
                "model_confidence": round(model_confidence, 6),
                "agreement": "yes" if agreement else "no",
                "candidate_tier": tier,
                "label_source": "weak_rule_model_agreement" if tier == "A" else "rule_audit_candidate",
                "verification_status": "provisional" if tier == "A" else "need_specialist_review",
                "text_quality_status": quality,
                "proposed_training_use": "include_v2_candidate" if tier == "A" else "audit_only",
                "_norm": _normalize(chunk.chunk_text),
                "_group": f"public:{chunk.source_document.filename}",
            }
        )
    return candidates, dict(rejected)


def _candidate_tier(suggestion, model_label, model_confidence, strong_phrases, conflicts):
    if not suggestion.label:
        return "D"
    if suggestion.confidence != HIGH_RULE_CONFIDENCE:
        return "D"
    if not strong_phrases or conflicts:
        return "D"
    if model_label == suggestion.label and model_confidence >= MIN_MODEL_CONFIDENCE_FOR_TIER_A:
        return "A"
    if model_label and model_label != suggestion.label:
        return "C"
    return "B"


def _select_tier_a(candidates, labels, rng):
    selected = []
    removals = 0
    by_label = defaultdict(list)
    for row in candidates:
        if row["candidate_tier"] == "A" and row["rule_label"] in labels:
            by_label[row["rule_label"]].append(row)

    for label in labels:
        label_rows = by_label[label]
        rng.shuffle(label_rows)
        cap = RICH_TIER_A_CAP if label in RICH_PUBLIC_LABELS else TIER_A_TARGET_PER_CLASS
        label_selected = []
        for row in label_rows:
            if _is_near_duplicate(row, label_selected, threshold=0.84):
                removals += 1
                continue
            label_selected.append(row)
            if len(label_selected) >= cap:
                break
        selected.extend(label_selected)
    return selected, removals


def _build_v2_rows(db, labels, v1_rows, tier_a_rows, rng):
    rows_by_label = defaultdict(list)
    seen_public_chunk_ids = set()

    for chunk in _verified_chunks(db):
        if chunk.human_label not in labels:
            continue
        row = _public_dataset_row(
            text=chunk.chunk_text,
            label=chunk.human_label,
            source_document=chunk.source_document.filename,
            source_folder=chunk.source_folder,
            page_number=chunk.page_number,
            original_chunk_id=chunk.id,
            label_source="verified",
        )
        rows_by_label[row["label"]].append(row)
        seen_public_chunk_ids.add(str(chunk.id))

    for row in v1_rows:
        if row["source_type"] == "public_document":
            rows_by_label[row["label"]].append(_dataset_row_from_csv(row))
            if row.get("original_chunk_id"):
                seen_public_chunk_ids.add(str(row["original_chunk_id"]))

    for row in tier_a_rows:
        chunk_id = str(row["original_chunk_id"])
        if chunk_id in seen_public_chunk_ids:
            continue
        dataset_row = _public_dataset_row(
            text=row["text"],
            label=row["rule_label"],
            source_document=row["source_document"],
            source_folder=row["source_folder"],
            page_number=row["page_number"],
            original_chunk_id=row["original_chunk_id"],
            label_source="weak_rule_model_agreement",
        )
        rows_by_label[dataset_row["label"]].append(dataset_row)
        seen_public_chunk_ids.add(chunk_id)

    synthetic_by_label = defaultdict(list)
    for row in v1_rows:
        if row["source_type"] != "public_document":
            synthetic_by_label[row["label"]].append(_dataset_row_from_csv(row))

    final_rows = []
    for label in labels:
        public_rows = _diverse_downsample(_dedupe_by_text(rows_by_label[label]), MAX_PER_CLASS, rng)
        final_rows.extend(public_rows)
        gap = max(TARGET_MIN_PER_CLASS - len(public_rows), 0)
        if gap:
            final_rows.extend(_dedupe_by_text(synthetic_by_label[label])[:gap])
    return _dedupe_by_text(final_rows)


def _verified_chunks(db):
    return (
        db.query(models.DatasetSourceChunk)
        .options(joinedload(models.DatasetSourceChunk.source_document))
        .filter(models.DatasetSourceChunk.human_label.isnot(None))
        .filter(models.DatasetSourceChunk.verification_status == "verified")
        .order_by(models.DatasetSourceChunk.id)
        .all()
    )


def _public_dataset_row(text, label, source_document, source_folder, page_number, original_chunk_id, label_source):
    return {
        "text": text.strip(),
        "label": label,
        "split": "",
        "source_type": "public_document",
        "source_document": source_document,
        "source_folder": source_folder,
        "page_number": page_number or "",
        "original_chunk_id": original_chunk_id,
        "is_synthetic": False,
        "label_source": label_source,
        "_group": f"public:{source_document}",
        "_norm": _normalize(text),
    }


def _dataset_row_from_csv(row):
    result = {field: row.get(field, "") for field in DATASET_FIELDNAMES}
    result["is_synthetic"] = _as_bool(result["is_synthetic"])
    result["_group"] = (
        f"public:{result['source_document']}"
        if result["source_type"] == "public_document"
        else f"synthetic:{result['label']}:{result.get('label_source', '')}:{result.get('original_chunk_id', '')}:{result['text'][:30]}"
    )
    result["_norm"] = _normalize(result["text"])
    return result


def _assign_splits(rows, labels, rng):
    public_groups = sorted({row["_group"] for row in rows if row["source_type"] == "public_document"})
    rng.shuffle(public_groups)
    group_split = _split_names(public_groups)
    for row in rows:
        if row["source_type"] == "public_document":
            row["split"] = group_split.get(row["_group"], "train")

    synthetic_by_label = defaultdict(list)
    for row in rows:
        if row["source_type"] != "public_document":
            synthetic_by_label[row["label"]].append(row)
    for label in labels:
        label_rows = synthetic_by_label[label]
        counts = _desired_split_counts(len(label_rows))
        for index, row in enumerate(label_rows):
            if index < counts["train"]:
                row["split"] = "train"
            elif index < counts["train"] + counts["validation"]:
                row["split"] = "validation"
            else:
                row["split"] = "test"

    _ensure_test_coverage(rows, labels)


def _split_names(groups):
    counts = _desired_split_counts(len(groups))
    result = {}
    for index, group in enumerate(groups):
        if index < counts["train"]:
            result[group] = "train"
        elif index < counts["train"] + counts["validation"]:
            result[group] = "validation"
        else:
            result[group] = "test"
    return result


def _desired_split_counts(total):
    if total <= 0:
        return {"train": 0, "validation": 0, "test": 0}
    train = round(total * 0.70)
    validation = round(total * 0.15)
    test = total - train - validation
    if total >= 3:
        if validation == 0:
            validation = 1
            train -= 1
        if test == 0:
            test = 1
            train -= 1
    return {"train": max(train, 0), "validation": validation, "test": test}


def _ensure_test_coverage(rows, labels):
    for label in labels:
        label_rows = [row for row in rows if row["label"] == label]
        if any(row["split"] == "test" for row in label_rows):
            continue
        synthetic_train = next(
            (row for row in label_rows if row["split"] == "train" and row["source_type"] != "public_document"),
            None,
        )
        if synthetic_train:
            synthetic_train["split"] = "test"


def _remove_train_test_exact_duplicates(rows):
    train_texts = {_normalize(row["text"]) for row in rows if row["split"] == "train"}
    result = []
    for row in rows:
        if row["split"] == "test" and _normalize(row["text"]) in train_texts:
            continue
        result.append(row)
    return result


def _write_dataset_exports(rows):
    _write_csv(V2_DATASET_PATH, rows, DATASET_FIELDNAMES)
    _write_csv(V2_TRAIN_PATH, [row for row in rows if row["split"] == "train"], DATASET_FIELDNAMES)
    _write_csv(V2_VALIDATION_PATH, [row for row in rows if row["split"] == "validation"], DATASET_FIELDNAMES)
    _write_csv(V2_TEST_PATH, [row for row in rows if row["split"] == "test"], DATASET_FIELDNAMES)


def _write_real_audit(candidates, labels, rng):
    rows = []
    by_label = defaultdict(list)
    for row in candidates:
        if row["candidate_tier"] in {"A", "B"} and row["rule_label"]:
            by_label[row["rule_label"]].append(row)
    for label in labels:
        sample = by_label[label]
        rows.extend(rng.sample(sample, min(5, len(sample))) if len(sample) > 5 else sample)
    disagreements = [row for row in candidates if row["candidate_tier"] == "C"]
    rows.extend(rng.sample(disagreements, min(60, len(disagreements))) if len(disagreements) > 60 else disagreements)
    _write_csv(REAL_AUDIT_PATH, rows, AUDIT_FIELDNAMES)


def _stats(labels, inspected_chunks, candidates, selected_tier_a, v2_rows, rejected, duplicate_removals):
    tier_counts = Counter(row["candidate_tier"] for row in candidates)
    public_rows = [row for row in v2_rows if row["source_type"] == "public_document"]
    synthetic_rows = [row for row in v2_rows if row["source_type"] != "public_document"]
    split_counts = Counter(row["split"] for row in v2_rows)
    public_split_counts = Counter(row["split"] for row in public_rows)
    by_class = []
    for label in labels:
        label_rows = [row for row in v2_rows if row["label"] == label]
        by_class.append(
            {
                "label": label,
                "total": len(label_rows),
                "public": sum(1 for row in label_rows if row["source_type"] == "public_document"),
                "synthetic": sum(1 for row in label_rows if row["source_type"] != "public_document"),
                "train": sum(1 for row in label_rows if row["split"] == "train"),
                "validation": sum(1 for row in label_rows if row["split"] == "validation"),
                "test": sum(1 for row in label_rows if row["split"] == "test"),
            }
        )
    total = len(v2_rows)
    error_analysis = _public_error_analysis()
    return {
        "total_source_chunks_inspected": inspected_chunks,
        "tier_a_weak_agreement_count": tier_counts["A"],
        "tier_a_selected_for_v2": len(selected_tier_a),
        "tier_b_rule_audit_count": tier_counts["B"],
        "tier_c_disagreement_count": tier_counts["C"],
        "tier_d_unusable_count": tier_counts["D"],
        "rejected_unusable_count": sum(rejected.values()),
        "rejected_breakdown": dict(sorted(rejected.items())),
        "near_duplicate_removals": duplicate_removals,
        "total_v2_candidate_rows": total,
        "public_rows": len(public_rows),
        "synthetic_rows": len(synthetic_rows),
        "public_percentage": round((len(public_rows) / total) * 100, 2) if total else 0,
        "synthetic_percentage": round((len(synthetic_rows) / total) * 100, 2) if total else 0,
        "verified_public_labels": sum(1 for row in public_rows if row["label_source"] == "verified"),
        "tier_a_weak_agreement_examples": sum(1 for row in public_rows if row["label_source"] == "weak_rule_model_agreement"),
        "current_v1_public_examples": sum(1 for row in public_rows if row["label_source"] not in {"verified", "weak_rule_model_agreement"}),
        "per_class_distribution": by_class,
        "per_class_public_count": {item["label"]: item["public"] for item in by_class},
        "per_class_synthetic_count": {item["label"]: item["synthetic"] for item in by_class},
        "classes_with_zero_real_examples": [item["label"] for item in by_class if item["public"] == 0],
        "split_sizes": dict(split_counts),
        "public_split_counts": dict(public_split_counts),
        "source_document_leakage_count": _source_document_leakage_count(v2_rows),
        "validation": _validate(v2_rows, labels),
        "public_v1_error_analysis": error_analysis,
        "outputs": {
            "audit_csv": str(REAL_AUDIT_PATH),
            "full_candidate_csv": str(REAL_CANDIDATES_PATH),
            "disagreement_csv": str(REAL_DISAGREEMENTS_PATH),
            "v2_candidate_dataset": str(V2_DATASET_PATH),
            "v2_train": str(V2_TRAIN_PATH),
            "v2_validation": str(V2_VALIDATION_PATH),
            "v2_test": str(V2_TEST_PATH),
            "stats_json": str(V2_STATS_PATH),
        },
    }


def _public_error_analysis():
    if not V1_PUBLIC_PREDICTIONS.exists():
        return {"skipped": True, "reason": "V1 public prediction CSV not found."}
    rows = _read_csv(V1_PUBLIC_PREDICTIONS)
    incorrect = [row for row in rows if str(row.get("correct", "")).lower() != "true"]
    pair_counts = Counter((row["true_label"], row["predicted_label"]) for row in incorrect)
    analyses = []
    for (true_label, predicted_label), count in pair_counts.most_common(10):
        pair_rows = [row for row in incorrect if row["true_label"] == true_label and row["predicted_label"] == predicted_label]
        terms = _salient_terms(" ".join(row["text"] for row in pair_rows))
        analyses.append(
            {
                "true_label": true_label,
                "predicted_label": predicted_label,
                "count": count,
                "likely_confusing_terms": terms[:10],
                "sample_text": pair_rows[0]["text"][:400],
            }
        )
    return {"incorrect_count": len(incorrect), "top_confusion_pairs": analyses}


def _salient_terms(text):
    tokens = [
        token
        for token in re.findall(r"[a-zA-Z][a-zA-Z0-9/%.-]{2,}", text.lower())
        if token not in COMMON_STOPWORDS
    ]
    return [token for token, _ in Counter(tokens).most_common(20)]


def _validate(rows, labels):
    text_by_label = defaultdict(set)
    for row in rows:
        text_by_label[_normalize(row["text"])].add(row["label"])
    train_texts = {_normalize(row["text"]) for row in rows if row["split"] == "train"}
    test_texts = {_normalize(row["text"]) for row in rows if row["split"] == "test"}
    return {
        "expected_label_count": len(labels),
        "actual_label_count": len({row["label"] for row in rows}),
        "missing_labels": sorted(set(labels) - {row["label"] for row in rows}),
        "empty_text_count": sum(1 for row in rows if not row["text"].strip()),
        "cross_label_exact_duplicate_count": sum(1 for values in text_by_label.values() if len(values) > 1),
        "train_test_exact_duplicate_count": len(train_texts & test_texts),
        "missing_metadata_count": sum(1 for row in rows if not row["source_type"] or not row["label_source"]),
    }


def _source_document_leakage_count(rows):
    split_by_doc = defaultdict(set)
    for row in rows:
        if row["source_type"] == "public_document":
            split_by_doc[row["source_document"]].add(row["split"])
    return sum(1 for splits in split_by_doc.values() if "train" in splits and "test" in splits)


def _text_quality(text):
    stripped = text.strip()
    words = re.findall(r"[A-Za-z0-9%]+", stripped)
    if len(words) < 25:
        return "too_short"
    compact = "".join(stripped.split())
    if not compact:
        return "too_short"
    alpha_ratio = sum(1 for char in compact if char.isalpha()) / len(compact)
    if alpha_ratio < 0.45:
        return "ocr_or_table_noise"
    if re.search(r"(\.{4,}|_{4,}|-{4,})", stripped):
        return "navigation_or_toc_fragment"
    unique_ratio = len(set(word.lower() for word in words)) / len(words)
    if len(words) > 40 and unique_ratio < 0.28:
        return "repeated_fragment"
    return "good"


def _softmax(logits):
    shifted = logits - np.max(logits, axis=1, keepdims=True)
    exp = np.exp(shifted)
    return exp / np.sum(exp, axis=1, keepdims=True)


def _diverse_downsample(records, target, rng):
    if len(records) <= target:
        return records
    shuffled = records[:]
    rng.shuffle(shuffled)
    selected = []
    for row in shuffled:
        if not _is_near_duplicate(row, selected, threshold=0.84):
            selected.append(row)
        if len(selected) >= target:
            return selected
    return selected


def _is_near_duplicate(row, selected, threshold):
    tokens = _token_set(row["_norm"])
    for item in selected:
        if _jaccard(tokens, _token_set(item["_norm"])) > threshold:
            return True
    return False


def _dedupe_by_text(rows):
    seen = set()
    result = []
    for row in rows:
        normalized = _normalize(row["text"])
        if normalized in seen:
            continue
        seen.add(normalized)
        result.append(row)
    return result


def _write_csv(path, rows, fieldnames):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        for row in rows:
            writer.writerow({field: row.get(field, "") for field in fieldnames})


def _read_csv(path):
    with path.open("r", encoding="utf-8", newline="") as csv_file:
        return list(csv.DictReader(csv_file))


def _as_bool(value):
    return str(value).strip().lower() in {"true", "1", "yes"}


def _normalize(text):
    return re.sub(r"[^a-z0-9%]+", " ", str(text).lower()).strip()


def _token_set(text):
    return {token for token in text.split() if len(token) > 2}


def _jaccard(left, right):
    if not left or not right:
        return 0
    return len(left & right) / len(left | right)
