from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

RiskCategory = Literal["Legal", "Financial", "Regulatory", "Operational", "Commercial", "Tax", "Compliance", "Other"]
RiskSeverity = Literal["High", "Medium", "Low"]
RiskStatus = Literal["Open", "Reviewed", "Accepted", "Mitigated"]


class RiskResponse(BaseModel):
    id: int
    deal_id: int
    document_id: int | None = None
    category: RiskCategory
    severity: RiskSeverity
    title: str
    description: str
    source_text: str
    source_reference: str | None = None
    analysis_confidence: Decimal | None = Field(default=None, ge=0, le=1)
    status: RiskStatus
    created_at: datetime
    updated_at: datetime
    document_filename: str | None = None

    model_config = ConfigDict(from_attributes=True)


class RiskListResponse(BaseModel):
    items: list[RiskResponse]
    total: int


class RiskUpdate(BaseModel):
    status: RiskStatus | None = None
    severity: RiskSeverity | None = None


class RiskDeleteResponse(BaseModel):
    success: bool
    message: str


class DocumentRiskAnalysisResponse(BaseModel):
    document_id: int
    risks_created: int
    risks_skipped: int
    status: str
    errors: list[str] = []


class DealRiskAnalysisResponse(BaseModel):
    deal_id: int
    documents_analyzed: int
    documents_failed: int
    risks_created: int
    risks_skipped: int
    errors: list[str] = []
