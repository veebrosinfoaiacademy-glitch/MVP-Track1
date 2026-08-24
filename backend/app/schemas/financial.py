from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field

CanonicalFinancialField = Literal[
    "period",
    "company",
    "revenue",
    "gross_profit",
    "operating_income",
    "net_income",
    "assets",
    "liabilities",
    "cash",
    "debt",
]


class FinancialDatasetResponse(BaseModel):
    id: int
    deal_id: int
    document_id: int | None = None
    filename: str
    original_filename: str
    file_type: str
    processing_status: str
    error_message: str | None = None
    row_count: int
    sheet_count: int
    column_metadata: dict | None = None
    column_mapping: dict[str, str] | None = None
    uploaded_at: datetime
    processed_at: datetime | None = None
    created_at: datetime
    updated_at: datetime

    model_config = ConfigDict(from_attributes=True)


class FinancialDatasetListResponse(BaseModel):
    items: list[FinancialDatasetResponse]
    total: int


class FinancialMappingUpdate(BaseModel):
    period: str | None = None
    company: str | None = None
    revenue: str | None = None
    gross_profit: str | None = None
    operating_income: str | None = None
    net_income: str | None = None
    assets: str | None = None
    liabilities: str | None = None
    cash: str | None = None
    debt: str | None = None


class FinancialColumnsResponse(BaseModel):
    dataset_id: int
    columns: list[str]
    column_metadata: dict
    sheets: list[str] = []


class FinancialPreviewResponse(BaseModel):
    dataset_id: int
    columns: list[str]
    rows: list[dict[str, Any]]
    total_rows: int
    limit: int
    offset: int
    sheet_name: str | None = None


class FinancialMetricStats(BaseModel):
    latest: float | None = None
    total: float | None = None
    average: float | None = None
    minimum: float | None = None
    maximum: float | None = None


class FinancialSummaryResponse(BaseModel):
    dataset_id: int
    metrics: dict[str, FinancialMetricStats | float | None]
    ratios: dict[str, float | None]


class FinancialTrendPoint(BaseModel):
    period: str
    value: float


class FinancialTrendResponse(BaseModel):
    dataset_id: int
    metric: str
    data: list[FinancialTrendPoint]


class FinancialComparisonResponse(BaseModel):
    dataset_id: int
    companies: list[dict[str, float | str | None]]


class FinancialInsightResponse(BaseModel):
    dataset_id: int
    insights: list[str]


class DealFinancialOverviewResponse(BaseModel):
    deal_id: int
    datasets: int
    available_metrics: list[str]
    summaries: list[FinancialSummaryResponse]


class DeleteFinancialDatasetResponse(BaseModel):
    success: bool
    message: str
