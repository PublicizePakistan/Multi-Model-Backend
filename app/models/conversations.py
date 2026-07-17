import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, Text, Integer, ForeignKey, DateTime, SmallInteger
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class ConversationFolder(Base, TimestampMixin):
    __tablename__ = "conversation_folders"
    id:         Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:    Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name:       Mapped[str]         = mapped_column(String(100), nullable=False)
    color:      Mapped[Optional[str]]= mapped_column(String(10), nullable=True)
    sort_order: Mapped[int]         = mapped_column(SmallInteger, default=0, nullable=False)


class Conversation(Base, TimestampMixin):
    __tablename__ = "conversations"
    id:              Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:         Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    title:           Mapped[Optional[str]]      = mapped_column(String(500), nullable=True)
    folder_id:       Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("conversation_folders.id", ondelete="SET NULL"), nullable=True)
    model_id:        Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("ai_models.id"), nullable=True)
    is_pinned:       Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    is_archived:     Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    message_count:   Mapped[int]                = mapped_column(Integer, default=0, nullable=False)
    last_message_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    total_pts_used:  Mapped[int]                = mapped_column(Integer, default=0, nullable=False)
    is_encrypted:    Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    deleted_at:      Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)


class Message(Base):
    __tablename__ = "messages"
    id:               Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id:  Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id:          Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    model_id:         Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("ai_models.id"), nullable=True)
    role:             Mapped[str]                = mapped_column(String(20), nullable=False)
    content_text:     Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    content_parts:    Mapped[Optional[dict]]     = mapped_column(JSONB, nullable=True)
    has_pdf:          Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    has_image:        Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    points_used:      Mapped[int]                = mapped_column(Integer, default=0, nullable=False)
    input_tokens:     Mapped[Optional[int]]      = mapped_column(Integer, nullable=True)
    output_tokens:    Mapped[Optional[int]]      = mapped_column(Integer, nullable=True)
    web_search_used:  Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    search_queries:   Mapped[Optional[list]]     = mapped_column(ARRAY(Text), nullable=True)
    search_results:   Mapped[Optional[dict]]     = mapped_column(JSONB, nullable=True)
    is_edited:        Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    is_deleted:       Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    status:           Mapped[str]                = mapped_column(String(20), default="complete", nullable=False)
    error_code:       Mapped[Optional[str]]      = mapped_column(String(50), nullable=True)
    latency_ms:       Mapped[Optional[int]]      = mapped_column(Integer, nullable=True)
    created_at:       Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)


class MessageHistory(Base):
    __tablename__ = "message_history"
    id:             Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id:     Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id:        Mapped[uuid.UUID]   = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    action:         Mapped[str]         = mapped_column(String(20), nullable=False)
    content_before: Mapped[Optional[str]]= mapped_column(Text, nullable=True)
    content_after:  Mapped[Optional[str]]= mapped_column(Text, nullable=True)
    reason:         Mapped[Optional[str]]= mapped_column(Text, nullable=True)
    created_at:     Mapped[datetime]    = mapped_column(DateTime(timezone=True), nullable=False)


class MessageFeedback(Base):
    __tablename__ = "message_feedback"
    id:            Mapped[uuid.UUID]    = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    message_id:    Mapped[uuid.UUID]    = mapped_column(UUID(as_uuid=True), ForeignKey("messages.id", ondelete="CASCADE"), nullable=False)
    user_id:       Mapped[uuid.UUID]    = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    rating:        Mapped[int]          = mapped_column(SmallInteger, nullable=False)
    feedback_text: Mapped[Optional[str]]= mapped_column(Text, nullable=True)
    category:      Mapped[Optional[str]]= mapped_column(String(30), nullable=True)
    created_at:    Mapped[datetime]     = mapped_column(DateTime(timezone=True), nullable=False)


class SharedConversation(Base):
    __tablename__ = "shared_conversations"
    id:              Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id: Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("conversations.id", ondelete="CASCADE"), nullable=False)
    user_id:         Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    share_token:     Mapped[str]                = mapped_column(String(100), unique=True, nullable=False)
    title_override:  Mapped[Optional[str]]      = mapped_column(String(500), nullable=True)
    is_active:       Mapped[bool]               = mapped_column(Boolean, default=True, nullable=False)
    view_count:      Mapped[int]                = mapped_column(Integer, default=0, nullable=False)
    expires_at:      Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:      Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)


class FileAttachment(Base):
    __tablename__ = "file_attachments"
    id:                 Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:            Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    message_id:         Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("messages.id", ondelete="SET NULL"), nullable=True)
    storage_provider_id:Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), nullable=True)
    storage_bucket:     Mapped[str]              = mapped_column(String(255), nullable=False)
    storage_key:        Mapped[str]              = mapped_column(String(500), nullable=False)
    public_url:         Mapped[Optional[str]]    = mapped_column(Text, nullable=True)
    original_filename:  Mapped[str]              = mapped_column(String(255), nullable=False)
    mime_type:          Mapped[str]              = mapped_column(String(100), nullable=False)
    size_bytes:         Mapped[int]              = mapped_column(Integer, nullable=False)
    is_processed:       Mapped[bool]             = mapped_column(Boolean, default=False, nullable=False)
    processing_status:  Mapped[Optional[str]]    = mapped_column(String(20), nullable=True)
    extracted_text:     Mapped[Optional[str]]    = mapped_column(Text, nullable=True)
    page_count:         Mapped[Optional[int]]    = mapped_column(Integer, nullable=True)
    scan_status:        Mapped[str]              = mapped_column(String(20), default="pending", nullable=False)
    deleted_at:         Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:         Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at:         Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)


class FileScanLog(Base):
    __tablename__ = "file_scan_logs"
    id:          Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    file_id:     Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("file_attachments.id", ondelete="CASCADE"), nullable=False, index=True)
    scanner:     Mapped[str]              = mapped_column(String(50), nullable=False)
    result:      Mapped[str]              = mapped_column(String(20), nullable=False)
    threat_name: Mapped[Optional[str]]    = mapped_column(String(255), nullable=True)
    scanned_at:  Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)
    raw_response:Mapped[Optional[dict]]   = mapped_column(JSONB, nullable=True)
    created_at:  Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)
