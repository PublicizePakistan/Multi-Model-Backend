import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, Text, Integer, ForeignKey, DateTime, SmallInteger
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"
    id:                Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email:             Mapped[str]               = mapped_column(String(255), unique=True, nullable=False, index=True)
    full_name:         Mapped[Optional[str]]     = mapped_column(String(255), nullable=True)
    phone:             Mapped[Optional[str]]     = mapped_column(String(20), nullable=True)
    preferred_lang:    Mapped[str]               = mapped_column(String(2), default="en", nullable=False)
    avatar_url:        Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    timezone:          Mapped[str]               = mapped_column(String(50), default="Asia/Karachi", nullable=False)
    is_email_verified: Mapped[bool]              = mapped_column(Boolean, default=False, nullable=False)
    is_phone_verified: Mapped[bool]              = mapped_column(Boolean, default=False, nullable=False)
    referral_code:     Mapped[Optional[str]]     = mapped_column(String(20), unique=True, index=True, nullable=True)
    referred_by:       Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    role:              Mapped[str]               = mapped_column(String(20), default="user", nullable=False)
    status:            Mapped[str]               = mapped_column(String(20), default="active", nullable=False)
    last_login_at:     Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    deleted_at:        Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)


class UserSession(Base):
    __tablename__ = "user_sessions"
    id:           Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:      Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    device_type:  Mapped[Optional[str]]      = mapped_column(String(20), nullable=True)
    user_agent:   Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    ip_address:   Mapped[Optional[str]]      = mapped_column(String(45), nullable=True)
    country_code: Mapped[Optional[str]]      = mapped_column(String(3), nullable=True)
    is_revoked:   Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    expires_at:   Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    created_at:   Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)


class UserPreference(Base, TimestampMixin):
    __tablename__ = "user_preferences"
    id:                      Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:                 Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    default_model_id:        Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    theme:                   Mapped[str]              = mapped_column(String(10), default="light", nullable=False)
    language:                Mapped[str]              = mapped_column(String(2), default="en", nullable=False)
    font_size:               Mapped[str]              = mapped_column(String(10), default="medium", nullable=False)
    show_points_per_message: Mapped[bool]             = mapped_column(Boolean, default=True, nullable=False)
    email_notifications:     Mapped[bool]             = mapped_column(Boolean, default=True, nullable=False)
    push_notifications:      Mapped[bool]             = mapped_column(Boolean, default=True, nullable=False)
    marketing_emails:        Mapped[bool]             = mapped_column(Boolean, default=False, nullable=False)
    low_balance_alert_at:    Mapped[int]              = mapped_column(Integer, default=50, nullable=False)
    chat_enter_sends:        Mapped[bool]             = mapped_column(Boolean, default=True, nullable=False)
    extra:                   Mapped[dict]             = mapped_column(JSONB, default=dict, nullable=False)
