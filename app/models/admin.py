import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Text, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class AdminUser(Base, TimestampMixin):
    __tablename__ = "admin_users"
    id:          Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:     Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), unique=True, nullable=False)
    permissions: Mapped[dict]                = mapped_column(JSONB, default=dict, nullable=False)
    created_by:  Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)


class AuditLog(Base):
    __tablename__ = "audit_log"
    id:          Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    actor_id:    Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    actor_type:  Mapped[str]                 = mapped_column(String(10), default="user", nullable=False)
    action:      Mapped[str]                 = mapped_column(String(100), nullable=False)
    entity_type: Mapped[Optional[str]]       = mapped_column(String(100), nullable=True)
    entity_id:   Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    before_val:  Mapped[Optional[dict]]      = mapped_column(JSONB, nullable=True)
    after_val:   Mapped[Optional[dict]]      = mapped_column(JSONB, nullable=True)
    ip_address:  Mapped[Optional[str]]       = mapped_column(String(45), nullable=True)
    user_agent:  Mapped[Optional[str]]       = mapped_column(Text, nullable=True)
    created_at:  Mapped[datetime]            = mapped_column(DateTime(timezone=True), nullable=False)


class AdminActivityLog(Base):
    __tablename__ = "admin_activity_log"
    id:          Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    admin_id:    Mapped[uuid.UUID]           = mapped_column(UUID(as_uuid=True), ForeignKey("admin_users.id"), nullable=False)
    action:      Mapped[str]                 = mapped_column(String(100), nullable=False)
    page:        Mapped[Optional[str]]       = mapped_column(String(200), nullable=True)
    entity_type: Mapped[Optional[str]]       = mapped_column(String(100), nullable=True)
    entity_id:   Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    ip_address:  Mapped[Optional[str]]       = mapped_column(String(45), nullable=True)
    user_agent:  Mapped[Optional[str]]       = mapped_column(Text, nullable=True)
    created_at:  Mapped[datetime]            = mapped_column(DateTime(timezone=True), nullable=False)
