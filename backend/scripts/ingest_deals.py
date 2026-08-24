import argparse
from pathlib import Path

from app.database import Base, SessionLocal, engine
from app.models import Company, Deal  # noqa: F401
from app.services.ingestion import ingest_deals_csv


def main() -> None:
    parser = argparse.ArgumentParser(description="Import M&A deal data from a CSV file.")
    parser.add_argument("csv_path", type=Path)
    args = parser.parse_args()

    Base.metadata.create_all(bind=engine)
    with SessionLocal() as db:
        count = ingest_deals_csv(args.csv_path, db)
    print(f"Imported {count} deals")


if __name__ == "__main__":
    main()
