import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, Integer, ForeignKey, DateTime, Text, SmallInteger
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class SupportTicket(Base, TimestampMixin):
    __tablename__ = "support_tickets"
    id:          Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:     Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    ticket_ref:  Mapped[str]              = mapped_column(String(20), unique=True, nullable=False)
    category:    Mapped[str]              = mapped_column(String(30), default="technical", nullable=False)
    subject:     Mapped[str]              = mapped_column(String(255), nullable=False)
    status:      Mapped[str]              = mapped_column(String(20), default="open", nullable=False)
    priority:    Mapped[str]              = mapped_column(String(10), default="normal", nullable=False)
    assigned_to: Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    resolved_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    satisfaction:Mapped[Optional[int]]    = mapped_column(SmallInteger, nullable=True)


class SupportMessage(Base):
    __tablename__ = "support_messages"
    id:          Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    ticket_id:   Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False, index=True)
    sender_id:   Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    sender_type: Mapped[str]              = mapped_column(String(10), default="user", nullable=False)
    body:        Mapped[str]              = mapped_column(Text, nullable=False)
    is_internal: Mapped[bool]             = mapped_column(Boolean, default=False, nullable=False)
    created_at:  Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at:  Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)