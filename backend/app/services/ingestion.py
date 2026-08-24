from __future__ import annotations

import csv
from dataclasses import dataclass
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.company import Company
from app.models.deal import Deal


@dataclass(frozen=True)
class DealColumnMapping:
    deal_name: str = "deal_name"
    acquirer_name: str = "acquirer"
    target_name: str = "target"
    deal_value: str = "deal_value"
    currency: str = "currency"
    announcement_date: str = "announcement_date"
    completion_date: str = "completion_date"
    deal_type: str = "deal_type"
    status: str = "status"
    industry: str = "industry"
    country: str = "country"
    description: str = "description"


def _parse_decimal(value: str | None) -> Decimal | None:
    if not value:
        return None
    try:
        return Decimal(value.replace(",", "").strip())
    except (InvalidOperation, AttributeError):
        return None


def _parse_date(value: str | None) -> date | None:
    if not value:
        return None
    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%d/%m/%Y"):
        try:
            from datetime import datetime

            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def _company(db: Session, name: str, industry: str | None = None, country: str | None = None) -> Company:
    clean_name = name.strip()
    existing = db.scalar(select(Company).where(Company.name == clean_name))
    if existing:
        return existing
    company = Company(name=clean_name, industry=industry or None, country=country or None)
    db.add(company)
    db.flush()
    return company


def seed_sample_data(db: Session) -> int:
    if db.scalar(select(Deal.id).limit(1)):
        return 0

    rows = [
        {
            "deal_name": "Northstar Energy acquisition of HelioGrid",
            "acquirer": "Northstar Energy",
            "target": "HelioGrid",
            "deal_value": "1250000000",
            "currency": "USD",
            "announcement_date": "2026-02-11",
            "completion_date": "",
            "deal_type": "Acquisition",
            "status": "Active",
            "industry": "Renewable Energy",
            "country": "United States",
            "description": "Strategic acquisition to expand distributed solar and storage operations.",
        },
        {
            "deal_name": "Aster Bank merger with Finova Trust",
            "acquirer": "Aster Bank",
            "target": "Finova Trust",
            "deal_value": "860000000",
            "currency": "USD",
            "announcement_date": "2025-11-04",
            "completion_date": "2026-06-30",
            "deal_type": "Merger",
            "status": "Completed",
            "industry": "Financial Services",
            "country": "United States",
            "description": "Regional banking merger focused on commercial lending growth.",
        },
        {
            "deal_name": "MedCore purchase of Synapse Diagnostics",
            "acquirer": "MedCore",
            "target": "Synapse Diagnostics",
            "deal_value": "420000000",
            "currency": "USD",
            "announcement_date": "2026-05-18",
            "completion_date": "",
            "deal_type": "Asset Purchase",
            "status": "Active",
            "industry": "Healthcare",
            "country": "United States",
            "description": "Diagnostics platform acquisition pending regulatory review.",
        },
    ]
    return ingest_deals(rows, db)


def ingest_deals(rows: list[dict[str, str]], db: Session, mapping: DealColumnMapping | None = None) -> int:
    mapping = mapping or DealColumnMapping()
    created = 0

    for row in rows:
        deal_name = row.get(mapping.deal_name, "").strip()
        acquirer_name = row.get(mapping.acquirer_name, "").strip()
        target_name = row.get(mapping.target_name, "").strip()
        if not deal_name or not acquirer_name or not target_name:
            continue

        existing = db.scalar(select(Deal).where(Deal.name == deal_name))
        if existing:
            continue

        acquirer = _company(db, acquirer_name, row.get(mapping.industry), row.get(mapping.country))
        target = _company(db, target_name, row.get(mapping.industry), row.get(mapping.country))
        db.add(
            Deal(
                name=deal_name,
                acquirer_id=acquirer.id,
                target_id=target.id,
                deal_value=_parse_decimal(row.get(mapping.deal_value)),
                currency=row.get(mapping.currency) or "USD",
                announcement_date=_parse_date(row.get(mapping.announcement_date)),
                completion_date=_parse_date(row.get(mapping.completion_date)),
                deal_type=row.get(mapping.deal_type) or None,
                status=row.get(mapping.status) or "Active",
                description=row.get(mapping.description) or None,
            )
        )
        created += 1

    db.commit()
    return created


def ingest_deals_csv(path: Path, db: Session, mapping: DealColumnMapping | None = None) -> int:
    with path.open(newline="", encoding="utf-8") as handle:
        return ingest_deals(list(csv.DictReader(handle)), db, mapping)
