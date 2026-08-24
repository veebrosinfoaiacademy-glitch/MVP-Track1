from __future__ import annotations

import json
from datetime import datetime

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.database import get_db
from app.models.deal import Deal
from app.models.document import Document
from app.models.financial_dataset import FinancialDataset
from app.schemas.financial import (
    DealFinancialOverviewResponse,
    DeleteFinancialDatasetResponse,
    FinancialColumnsResponse,
    FinancialComparisonResponse,
    FinancialDatasetListResponse,
    FinancialDatasetResponse,
    FinancialInsightResponse,
    FinancialMappingUpdate,
    FinancialPreviewResponse,
    FinancialSummaryResponse,
    FinancialTrendResponse,
)
from app.services.financial_analytics_service import FinancialAnalyticsError, FinancialAnalyticsService
from app.services.financial_data_service import FinancialDataError, FinancialDataService

router = APIRouter(prefix="/financials", tags=["financials"])


def _json(value: str | None) -> dict | None:
    if not value:
        return None
    return json.loads(value)


def _dataset_response(dataset: FinancialDataset) -> FinancialDatasetResponse:
    return FinancialDatasetResponse(
        id=dataset.id,
        deal_id=dataset.deal_id,
        document_id=dataset.document_id,
        filename=dataset.filename,
        original_filename=dataset.original_filename,
        file_type=dataset.file_type,
        processing_status=dataset.processing_status,
        error_message=dataset.error_message,
        row_count=dataset.row_count,
        sheet_count=dataset.sheet_count,
        column_metadata=_json(dataset.column_metadata),
        column_mapping=_json(dataset.column_mapping),
        uploaded_at=dataset.uploaded_at,
        processed_at=dataset.processed_at,
        created_at=dataset.created_at,
        updated_at=dataset.updated_at,
    )


def _dataset_or_404(db: Session, dataset_id: int) -> FinancialDataset:
    dataset = db.get(FinancialDataset, dataset_id)
    if not dataset:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Financial dataset not found.")
    return dataset


