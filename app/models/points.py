import uuid
from datetime import datetime, date
from typing import Optional
from sqlalchemy import String, Integer, ForeignKey, DateTime, Date, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class PointsBlock(Base, TimestampMixin):
    __tablename__ = "points_blocks"
    id:              Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:         Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    subscription_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=False)
    block_number:    Mapped[int]       = mapped_column(Integer, nullable=False)
    starts_at:       Mapped[datetime]  = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at:      Mapped[datetime]  = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    status:          Mapped[str]       = mapped_column(String(10), default="active", nullable=False)
    pts_granted:     Mapped[int]       = mapped_column(Integer, default=0, nullable=False)
    pts_used:        Mapped[int]       = mapped_column(Integer, default=0, nullable=False)
    pts_expired:     Mapped[int]       = mapped_column(Integer, default=0, nullable=False)


class PointsLedger(Base):
    __tablename__ = "points_ledger"
    id:               Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:          Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    delta:            Mapped[int]                = mapped_column(Integer, nullable=False)
    balance_after:    Mapped[int]                = mapped_column(Integer, nullable=False)
    entry_type:       Mapped[str]                = mapped_column(String(30), nullable=False, index=True)
    subscription_id:  Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=True)
    block_id:         Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("points_blocks.id"), nullable=True, index=True)
    topup_id:         Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), nullable=True)
    ai_usage_id:      Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), nullable=True)
    feature_usage_id: Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), nullable=True)
    refund_id:        Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), nullable=True)
    note:             Mapped[Optional[str]]      = mapped_column(String(500), nullable=True)
    created_at:       Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False, index=True)


class PointsGrantLog(Base):
    __tablename__ = "points_grant_log"
    id:             Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:        Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    subscription_id:Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=False)
    block_id:       Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("points_blocks.id"), nullable=False)
    grant_date:     Mapped[date]               = mapped_column(Date, nullable=False)
    points_granted: Mapped[int]                = mapped_column(Integer, nullable=False)
    job_run_id:     Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), nullable=True)
    created_at:     Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "grant_date", name="uq_grant_user_date"),)
