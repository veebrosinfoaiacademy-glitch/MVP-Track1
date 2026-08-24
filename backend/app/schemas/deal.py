from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.company import CompanyCreate, CompanyRead


class DealBase(BaseModel):
    name: str
    deal_value: Decimal | None = Field(default=None, ge=0)
    currency: str = "USD"
    announcement_date: date | None = None
    completion_date: date | None = None
    deal_type: str | None = None
    status: str = "Active"
    description: str | None = None


class DealCreate(DealBase):
    acquirer: CompanyCreate
    target: CompanyCreate


class DealRead(DealBase):
    id: int
    acquirer: CompanyRead
    target: CompanyRead
    created_at: datetime

    model_config = ConfigDict(from_attributes=True)


class DealListResponse(BaseModel):
    items: list[DealRead]
    total: int


class DealMetrics(BaseModel):
    total_deals: int
    active_deals: int
    completed_deals: int
    total_deal_value: Decimal
