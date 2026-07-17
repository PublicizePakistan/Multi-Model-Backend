import uuid
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Boolean, Text, Integer, ForeignKey, SmallInteger, Numeric, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class ModelTier(Base):
    __tablename__ = "model_tiers"
    id:           Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    slug:         Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(50), nullable=False)
    sort_order:   Mapped[int] = mapped_column(SmallInteger, default=0, nullable=False)


class AiModel(Base, TimestampMixin):
    __tablename__ = "ai_models"
    id:                    Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id:           Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("providers.id"), nullable=False)
    tier_id:               Mapped[int]                = mapped_column(SmallInteger, ForeignKey("model_tiers.id"), nullable=False)
    slug:                  Mapped[str]                = mapped_column(String(100), unique=True, nullable=False)
    display_name:          Mapped[str]                = mapped_column(String(200), nullable=False)
    provider_model_id:     Mapped[str]                = mapped_column(String(200), nullable=False)
    points_per_message:    Mapped[int]                = mapped_column(Integer, nullable=False)
    input_token_cost_pts:  Mapped[Decimal]            = mapped_column(Numeric(10, 6), default=0)
    output_token_cost_pts: Mapped[Decimal]            = mapped_column(Numeric(10, 6), default=0)
    supports_vision:       Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    supports_files:        Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    supports_tools:        Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    context_window_k:      Mapped[Optional[int]]      = mapped_column(Integer, nullable=True)
    is_active:             Mapped[bool]               = mapped_column(Boolean, default=True, nullable=False)
    is_free_tier_allowed:  Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    fallback_model_id:     Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("ai_models.id"), nullable=True)
    best_for:              Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    sort_order:            Mapped[int]                = mapped_column(SmallInteger, default=0, nullable=False)
    metadata_:             Mapped[dict]               = mapped_column("metadata", JSONB, default=dict)


class FeatureCost(Base, TimestampMixin):
    __tablename__ = "feature_costs"
    id:             Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug:           Mapped[str]                = mapped_column(String(50), unique=True, nullable=False)
    display_name:   Mapped[str]                = mapped_column(String(100), nullable=False)
    points_per_use: Mapped[int]                = mapped_column(Integer, nullable=False)
    provider_id:    Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("providers.id"), nullable=True)
    is_active:      Mapped[bool]               = mapped_column(Boolean, default=True, nullable=False)
    metadata_:      Mapped[dict]               = mapped_column("metadata", JSONB, default=dict)


class ModelPlanQuota(Base, TimestampMixin):
    __tablename__ = "model_plan_quotas"
    id:            Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id:       Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), ForeignKey("subscription_plans.id"), nullable=False)
    model_id:      Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), ForeignKey("ai_models.id"), nullable=False)
    monthly_limit: Mapped[Optional[int]]= mapped_column(Integer, nullable=True)
    daily_limit:   Mapped[Optional[int]]= mapped_column(Integer, nullable=True)
    is_allowed:    Mapped[bool]        = mapped_column(Boolean, default=True, nullable=False)
    __table_args__ = (UniqueConstraint("plan_id", "model_id", name="uq_quota_plan_model"),)
