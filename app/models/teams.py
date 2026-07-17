import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, Integer, ForeignKey, DateTime, Text, SmallInteger, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class Team(Base, TimestampMixin):
    __tablename__ = "teams"
    id:             Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name:           Mapped[str]              = mapped_column(String(200), nullable=False)
    slug:           Mapped[str]              = mapped_column(String(200), unique=True, nullable=False)
    owner_id:       Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    subscription_id:Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=True)
    shared_pts_pool:Mapped[int]              = mapped_column(Integer, default=0, nullable=False)
    max_members:    Mapped[int]              = mapped_column(Integer, default=10, nullable=False)
    is_active:      Mapped[bool]             = mapped_column(Boolean, default=True, nullable=False)


class TeamMember(Base):
    __tablename__ = "team_members"
    id:             Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    team_id:        Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=False)
    user_id:        Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    role:           Mapped[str]              = mapped_column(String(20), default="member", nullable=False)
    daily_pts_limit:Mapped[Optional[int]]    = mapped_column(Integer, nullable=True)
    joined_at:      Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)
    removed_at:     Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:     Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)
    __table_args__ = (UniqueConstraint("team_id", "user_id", name="uq_team_member"),)


class TeamInvitation(Base):
    __tablename__ = "team_invitations"
    id:          Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    team_id:     Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=False)
    invited_by:  Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    email:       Mapped[str]              = mapped_column(String(255), nullable=False)
    role:        Mapped[str]              = mapped_column(String(20), default="member", nullable=False)
    token:       Mapped[str]              = mapped_column(String(100), unique=True, nullable=False)
    expires_at:  Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    declined_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:  Mapped[datetime]         = mapped_column(DateTime(timezone=True), nullable=False)


class ApiKey(Base, TimestampMixin):
    __tablename__ = "api_keys"
    id:               Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:          Mapped[uuid.UUID]        = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    team_id:          Mapped[Optional[uuid.UUID]] = mapped_column(UUID(as_uuid=True), ForeignKey("teams.id"), nullable=True)
    name:             Mapped[str]              = mapped_column(String(200), nullable=False)
    key_hash:         Mapped[str]              = mapped_column(String(64), unique=True, nullable=False)
    key_prefix:       Mapped[str]              = mapped_column(String(20), nullable=False)
    scopes:           Mapped[list]             = mapped_column(ARRAY(Text), default=list, nullable=False)
    rate_limit_rpm:   Mapped[int]              = mapped_column(Integer, default=60, nullable=False)
    monthly_pts_limit:Mapped[Optional[int]]    = mapped_column(Integer, nullable=True)
    is_active:        Mapped[bool]             = mapped_column(Boolean, default=True, nullable=False)
    last_used_at:     Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at:       Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)