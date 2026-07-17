import uuid
from datetime import datetime
from typing import Optional
from sqlalchemy import String, Boolean, Text, SmallInteger, Integer, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base


class UserCredential(Base):
    __tablename__ = "user_credentials"
    id:                  Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:             Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    password_hash:       Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    password_changed_at: Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    password_version:    Mapped[int]               = mapped_column(SmallInteger, default=1, nullable=False)
    failed_login_count:  Mapped[int]               = mapped_column(SmallInteger, default=0, nullable=False)
    locked_until:        Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    created_at:          Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at:          Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)


class EmailVerificationToken(Base):
    __tablename__ = "email_verification_tokens"
    id:         Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:    Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    email:      Mapped[str]               = mapped_column(String(255), nullable=False)
    token_hash: Mapped[str]               = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    used_at:    Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)


class PasswordResetToken(Base):
    __tablename__ = "password_reset_tokens"
    id:           Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:      Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    token_hash:   Mapped[str]               = mapped_column(String(64), unique=True, nullable=False)
    expires_at:   Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    used_at:      Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    ip_requested: Mapped[Optional[str]]     = mapped_column(String(45), nullable=True)
    ip_used:      Mapped[Optional[str]]     = mapped_column(String(45), nullable=True)
    created_at:   Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)


class OtpCode(Base):
    __tablename__ = "otp_codes"
    id:            Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:       Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    channel:       Mapped[str]               = mapped_column(String(10), nullable=False)
    destination:   Mapped[str]               = mapped_column(String(255), nullable=False)
    code_hash:     Mapped[str]               = mapped_column(String(64), nullable=False)
    purpose:       Mapped[str]               = mapped_column(String(30), nullable=False)
    expires_at:    Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    attempt_count: Mapped[int]               = mapped_column(SmallInteger, default=0, nullable=False)
    used_at:       Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    created_at:    Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)


class SocialAuthProvider(Base):
    __tablename__ = "social_auth_providers"
    id:               Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:          Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    provider:         Mapped[str]               = mapped_column(String(30), nullable=False)
    provider_user_id: Mapped[str]               = mapped_column(String(255), nullable=False)
    provider_email:   Mapped[Optional[str]]     = mapped_column(String(255), nullable=True)
    access_token_enc: Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    refresh_token_enc:Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    token_expires_at: Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    raw_profile:      Mapped[Optional[dict]]    = mapped_column(JSONB, nullable=True)
    linked_at:        Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    last_used_at:     Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)


class RefreshToken(Base):
    __tablename__ = "refresh_tokens"
    id:             Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:        Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    session_id:     Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("user_sessions.id", ondelete="CASCADE"), nullable=True)
    token_hash:     Mapped[str]               = mapped_column(String(64), unique=True, nullable=False)
    family_id:      Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), nullable=False, index=True)
    is_revoked:     Mapped[bool]              = mapped_column(Boolean, default=False, nullable=False)
    revoked_reason: Mapped[Optional[str]]     = mapped_column(String(30), nullable=True)
    expires_at:     Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    used_at:        Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    ip_address:     Mapped[Optional[str]]     = mapped_column(String(45), nullable=True)
    user_agent:     Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    created_at:     Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)


class LoginAttempt(Base):
    __tablename__ = "login_attempts"
    id:             Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:        Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    identifier:     Mapped[str]               = mapped_column(String(255), nullable=False, index=True)
    method:         Mapped[str]               = mapped_column(String(20), nullable=False)
    success:        Mapped[bool]              = mapped_column(Boolean, nullable=False)
    failure_reason: Mapped[Optional[str]]     = mapped_column(String(50), nullable=True)
    ip_address:     Mapped[str]               = mapped_column(String(45), nullable=False)
    user_agent:     Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    country_code:   Mapped[Optional[str]]     = mapped_column(String(3), nullable=True)
    created_at:     Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)


class MagicLinkToken(Base):
    __tablename__ = "magic_link_tokens"
    id:           Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:      Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False)
    email:        Mapped[str]               = mapped_column(String(255), nullable=False)
    token_hash:   Mapped[str]               = mapped_column(String(64), unique=True, nullable=False)
    expires_at:   Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    used_at:      Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    redirect_url: Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    ip_requested: Mapped[Optional[str]]     = mapped_column(String(45), nullable=True)
    created_at:   Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)


class AccountDeletionRequest(Base):
    __tablename__ = "account_deletion_requests"
    id:           Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:      Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    reason:       Mapped[Optional[str]]     = mapped_column(Text, nullable=True)
    scheduled_at: Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
    cancelled_at: Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    ip_address:   Mapped[Optional[str]]     = mapped_column(String(45), nullable=True)
    created_at:   Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)


class UserBlacklist(Base):
    __tablename__ = "user_blacklist"
    id:         Mapped[uuid.UUID]         = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type:       Mapped[str]               = mapped_column(String(30), nullable=False)
    value:      Mapped[str]               = mapped_column(Text, nullable=False)
    reason:     Mapped[str]               = mapped_column(Text, nullable=False)
    banned_by:  Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), nullable=True)
    expires_at: Mapped[Optional[datetime]]= mapped_column(DateTime(timezone=True), nullable=True)
    is_active:  Mapped[bool]              = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime]          = mapped_column(DateTime(timezone=True), nullable=False)
