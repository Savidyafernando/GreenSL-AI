from green_assessment.database import Base, SessionLocal, engine, ensure_sqlite_schema
from green_assessment.services.uda_balanced_dataset import TARGET_PER_CLASS, build_balanced_dataset


def main():
    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    with SessionLocal() as db:
        stats = build_balanced_dataset(db, target_per_class=TARGET_PER_CLASS)

    print("UDA balanced hybrid dataset summary")
    print(f"Target per class: {stats['target_per_class']}")
    print(f"Total rows: {stats['total_dataset_size']}")
    print(f"Classes: {stats['number_of_classes']}")
    print(
        f"Public: {stats['public_count']} ({stats['public_percentage']}%) | "
        f"Synthetic: {stats['synthetic_count']} ({stats['synthetic_percentage']}%)"
    )
    print(f"Split sizes: {stats['split_sizes']}")
    print(f"Real test samples: {stats['real_test_samples']}")
    print(f"Synthetic test samples: {stats['synthetic_test_samples']}")
    print(f"Duplicate removals: {stats['duplicate_removals']}")
    print(
        "Synthetic near-duplicate removals: "
        f"{stats['synthetic_near_duplicate_removals']}"
    )
    print(
        "Synthetic semantic validation rejections: "
        f"{stats['semantic_validation_rejections']}"
    )
    print(
        "Synthetic cross-criterion conflict rejections: "
        f"{stats['cross_criterion_conflict_rejections']}"
    )
    print(
        "Label-code leakage before cleanup: "
        f"{stats['label_code_leakage_violations_before_cleanup']}"
    )
    print(
        "Label-code leakage after cleanup: "
        f"{stats['label_code_leakage_violations_after_cleanup']}"
    )
    print(
        "Artificial disclaimer phrases after cleanup: "
        f"{stats['artificial_disclaimer_phrase_count_after_cleanup']}"
    )
    print(
        "Classes with zero public examples: "
        + ", ".join(stats["classes_with_zero_public_examples"])
    )
    print("Most common synthetic prefixes:")
    for item in stats["common_synthetic_prefixes"][:5]:
        print(f"  {item['count']}: {item['text']}")
    print("Most common synthetic suffixes:")
    for item in stats["common_synthetic_suffixes"][:5]:
        print(f"  {item['count']}: {item['text']}")
    print("Class distribution:")
    for item in stats["class_distribution"]:
        print(
            f"  {item['label']}: total={item['total']}, public={item['public']}, "
            f"synthetic={item['guideline_derived']}, train={item['train']}, "
            f"validation={item['validation']}, test={item['test']}"
        )
    print("Validation:")
    for key, value in stats["validation"].items():
        print(f"  {key}: {value}")
    print("Outputs:")
    for key, value in stats["outputs"].items():
        print(f"  {key}: {value}")


if __name__ == "__main__":
    main()