@router.post("/upload", response_model=FinancialDatasetResponse, status_code=status.HTTP_201_CREATED)
def upload_financial_dataset(
    deal_id: int = Form(...),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> FinancialDatasetResponse:
    if not db.get(Deal, deal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found.")
    try:
        dataset = FinancialDataService().create_from_upload(db, deal_id, file)
    except FinancialDataError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _dataset_response(dataset)


@router.post("/from-document/{document_id}", response_model=FinancialDatasetResponse, status_code=status.HTTP_201_CREATED)
def financial_dataset_from_document(document_id: int, db: Session = Depends(get_db)) -> FinancialDatasetResponse:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Document not found.")
    if document.file_type not in {"csv", "xlsx"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Only CSV and XLSX documents can become financial datasets.")
    try:
        dataset = FinancialDataService().create_from_document(db, document)
    except FinancialDataError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return _dataset_response(dataset)


@router.get("/deal/{deal_id}", response_model=FinancialDatasetListResponse)
def list_deal_financial_datasets(deal_id: int, db: Session = Depends(get_db)) -> FinancialDatasetListResponse:
    if not db.get(Deal, deal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found.")
    datasets = db.scalars(
        select(FinancialDataset).where(FinancialDataset.deal_id == deal_id).order_by(FinancialDataset.created_at.desc())
    ).all()
    return FinancialDatasetListResponse(items=[_dataset_response(dataset) for dataset in datasets], total=len(datasets))


@router.get("/deal/{deal_id}/overview", response_model=DealFinancialOverviewResponse)
def deal_financial_overview(deal_id: int, db: Session = Depends(get_db)) -> DealFinancialOverviewResponse:
    if not db.get(Deal, deal_id):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Deal not found.")
    datasets = db.scalars(select(FinancialDataset).where(FinancialDataset.deal_id == deal_id)).all()
    analytics = FinancialAnalyticsService()
    summaries = []
    available: set[str] = set()
    for dataset in datasets:
        mapping = analytics.mapping(dataset)
        available.update(field for field in mapping if field not in {"period", "company"})
        try:
            summary = analytics.summary(dataset)
            summaries.append(FinancialSummaryResponse(dataset_id=dataset.id, metrics=summary["metrics"], ratios=summary["ratios"]))
        except FinancialAnalyticsError:
            continue
    return DealFinancialOverviewResponse(deal_id=deal_id, datasets=len(datasets), available_metrics=sorted(available), summaries=summaries)


@router.get("/{dataset_id}", response_model=FinancialDatasetResponse)
def get_financial_dataset(dataset_id: int, db: Session = Depends(get_db)) -> FinancialDatasetResponse:
    return _dataset_response(_dataset_or_404(db, dataset_id))


@router.delete("/{dataset_id}", response_model=DeleteFinancialDatasetResponse)
def delete_financial_dataset(dataset_id: int, db: Session = Depends(get_db)) -> DeleteFinancialDatasetResponse:
    dataset = _dataset_or_404(db, dataset_id)
    try:
        FinancialDataService().delete_dataset_file_if_owned(dataset)
    except FinancialDataError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    db.delete(dataset)
    db.commit()
    return DeleteFinancialDatasetResponse(success=True, message="Financial dataset deleted.")


@router.get("/{dataset_id}/columns", response_model=FinancialColumnsResponse)
def financial_columns(dataset_id: int, db: Session = Depends(get_db)) -> FinancialColumnsResponse:
    dataset = _dataset_or_404(db, dataset_id)
    metadata = FinancialAnalyticsService().metadata(dataset)
    columns = [column["name"] for column in metadata.get("columns", [])]
    sheets = [sheet["sheet_name"] for sheet in metadata.get("sheets", [])]
    return FinancialColumnsResponse(dataset_id=dataset.id, columns=columns, column_metadata=metadata, sheets=sheets)


@router.patch("/{dataset_id}/mapping", response_model=FinancialDatasetResponse)
def update_financial_mapping(dataset_id: int, payload: FinancialMappingUpdate, db: Session = Depends(get_db)) -> FinancialDatasetResponse:
    dataset = _dataset_or_404(db, dataset_id)
    try:
        mapping = FinancialAnalyticsService().validate_mapping(dataset, payload.model_dump())
    except FinancialAnalyticsError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    dataset.column_mapping = json.dumps(mapping)
    dataset.updated_at = datetime.utcnow()
    db.commit()
    db.refresh(dataset)
    return _dataset_response(dataset)


@router.get("/{dataset_id}/preview", response_model=FinancialPreviewResponse)
def financial_preview(
    dataset_id: int,
    limit: int = Query(default_factory=lambda: get_settings().financial_preview_default_limit, ge=1),
    offset: int = Query(default=0, ge=0),
    sheet_name: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> FinancialPreviewResponse:
    dataset = _dataset_or_404(db, dataset_id)
    limit = min(limit, get_settings().financial_preview_max_limit)
    try:
        preview = FinancialAnalyticsService().preview(dataset, limit=limit, offset=offset, sheet_name=sheet_name)
    except (FinancialAnalyticsError, FinancialDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return FinancialPreviewResponse(dataset_id=dataset.id, limit=limit, offset=offset, sheet_name=sheet_name, **preview)


@router.get("/{dataset_id}/summary", response_model=FinancialSummaryResponse)
def financial_summary(dataset_id: int, db: Session = Depends(get_db)) -> FinancialSummaryResponse:
    dataset = _dataset_or_404(db, dataset_id)
    try:
        summary = FinancialAnalyticsService().summary(dataset)
    except (FinancialAnalyticsError, FinancialDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return FinancialSummaryResponse(dataset_id=dataset.id, metrics=summary["metrics"], ratios=summary["ratios"])


@router.get("/{dataset_id}/trends", response_model=FinancialTrendResponse)
def financial_trends(dataset_id: int, metric: str = Query(default="revenue"), db: Session = Depends(get_db)) -> FinancialTrendResponse:
    dataset = _dataset_or_404(db, dataset_id)
    try:
        data = FinancialAnalyticsService().trend(dataset, metric)
    except (FinancialAnalyticsError, FinancialDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return FinancialTrendResponse(dataset_id=dataset.id, metric=metric, data=data)


@router.get("/{dataset_id}/comparison", response_model=FinancialComparisonResponse)
def financial_comparison(dataset_id: int, db: Session = Depends(get_db)) -> FinancialComparisonResponse:
    dataset = _dataset_or_404(db, dataset_id)
    try:
        companies = FinancialAnalyticsService().comparison(dataset)
    except (FinancialAnalyticsError, FinancialDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return FinancialComparisonResponse(dataset_id=dataset.id, companies=companies)


@router.get("/{dataset_id}/insights", response_model=FinancialInsightResponse)
def financial_insights(dataset_id: int, db: Session = Depends(get_db)) -> FinancialInsightResponse:
    dataset = _dataset_or_404(db, dataset_id)
    try:
        insights = FinancialAnalyticsService().insights(dataset)
    except (FinancialAnalyticsError, FinancialDataError) as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return FinancialInsightResponse(dataset_id=dataset.id, insights=insights)
