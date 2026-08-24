from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.database import get_db
from app.models.deal import Deal
from app.models.document import Document
from app.models.risk import Risk
from app.schemas.risk import (
    DealRiskAnalysisResponse,
    DocumentRiskAnalysisResponse,
    RiskDeleteResponse,
    RiskListResponse,
    RiskResponse,
    RiskUpdate,
)
from app.services.groq_service import GroqError
from app.services.ollama_service import OllamaError
from app.services.risk_service import ALLOWED_CATEGORIES, ALLOWED_SEVERITIES, RiskAnalysisError, RiskService

router = APIRouter(prefix="/risks", tags=["risks"])

VALID_STATUSES = {"Open", "Reviewed", "Accepted", "Mitigated"}


def _risk_response(risk: Risk) -> RiskResponse:
    return RiskResponse(
        id=risk.id,
        deal_id=risk.deal_id,
        document_id=risk.document_id,
        category=risk.category,
        severity=risk.severity,
        title=risk.title,
        description=risk.description,
        source_text=risk.source_text,
        source_reference=risk.source_reference,
        analysis_confidence=risk.analysis_confidence,
        status=risk.status,
        created_at=risk.created_at,
        updated_at=risk.updated_at,
        document_filename=risk.document.original_filename if risk.document else None,
    )


@router.post("/analyze/document/{document_id}", response_model=DocumentRiskAnalysisResponse)
def analyze_document(
    document_id: int,
    replace_existing: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> DocumentRiskAnalysisResponse:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")

    try:
        result = RiskService().analyze_document(db, document, replace_existing=replace_existing)
    except RiskAnalysisError as exc:
        if isinstance(exc.__cause__, (OllamaError, GroqError)):
            raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(exc)) from exc
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return DocumentRiskAnalysisResponse(
        document_id=document.id,
        risks_created=result.risks_created,
        risks_skipped=result.risks_skipped,
        status="completed" if not result.errors else "completed_with_errors",
        errors=result.errors,
    )


@router.post("/analyze/deal/{deal_id}", response_model=DealRiskAnalysisResponse)
def analyze_deal(
    deal_id: int,
    replace_existing: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> DealRiskAnalysisResponse:
    if not db.get(Deal, deal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found.")

    documents = db.scalars(
        select(Document).where(Document.deal_id == deal_id, Document.processing_status == "completed")
    ).all()
    if not documents:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="No eligible processed documents found for this deal.")

    service = RiskService()
    analyzed = 0
    failed = 0
    created = 0
    skipped = 0
    errors: list[str] = []
    for document in documents:
        try:
            result = service.analyze_document(db, document, replace_existing=replace_existing)
            analyzed += 1
            created += result.risks_created
            skipped += result.risks_skipped
            errors.extend(f"Document {document.id}: {error}" for error in result.errors)
        except RiskAnalysisError as exc:
            failed += 1
            errors.append(f"Document {document.id}: {exc}")

    return DealRiskAnalysisResponse(
        deal_id=deal_id,
        documents_analyzed=analyzed,
        documents_failed=failed,
        risks_created=created,
        risks_skipped=skipped,
        errors=errors,
    )


@router.get("/deal/{deal_id}", response_model=RiskListResponse)
def list_deal_risks(
    deal_id: int,
    severity: str | None = Query(default=None),
    category: str | None = Query(default=None),
    risk_status: str | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> RiskListResponse:
    if not db.get(Deal, deal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found.")
    if severity and severity not in ALLOWED_SEVERITIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid severity filter.")
    if category and category not in ALLOWED_CATEGORIES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid category filter.")
    if risk_status and risk_status not in VALID_STATUSES:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid status filter.")

    query = select(Risk).options(joinedload(Risk.document)).where(Risk.deal_id == deal_id)
    if severity:
        query = query.where(Risk.severity == severity)
    if category:
        query = query.where(Risk.category == category)
    if risk_status:
        query = query.where(Risk.status == risk_status)
    risks = db.scalars(query.order_by(Risk.created_at.desc())).all()
    return RiskListResponse(items=[_risk_response(risk) for risk in risks], total=len(risks))


@router.get("/{risk_id}", response_model=RiskResponse)
def get_risk(risk_id: int, db: Session = Depends(get_db)) -> RiskResponse:
    risk = db.scalar(select(Risk).options(joinedload(Risk.document)).where(Risk.id == risk_id))
    if not risk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Risk not found.")
    return _risk_response(risk)


@router.patch("/{risk_id}", response_model=RiskResponse)
def update_risk(risk_id: int, payload: RiskUpdate, db: Session = Depends(get_db)) -> RiskResponse:
    risk = db.scalar(select(Risk).options(joinedload(Risk.document)).where(Risk.id == risk_id))
    if not risk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Risk not found.")
    if payload.status is not None:
        risk.status = payload.status
    if payload.severity is not None:
        risk.severity = payload.severity
    risk.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(risk)
    return _risk_response(risk)


@router.delete("/{risk_id}", response_model=RiskDeleteResponse)
def delete_risk(risk_id: int, db: Session = Depends(get_db)) -> RiskDeleteResponse:
    risk = db.get(Risk, risk_id)
    if not risk:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Risk not found.")
    db.delete(risk)
    db.commit()
    return RiskDeleteResponse(success=True, message="Risk deleted.")
