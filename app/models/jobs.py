import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, Integer, ForeignKey, DateTime, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class ScheduledJob(Base, TimestampMixin):
    __tablename__ = "scheduled_jobs"
    id:              Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_name:        Mapped[str]                = mapped_column(String(100), unique=True, nullable=False)
    description:     Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    cron_expression: Mapped[str]                = mapped_column(String(50), nullable=False)
    is_enabled:      Mapped[bool]               = mapped_column(Boolean, default=True, nullable=False)
    last_run_at:     Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_run_status: Mapped[Optional[str]]      = mapped_column(String(20), nullable=True)
    last_error:      Mapped[Optional[str]]      = mapped_column(Text, nullable=True)


class JobRunLog(Base):
    __tablename__ = "job_run_logs"
    id:                Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    job_id:            Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("scheduled_jobs.id"), nullable=False, index=True)
    job_name:          Mapped[str]                = mapped_column(String(100), nullable=False)
    started_at:        Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    finished_at:       Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    status:            Mapped[str]                = mapped_column(String(20), default="running", nullable=False)
    records_processed: Mapped[Optional[int]]      = mapped_column(Integer, nullable=True)
    records_failed:    Mapped[Optional[int]]      = mapped_column(Integer, nullable=True)
    error_message:     Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    metadata_:         Mapped[dict]               = mapped_column("metadata", JSONB, default=dict)


class DistributedLock(Base):
    __tablename__ = "distributed_locks"
    id:         Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    lock_name:  Mapped[str]                = mapped_column(String(100), unique=True, nullable=False)
    locked_by:  Mapped[str]                = mapped_column(String(255), nullable=False)
    locked_at:  Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    job_run_id: Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("job_run_logs.id"), nullable=True)
