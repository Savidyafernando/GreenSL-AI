from green_assessment.database import SessionLocal
from research.dataset_preparation.uda_v2_dataset_expansion import build_v2_candidate_dataset


def main():
    db = SessionLocal()
    try:
        stats = build_v2_candidate_dataset(db)
    finally:
        db.close()

    print("UDA V2 candidate dataset summary")
    print(f"Source chunks inspected: {stats['total_source_chunks_inspected']}")
    print(f"Tier A weak agreement: {stats['tier_a_weak_agreement_count']}")
    print(f"Tier A selected for V2: {stats['tier_a_selected_for_v2']}")
    print(f"Tier B rule audit: {stats['tier_b_rule_audit_count']}")
    print(f"Tier C disagreements: {stats['tier_c_disagreement_count']}")
    print(f"Tier D unusable: {stats['tier_d_unusable_count']}")
    print(f"Near-duplicate removals: {stats['near_duplicate_removals']}")
    print(f"V2 rows: {stats['total_v2_candidate_rows']}")
    print(
        f"Public: {stats['public_rows']} ({stats['public_percentage']}%) | "
        f"Synthetic: {stats['synthetic_rows']} ({stats['synthetic_percentage']}%)"
    )
    print(f"Split sizes: {stats['split_sizes']}")
    print(f"Public split counts: {stats['public_split_counts']}")
    print(f"Source-document leakage count: {stats['source_document_leakage_count']}")
    print("Outputs:")
    for name, path in stats["outputs"].items():
        print(f"  {name}: {path}")


if __name__ == "__main__":
    main()
