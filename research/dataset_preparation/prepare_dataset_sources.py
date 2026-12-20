import argparse

from green_assessment.database import Base, SessionLocal, engine, ensure_sqlite_schema
from green_assessment.services.dataset_source_pipeline import prepare_dataset_sources


def main():
    parser = argparse.ArgumentParser(
        description="Prepare research dataset chunks from dataset_source_docs PDFs."
    )
    parser.add_argument(
        "--force",
        action="store_true",
        help="Re-extract and regenerate chunks even when source PDF hashes are unchanged.",
    )
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    with SessionLocal() as db:
        summary = prepare_dataset_sources(db, force=args.force)

    print("\nDataset source preparation summary")
    print(f"Documents found: {summary.documents_found}")
    print(f"Documents processed: {summary.documents_processed}")
    print(f"Documents skipped: {summary.documents_skipped}")
    print(f"Documents failed: {summary.documents_failed}")
    print(f"Total chunks generated: {summary.total_chunks_generated}")
    print(f"Extraction methods: {summary.extraction_methods}")
    print(f"CSV export path: {summary.csv_export_path}")
    print(f"Statistics: {summary.stats}")
    if summary.problematic_pdfs:
        print(f"Problematic PDFs: {summary.problematic_pdfs}")


if __name__ == "__main__":
    main()
