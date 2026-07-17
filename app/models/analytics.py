"""app/models/analytics.py"""
import uuid
from datetime import datetime, date
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Boolean, Integer, ForeignKey, DateTime, Date, Numeric, BigInteger, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class DailyPlatformMetric(Base):
    __tablename__ = "daily_platform_metrics"
    metric_date:       Mapped[date]     = mapped_column(Date, primary_key=True)
    dau:               Mapped[int]      = mapped_column(Integer, default=0, nullable=False)
    new_signups:       Mapped[int]      = mapped_column(Integer, default=0, nullable=False)
    new_subscribers:   Mapped[int]      = mapped_column(Integer, default=0, nullable=False)
    churned:           Mapped[int]      = mapped_column(Integer, default=0, nullable=False)
    total_messages:    Mapped[int]      = mapped_column(Integer, default=0, nullable=False)
    total_pts_used:    Mapped[int]      = mapped_column(BigInteger, default=0, nullable=False)
    api_cost_pkr:      Mapped[Decimal]  = mapped_column(Numeric(14, 2), default=0, nullable=False)
    revenue_pkr:       Mapped[Decimal]  = mapped_column(Numeric(14, 2), default=0, nullable=False)
    gross_margin_pkr:  Mapped[Decimal]  = mapped_column(Numeric(14, 2), default=0, nullable=False)
    active_subs:       Mapped[int]      = mapped_column(Integer, default=0, nullable=False)
    mrr_pkr:           Mapped[Decimal]  = mapped_column(Numeric(14, 2), default=0, nullable=False)
    created_at:        Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ABTest(Base):
    __tablename__ = "ab_tests"
    id:             Mapped[uuid.UUID]      = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name:           Mapped[str]            = mapped_column(String(200), unique=True, nullable=False)
    hypothesis:     Mapped[Optional[str]]  = mapped_column(String(500), nullable=True)
    variants:       Mapped[list]           = mapped_column(JSONB, nullable=False)
    target_metric:  Mapped[str]            = mapped_column(String(50), default="conversion_rate", nullable=False)
    status:         Mapped[str]            = mapped_column(String(20), default="draft", nullable=False)
    started_at:     Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    ended_at:       Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    winner_variant: Mapped[Optional[str]]  = mapped_column(String(50), nullable=True)
    created_at:     Mapped[datetime]       = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at:     Mapped[datetime]       = mapped_column(DateTime(timezone=True), nullable=False)


class ABTestAssignment(Base):
    __tablename__ = "ab_test_assignments"
    id:           Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    test_id:      Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("ab_tests.id"), nullable=False)
    user_id:      Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    variant:      Mapped[str]       = mapped_column(String(50), nullable=False)
    converted:    Mapped[bool]      = mapped_column(Boolean, default=False, nullable=False)
    converted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    assigned_at:  Mapped[datetime]  = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (UniqueConstraint("test_id", "user_id", name="uq_ab_test_user"),)
