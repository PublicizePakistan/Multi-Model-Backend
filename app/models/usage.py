import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Boolean, Integer, ForeignKey, DateTime, Numeric, SmallInteger, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class AiUsageLog(Base):
    __tablename__ = "ai_usage_logs"
    id:              Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:         Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    model_id:        Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), ForeignKey("ai_models.id"), nullable=False)
    conversation_id: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    message_id:      Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    input_tokens:    Mapped[int]                 = mapped_column(Integer, default=0, nullable=False)
    output_tokens:   Mapped[int]                 = mapped_column(Integer, default=0, nullable=False)
    points_deducted: Mapped[int]                 = mapped_column(Integer, nullable=False)
    points_source:   Mapped[str]                 = mapped_column(String(20), default="subscription", nullable=False)
    api_cost_pkr:    Mapped[Optional[Decimal]]   = mapped_column(Numeric(12, 6), nullable=True)
    revenue_pkr:     Mapped[Optional[Decimal]]   = mapped_column(Numeric(12, 6), nullable=True)
    was_free_tier:   Mapped[bool]                = mapped_column(Boolean, default=False, nullable=False)
    was_fallback:    Mapped[bool]                = mapped_column(Boolean, default=False, nullable=False)
    latency_ms:      Mapped[Optional[int]]       = mapped_column(Integer, nullable=True)
    status:          Mapped[str]                 = mapped_column(String(20), default="success", nullable=False)
    created_at:      Mapped[datetime]            = mapped_column(DateTime(timezone=True), nullable=False)


class FeatureUsageLog(Base):
    __tablename__ = "feature_usage_logs"
    id:               Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:          Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    feature_cost_id:  Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), ForeignKey("feature_costs.id"), nullable=False)
    conversation_id:  Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    image_url:        Mapped[Optional[str]]       = mapped_column(String(1000), nullable=True)
    prompt_summary:   Mapped[Optional[str]]       = mapped_column(String(500), nullable=True)
    points_deducted:  Mapped[int]                 = mapped_column(Integer, nullable=False)
    api_cost_pkr:     Mapped[Optional[Decimal]]   = mapped_column(Numeric(12, 6), nullable=True)
    provider_id:      Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("providers.id"), nullable=True)
    status:           Mapped[str]                 = mapped_column(String(20), default="success", nullable=False)
    created_at:       Mapped[datetime]            = mapped_column(DateTime(timezone=True), nullable=False)


class RateLimitWindow(Base):
    __tablename__ = "rate_limit_windows"
    id:            Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:       Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    window_key:    Mapped[str]       = mapped_column(String(100), nullable=False)
    request_count: Mapped[int]       = mapped_column(Integer, default=1, nullable=False)
    expires_at:    Mapped[datetime]  = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    created_at:    Mapped[datetime]  = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (UniqueConstraint("user_id", "window_key", name="uq_rate_limit_key"),)


class AuthRateLimit(Base):
    __tablename__ = "auth_rate_limits"
    id:            Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    identifier:    Mapped[str]                = mapped_column(String(255), nullable=False, index=True)
    endpoint:      Mapped[str]                = mapped_column(String(50), nullable=False)
    attempt_count: Mapped[int]                = mapped_column(Integer, default=1, nullable=False)
    blocked_until: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    window_start:  Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    window_end:    Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    created_at:    Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
