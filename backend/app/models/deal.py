from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Deal(Base):
    __tablename__ = "deals"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(255), index=True, nullable=False)
    acquirer_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    target_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), nullable=False)
    deal_value: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=True)
    currency: Mapped[str] = mapped_column(String(8), default="USD", nullable=False)
    announcement_date: Mapped[date] = mapped_column(Date, nullable=True)
    completion_date: Mapped[date] = mapped_column(Date, nullable=True)
    deal_type: Mapped[str] = mapped_column(String(80), nullable=True)
    status: Mapped[str] = mapped_column(String(40), default="Active", index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow, nullable=False)

    acquirer = relationship("Company", foreign_keys=[acquirer_id], back_populates="acquired_deals")
    target = relationship("Company", foreign_keys=[target_id], back_populates="target_deals")
    documents = relationship("Document", back_populates="deal", cascade="all, delete-orphan")
    risks = relationship("Risk", back_populates="deal", cascade="all, delete-orphan")
    financial_datasets = relationship("FinancialDataset", back_populates="deal", cascade="all, delete-orphan")
