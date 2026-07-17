import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Boolean, Text, Integer, ForeignKey, DateTime, Numeric, SmallInteger
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class SubscriptionPlan(Base, TimestampMixin):
    __tablename__ = "subscription_plans"
    id:                  Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug:                Mapped[str]         = mapped_column(String(50), unique=True, nullable=False)
    display_name:        Mapped[str]         = mapped_column(String(100), nullable=False)
    description:         Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    price_pkr:           Mapped[Decimal]     = mapped_column(Numeric(12, 2), nullable=False)
    billing_cycle:       Mapped[str]         = mapped_column(String(10), default="monthly", nullable=False)
    daily_points:        Mapped[int]         = mapped_column(Integer, nullable=False)
    max_block_points:    Mapped[int]         = mapped_column(Integer, nullable=False)
    block_days:          Mapped[int]         = mapped_column(Integer, default=7, nullable=False)
    grace_period_days:   Mapped[int]         = mapped_column(Integer, default=3, nullable=False)
    features:            Mapped[dict]        = mapped_column(JSONB, default=dict, nullable=False)
    free_fast_msg_limit: Mapped[int]         = mapped_column(Integer, default=50, nullable=False)
    sort_order:          Mapped[int]         = mapped_column(SmallInteger, default=0, nullable=False)
    is_active:           Mapped[bool]        = mapped_column(Boolean, default=True, nullable=False)
    is_public:           Mapped[bool]        = mapped_column(Boolean, default=True, nullable=False)


class SubscriptionPlanHistory(Base):
    __tablename__ = "subscription_plan_history"
    id:         Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id:    Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("subscription_plans.id"), nullable=False)
    changed_by: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    changed_at: Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    snapshot:   Mapped[dict]              = mapped_column(JSONB, nullable=False)


class Subscription(Base, TimestampMixin):
    __tablename__ = "subscriptions"
    id:                        Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:                   Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    plan_id:                   Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("subscription_plans.id"), nullable=False)
    payment_provider_id:       Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("providers.id"), nullable=False)
    status:                    Mapped[str]               = mapped_column(String(20), default="pending", nullable=False, index=True)
    billing_cycle:             Mapped[str]               = mapped_column(String(10), default="monthly", nullable=False)
    current_period_start:      Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    current_period_end:        Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    trial_end_at:              Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    paused_at:                 Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    pause_until:               Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    cancel_at_period_end:      Mapped[bool]              = mapped_column(Boolean, default=False, nullable=False)
    cancelled_at:              Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    points_frozen:             Mapped[bool]              = mapped_column(Boolean, default=False, nullable=False)
    provider_subscription_ref: Mapped[Optional[str]]     = mapped_column(String(255), nullable=True)
    discount_code:             Mapped[Optional[str]]     = mapped_column(String(50), nullable=True)
    discount_pct:              Mapped[Decimal]           = mapped_column(Numeric(5, 2), default=0)
    metadata_:                 Mapped[dict]              = mapped_column("metadata", JSONB, default=dict)


class SubscriptionChange(Base):
    __tablename__ = "subscription_changes"
    id:              Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subscription_id: Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=False, index=True)
    user_id:         Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    change_type:     Mapped[str]                = mapped_column(String(30), nullable=False)
    from_plan_id:    Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("subscription_plans.id"), nullable=True)
    to_plan_id:      Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("subscription_plans.id"), nullable=True)
    from_status:     Mapped[Optional[str]]      = mapped_column(String(20), nullable=True)
    to_status:       Mapped[Optional[str]]      = mapped_column(String(20), nullable=True)
    reason:          Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    changed_by:      Mapped[str]                = mapped_column(String(10), default="user", nullable=False)
    actor_id:        Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), nullable=True)
    effective_at:    Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    created_at:      Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)


class SubscriptionTrial(Base):
    __tablename__ = "subscription_trials"
    id:              Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:         Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    plan_id:         Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("subscription_plans.id"), nullable=False)
    subscription_id: Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=True)
    trial_days:      Mapped[int]                = mapped_column(Integer, nullable=False)
    started_at:      Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at:         Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    converted:       Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    converted_at:    Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:      Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)


class SubscriptionRenewalAttempt(Base):
    __tablename__ = "subscription_renewal_attempts"
    id:              Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    subscription_id: Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=False, index=True)
    attempt_number:  Mapped[int]                 = mapped_column(SmallInteger, nullable=False)
    scheduled_at:    Mapped[datetime]            = mapped_column(DateTime(timezone=True), nullable=False)
    attempted_at:    Mapped[Optional[datetime]]  = mapped_column(DateTime(timezone=True), nullable=True)
    status:          Mapped[str]                 = mapped_column(String(20), default="pending", nullable=False)
    failure_reason:  Mapped[Optional[str]]       = mapped_column(String(100), nullable=True)
    amount_pkr:      Mapped[Optional[Decimal]]   = mapped_column(Numeric(12, 2), nullable=True)
    transaction_id:  Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    created_at:      Mapped[datetime]            = mapped_column(DateTime(timezone=True), nullable=False)
