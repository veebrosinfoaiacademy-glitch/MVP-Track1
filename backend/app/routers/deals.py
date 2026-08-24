from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.company import Company
from app.models.deal import Deal
from app.models.document import Document
from app.schemas.deal import DealCreate, DealListResponse, DealMetrics, DealRead
from app.schemas.document import DocumentIndexResponse
from app.services.document_indexing_service import DocumentIndexingError, DocumentIndexingService

router = APIRouter(prefix="/deals", tags=["deals"])


def _get_or_create_company(db: Session, payload) -> Company:
    existing = db.scalar(select(Company).where(Company.name == payload.name))
    if existing:
        for field in ("industry", "country", "description"):
            value = getattr(payload, field)
            if value and not getattr(existing, field):
                setattr(existing, field, value)
        return existing

    company = Company(**payload.model_dump())
    db.add(company)
    db.flush()
    return company


@router.get("", response_model=DealListResponse)
def list_deals(
    db: Session = Depends(get_db),
    search: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
) -> DealListResponse:
    query = select(Deal).options(joinedload(Deal.acquirer), joinedload(Deal.target))
    count_query = select(func.count(Deal.id))

    filters = []
    if search:
        pattern = f"%{search}%"
        filters.append(
            or_(
                Deal.name.ilike(pattern),
                Deal.description.ilike(pattern),
                Deal.status.ilike(pattern),
            )
        )
    if status_filter:
        filters.append(Deal.status == status_filter)

    if filters:
        query = query.where(*filters)
        count_query = count_query.where(*filters)

    total = db.scalar(count_query) or 0
    deals = db.scalars(query.order_by(Deal.created_at.desc()).offset(offset).limit(limit)).all()
    return DealListResponse(items=deals, total=total)


@router.post("", response_model=DealRead, status_code=status.HTTP_201_CREATED)
def create_deal(payload: DealCreate, db: Session = Depends(get_db)) -> Deal:
    acquirer = _get_or_create_company(db, payload.acquirer)
    target = _get_or_create_company(db, payload.target)
    deal = Deal(
        **payload.model_dump(exclude={"acquirer", "target"}),
        acquirer_id=acquirer.id,
        target_id=target.id,
    )
    db.add(deal)
    db.commit()
    db.refresh(deal)
    return deal


@router.get("/metrics", response_model=DealMetrics)
def deal_metrics(db: Session = Depends(get_db)) -> DealMetrics:
    total = db.scalar(select(func.count(Deal.id))) or 0
    active = db.scalar(select(func.count(Deal.id)).where(Deal.status == "Active")) or 0
    completed = db.scalar(select(func.count(Deal.id)).where(Deal.status == "Completed")) or 0
    value = db.scalar(select(func.coalesce(func.sum(Deal.deal_value), 0))) or Decimal("0")
    return DealMetrics(
        total_deals=total,
        active_deals=active,
        completed_deals=completed,
        total_deal_value=value,
    )


@router.get("/{deal_id}", response_model=DealRead)
def get_deal(deal_id: int, db: Session = Depends(get_db)) -> Deal:
    deal = db.scalar(
        select(Deal)
        .options(joinedload(Deal.acquirer), joinedload(Deal.target))
        .where(Deal.id == deal_id)
    )
    if not deal:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")
    return deal


@router.post("/{deal_id}/index", response_model=list[DocumentIndexResponse])
def index_deal_documents(deal_id: int, db: Session = Depends(get_db)) -> list[DocumentIndexResponse]:
    if not db.get(Deal, deal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found")

    documents = db.scalars(select(Document).where(Document.deal_id == deal_id)).all()
    service = DocumentIndexingService()
    results: list[DocumentIndexResponse] = []
    for document in documents:
        try:
            chunk_count = service.index_document(db, document)
            db.refresh(document)
            results.append(
                DocumentIndexResponse(
                    document_id=document.id,
                    indexing_status=document.indexing_status,
                    indexed_at=document.indexed_at,
                    indexing_error=document.indexing_error,
                    chunk_count=chunk_count,
                    message=f"Indexed {chunk_count} chunks.",
                )
            )
        except DocumentIndexingError as exc:
            db.refresh(document)
            results.append(
                DocumentIndexResponse(
                    document_id=document.id,
                    indexing_status=document.indexing_status,
                    indexed_at=document.indexed_at,
                    indexing_error=document.indexing_error or str(exc),
                    chunk_count=0,
                    message=str(exc),
                )
            )
    return results
