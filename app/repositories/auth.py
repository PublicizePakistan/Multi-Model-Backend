from __future__ import annotations
from typing import Optional, Dict, List, Any
"""app/repositories/auth.py"""
import uuid
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.auth import (
    UserCredential, EmailVerificationToken, PasswordResetToken,
    OtpCode, RefreshToken, LoginAttempt,
)

class AuthRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ── Credentials ───────────────────────────────────────
    async def get_credentials(self, user_id: uuid.UUID) -> UserCredential | None:
        r = await self.db.execute(select(UserCredential).where(UserCredential.user_id == user_id))
        return r.scalar_one_or_none()

    async def create_credentials(self, user_id: uuid.UUID, password_hash: str) -> UserCredential:
        now = datetime.now(timezone.utc)
        cred = UserCredential(user_id=user_id, password_hash=password_hash,
                              created_at=now, updated_at=now)
        self.db.add(cred)
        await self.db.flush()
        return cred

    async def increment_failures(self, cred: UserCredential) -> None:
        cred.failed_login_count += 1
        cred.updated_at = datetime.now(timezone.utc)
        await self.db.flush()

    async def lock_account(self, cred: UserCredential, minutes: int = 15) -> None:
        cred.locked_until = datetime.now(timezone.utc) + timedelta(minutes=minutes)
        cred.updated_at = datetime.now(timezone.utc)
        await self.db.flush()

    async def reset_failures(self, cred: UserCredential) -> None:
        cred.failed_login_count = 0
        cred.locked_until = None
        cred.updated_at = datetime.now(timezone.utc)
        await self.db.flush()

    async def update_password(self, cred: UserCredential, new_hash: str) -> None:
        cred.password_hash = new_hash
        cred.password_version += 1
        cred.password_changed_at = datetime.now(timezone.utc)
        cred.failed_login_count = 0
        cred.locked_until = None
        cred.updated_at = datetime.now(timezone.utc)
        await self.db.flush()

    # ── Email verification ────────────────────────────────
    async def create_email_token(self, user_id: uuid.UUID, email: str, token_hash: str) -> EmailVerificationToken:
        now = datetime.now(timezone.utc)
        tok = EmailVerificationToken(
            user_id=user_id, email=email, token_hash=token_hash,
            expires_at=now + timedelta(hours=24), created_at=now,
        )
        self.db.add(tok)
        await self.db.flush()
        return tok

    async def get_email_token(self, token_hash: str) -> EmailVerificationToken | None:
        r = await self.db.execute(
            select(EmailVerificationToken)
            .where(EmailVerificationToken.token_hash == token_hash,
                   EmailVerificationToken.used_at.is_(None))
        )
        return r.scalar_one_or_none()

    # ── Password reset ────────────────────────────────────
    async def create_reset_token(self, user_id: uuid.UUID, token_hash: str, ip: Optional[str]) -> PasswordResetToken:
        now = datetime.now(timezone.utc)
        tok = PasswordResetToken(
            user_id=user_id, token_hash=token_hash,
            expires_at=now + timedelta(hours=1),
            ip_requested=ip, created_at=now,
        )
        self.db.add(tok)
        await self.db.flush()
        return tok

    async def get_reset_token(self, token_hash: str) -> PasswordResetToken | None:
        now = datetime.now(timezone.utc)
        r = await self.db.execute(
            select(PasswordResetToken)
            .where(PasswordResetToken.token_hash == token_hash,
                   PasswordResetToken.used_at.is_(None),
                   PasswordResetToken.expires_at > now)
        )
        return r.scalar_one_or_none()

    # ── Login attempt logging ─────────────────────────────
    async def log_attempt(self, user_id, identifier: str, method: str,
                          success: bool, failure_reason: Optional[str], ip: str) -> None:
        now = datetime.now(timezone.utc)
        attempt = LoginAttempt(
            user_id=user_id, identifier=identifier, method=method,
            success=success, failure_reason=failure_reason,
            ip_address=ip, created_at=now,
        )
        self.db.add(attempt)
        await self.db.flush()

    # ── Refresh tokens ────────────────────────────────────
    async def create_refresh_token(self, user_id: uuid.UUID, token_hash: str,
                                   family_id: uuid.UUID, ip: Optional[str],
                                   user_agent: Optional[str]) -> RefreshToken:
        now = datetime.now(timezone.utc)
        tok = RefreshToken(
            user_id=user_id, token_hash=token_hash, family_id=family_id,
            expires_at=now + timedelta(days=30),
            ip_address=ip, user_agent=user_agent, created_at=now,
        )
        self.db.add(tok)
        await self.db.flush()
        return tok

    async def get_refresh_token(self, token_hash: str) -> RefreshToken | None:
        r = await self.db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        )
        return r.scalar_one_or_none()

    async def revoke_token_family(self, family_id: uuid.UUID, reason: str) -> None:
        now = datetime.now(timezone.utc)
        await self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.family_id == family_id, RefreshToken.is_revoked.is_(False))
            .values(is_revoked=True, revoked_reason=reason)
        )

    async def revoke_all_user_tokens(self, user_id: uuid.UUID) -> None:
        await self.db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.is_revoked.is_(False))
            .values(is_revoked=True, revoked_reason="password_change")
        )
