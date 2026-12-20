from green_assessment.database import Base, SessionLocal, engine, ensure_sqlite_schema
from green_assessment.services.uda_provisional_labelling import create_provisional_labels


def main():
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    with SessionLocal() as db:
        summary = create_provisional_labels(db)

    print("UDA provisional labelling summary")
    print(f"Chunks scanned: {summary['chunks_scanned']}")
    print(f"Provisional UDA labels: {summary['provisional_uda_labels']}")
    print(f"Provisional OTHER: {summary['provisional_other']}")
    print(f"Verified labels: {summary['verified']}")
    print(f"Need review from specialist: {summary['need_specialist_review']}")
    print(f"Excluded: {summary['excluded']}")
    print(f"Preserved human labels: {summary['preserved_human_labels']}")
    print(f"Usable training candidates: {summary['training_candidates']}")
    print(f"Audit CSV: {summary['audit_csv_path']}")
    print(f"Training candidates CSV: {summary['training_candidates_csv_path']}")
    print("Class distribution:")
    for item in summary["class_distribution"]:
        print(
            f"  {item['label']}: provisional={item['provisional_count']}, "
            f"verified={item['verified_count']}, "
            f"training_candidates={item['training_candidate_count']}"
        )
    print(f"  OTHER: {summary['other_count']}")


if __name__ == "__main__":
    main()
