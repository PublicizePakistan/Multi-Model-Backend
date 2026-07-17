import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, Text, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class NotificationTemplate(Base, TimestampMixin):
    __tablename__ = "notification_templates"
    id:         Mapped[uuid.UUID]      = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug:       Mapped[str]            = mapped_column(String(100), unique=True, nullable=False)
    channel:    Mapped[str]            = mapped_column(String(20), nullable=False)
    subject_en: Mapped[Optional[str]]  = mapped_column(String(255), nullable=True)
    body_en:    Mapped[str]            = mapped_column(Text, nullable=False)
    subject_ur: Mapped[Optional[str]]  = mapped_column(String(255), nullable=True)
    body_ur:    Mapped[Optional[str]]  = mapped_column(Text, nullable=True)
    is_active:  Mapped[bool]           = mapped_column(Boolean, default=True, nullable=False)


class Notification(Base):
    __tablename__ = "notifications"
    id:           Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:      Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    template_id:  Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("notification_templates.id"), nullable=True)
    channel:      Mapped[str]              = mapped_column(String(20), nullable=False)
    subject:      Mapped[Optional[str]]    = mapped_column(String(255), nullable=True)
    body:         Mapped[str]              = mapped_column(Text, nullable=False)
    is_read:      Mapped[bool]             = mapped_column(Boolean, default=False, nullable=False)
    read_at:      Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    provider_id:  Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    provider_msg_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status:       Mapped[str]              = mapped_column(String(20), default="pending", nullable=False)
    sent_at:      Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_reason:Mapped[Optional[str]]    = mapped_column(Text, nullable=True)
    created_at:   Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at:   Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)