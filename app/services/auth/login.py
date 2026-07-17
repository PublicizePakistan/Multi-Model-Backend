from __future__ import annotations
"""app/services/auth/login.py"""
import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.users import UserRepository
from app.repositories.auth import AuthRepository
from app.models.users import User
from app.utils.hashing import verify_password, generate_token, hash_token
from app.utils.tokens import create_access_token, create_refresh_jwt
from app.schemas.auth import TokenResponse
from app.exceptions.http import AccountLockedError, InvalidTokenError


async def authenticate(
    db: AsyncSession,
    email: str,
    password: str,
    ip: str = "",
    user_agent: str = "",
) -> tuple[User, TokenResponse]:
    user_repo = UserRepository(db)
    auth_repo = AuthRepository(db)

    # 1. Find user — same error for wrong email or password (security)
    user = await user_repo.get_by_email(email)
    if not user:
        await auth_repo.log_attempt(None, email, "password", False, "user_not_found", ip)
        raise InvalidTokenError("Invalid email or password")

    # 2. Check account status
    if user.status == "suspended":
        raise InvalidTokenError("Account is suspended")
    if user.status == "deleted":
        raise InvalidTokenError("Account not found")

    # 3. Get credentials
    creds = await auth_repo.get_credentials(user.id)
    if not creds or not creds.password_hash:
        raise InvalidTokenError("Invalid email or password")

    # 4. Check lock
    now = datetime.now(timezone.utc)
    if creds.locked_until and creds.locked_until > now:
        raise AccountLockedError()

    # 5. Verify password
    if not verify_password(password, creds.password_hash):
        await auth_repo.increment_failures(creds)
        if creds.failed_login_count >= 4:  # this is the 5th attempt
            await auth_repo.lock_account(creds, minutes=15)
        await auth_repo.log_attempt(user.id, email, "password", False, "wrong_password", ip)
        raise InvalidTokenError("Invalid email or password")

    # 6. Success — reset failures
    await auth_repo.reset_failures(creds)

    # 7. Issue tokens
    access = create_access_token(str(user.id), creds.password_version)
    raw_refresh = generate_token()
    refresh_hash = hash_token(raw_refresh)
    family_id = uuid.uuid4()
    await auth_repo.create_refresh_token(user.id, refresh_hash, family_id, ip, user_agent)

    # 8. Log success
    await auth_repo.log_attempt(user.id, email, "password", True, None, ip)

    # 9. Update last login
    user.last_login_at = now
    await db.flush()

    return user, TokenResponse(access_token=access, refresh_token=raw_refresh)
