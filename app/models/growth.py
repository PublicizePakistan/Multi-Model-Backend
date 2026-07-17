import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Boolean, Integer, ForeignKey, DateTime, Numeric, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class PromoCode(Base, TimestampMixin):
    __tablename__ = "promo_codes"
    id:             Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code:           Mapped[str]              = mapped_column(String(50), unique=True, nullable=False)
    description:    Mapped[Optional[str]]    = mapped_column(Text, nullable=True)
    discount_type:  Mapped[str]              = mapped_column(String(20), nullable=False)
    discount_value: Mapped[Decimal]          = mapped_column(Numeric(12, 2), nullable=False)
    max_uses:       Mapped[Optional[int]]    = mapped_column(Integer, nullable=True)
    used_count:     Mapped[int]              = mapped_column(Integer, default=0, nullable=False)
    valid_from:     Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)
    valid_until:    Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_active:      Mapped[bool]             = mapped_column(Boolean, default=True, nullable=False)


class PromoRedemption(Base):
    __tablename__ = "promo_redemptions"
    id:           Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    promo_id:     Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("promo_codes.id"), nullable=False)
    user_id:      Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    redeemed_at:  Mapped[datetime]  = mapped_column(DateTime(timezone=True), nullable=False)
    created_at:   Mapped[datetime]  = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (UniqueConstraint("promo_id", "user_id", name="uq_promo_user"),)


class ReferralReward(Base):
    __tablename__ = "referral_rewards"
    id:              Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    referrer_id:     Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    referred_id:     Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    status:          Mapped[str]              = mapped_column(String(20), default="pending", nullable=False)
    points_rewarded: Mapped[Optional[int]]    = mapped_column(Integer, nullable=True)
    rewarded_at:     Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:      Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)


class Waitlist(Base):
    __tablename__ = "waitlist"
    id:               Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email:            Mapped[str]              = mapped_column(String(255), unique=True, nullable=False)
    full_name:        Mapped[Optional[str]]    = mapped_column(String(255), nullable=True)
    referral_source:  Mapped[Optional[str]]    = mapped_column(String(100), nullable=True)
    priority_score:   Mapped[int]              = mapped_column(Integer, default=0, nullable=False)
    is_invited:       Mapped[bool]             = mapped_column(Boolean, default=False, nullable=False)
    invited_at:       Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    converted:        Mapped[bool]             = mapped_column(Boolean, default=False, nullable=False)
    converted_at:     Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:       Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)