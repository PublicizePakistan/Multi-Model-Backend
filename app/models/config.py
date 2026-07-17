import uuid
from datetime import datetime
from typing import Optional, List
from sqlalchemy import String, Boolean, Text, SmallInteger, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class PlatformSetting(Base, TimestampMixin):
    __tablename__ = "platform_settings"
    key:         Mapped[str]                  = mapped_column(Text, primary_key=True)
    value:       Mapped[dict]                 = mapped_column(JSONB, nullable=False)
    description: Mapped[Optional[str]]        = mapped_column(Text, nullable=True)
    is_secret:   Mapped[bool]                 = mapped_column(Boolean, default=False, nullable=False)
    updated_by:  Mapped[Optional[uuid.UUID]]  = mapped_column(UUID(as_uuid=True), nullable=True)


class FeatureFlag(Base, TimestampMixin):
    __tablename__ = "feature_flags"
    id:           Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name:         Mapped[str]                 = mapped_column(String(100), unique=True, nullable=False)
    description:  Mapped[Optional[str]]       = mapped_column(Text, nullable=True)
    is_enabled:   Mapped[bool]                = mapped_column(Boolean, default=False, nullable=False)
    rollout_pct:  Mapped[int]                 = mapped_column(SmallInteger, default=0, nullable=False)
    target_plans: Mapped[Optional[list]]      = mapped_column(ARRAY(Text), nullable=True)


class ExchangeRate(Base):
    __tablename__ = "exchange_rates"
    id:            Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    from_currency: Mapped[str]                = mapped_column(String(10), default="USD", nullable=False)
    to_currency:   Mapped[str]                = mapped_column(String(10), default="PKR", nullable=False)
    rate:          Mapped[float]              = mapped_column(nullable=False)
    source:        Mapped[Optional[str]]      = mapped_column(String(50), nullable=True)
    recorded_at:   Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    created_at:    Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)


class SystemAnnouncement(Base, TimestampMixin):
    __tablename__ = "system_announcements"
    id:             Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title_en:       Mapped[str]               = mapped_column(Text, nullable=False)
    title_ur:       Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    body_en:        Mapped[str]               = mapped_column(Text, nullable=False)
    body_ur:        Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    type:           Mapped[str]               = mapped_column(String(20), default="info", nullable=False)
    target_plans:   Mapped[Optional[list]]    = mapped_column(ARRAY(Text), nullable=True)
    show_from:      Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    show_until:     Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    is_dismissible: Mapped[bool]              = mapped_column(Boolean, default=True, nullable=False)
    created_by:     Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
