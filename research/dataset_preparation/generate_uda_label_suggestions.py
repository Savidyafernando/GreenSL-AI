import argparse
import json

from green_assessment import models
from green_assessment.database import Base, SessionLocal, engine, ensure_sqlite_schema
from green_assessment.services.uda_label_suggestions import generate_suggestions


AUDIT_LABELS = ["EE4", "EQ3", "EQ4", "EQ6", "EE5", "EQ7"]


def main():
    parser = argparse.ArgumentParser(
        description="Generate deterministic UDA label suggestions for dataset chunks."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Regenerate suggestions for non-human-labelled chunks.",
    )
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    with SessionLocal() as db:
        summary = generate_suggestions(db, force=args.force)
        audit_samples = _audit_samples(db)

    print("UDA label suggestion summary")
    print(f"Chunks scanned: {summary['chunks_scanned']}")
    print(f"Suggestions generated: {summary['suggestions_generated']}")
    print(f"No suggestion: {summary['no_suggestion_count']}")
    print(f"Low confidence: {summary['low_confidence_count']}")
    print(f"Confidence distribution: {summary['confidence_distribution']}")
    print("Suggested label distribution:")
    for label, count in summary["suggested_label_distribution"].items():
        print(f"  {label}: {count}")

    print("\nAudit samples:")
    for label, samples in audit_samples.items():
        print(f"\n{label}")
        if not samples:
            print("  No samples")
            continue
        for sample in samples:
            print(f"  Chunk {sample['chunk_id']} | {sample['confidence']}")
            print(f"  Text: {_safe(sample['preview'])}")
            print(f"  Strong: {sample['strong']}")
            print(f"  Medium: {sample['medium']}")
            print(f"  Conflicts: {sample['conflicts']}")
            print(f"  Runner-up: {sample['runner_up']}")


def _audit_samples(db):
    samples_by_label = {}
    for label in AUDIT_LABELS:
        chunks = (
            db.query(models.DatasetSourceChunk)
            .filter(models.DatasetSourceChunk.suggested_label == label)
            .filter(models.DatasetSourceChunk.human_label.is_(None))
            .order_by(models.DatasetSourceChunk.id)
            .limit(5)
            .all()
        )
        samples_by_label[label] = [_format_sample(chunk) for chunk in chunks]
    return samples_by_label


def _format_sample(chunk):
    candidates = json.loads(chunk.suggestion_candidates_json or "[]")
    top = candidates[0] if candidates else {}
    runner_up = candidates[1] if len(candidates) > 1 else {}
    return {
        "chunk_id": chunk.id,
        "preview": " ".join(chunk.chunk_text.split())[:200],
        "suggested_label": chunk.suggested_label,
        "confidence": chunk.suggestion_confidence,
        "strong": top.get("strong", []),
        "medium": top.get("medium", []),
        "conflicts": top.get("conflicts", []),
        "runner_up": (
            f"{runner_up.get('label')} ({runner_up.get('score')})"
            if runner_up
            else "None"
        ),
    }


def _safe(value: str) -> str:
    return value.encode("cp1252", errors="replace").decode("cp1252")


if __name__ == "__main__":
    main()
