from __future__ import annotations
"""app/services/auth/register.py"""
import uuid, secrets, string
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.users import UserRepository
from app.repositories.auth import AuthRepository
from app.models.users import User, UserPreference
from app.utils.hashing import hash_password, hash_token, generate_token
from app.schemas.auth import RegisterRequest


def _make_referral_code() -> str:
    chars = string.ascii_uppercase + string.digits
    return "".join(secrets.choice(chars) for _ in range(8))


async def create_user(db: AsyncSession, data: RegisterRequest) -> User:
    user_repo = UserRepository(db)
    auth_repo = AuthRepository(db)

    # 1. Check email unique
    if await user_repo.email_exists(data.email):
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail="An account with this email already exists")

    # 2. Resolve referrer
    referred_by = None
    if data.referral_code:
        referrer = await user_repo.get_by_referral_code(data.referral_code)
        if referrer:
            referred_by = referrer.id

    # 3. Create user
    now = datetime.now(timezone.utc)
    user = User(
        email=data.email.lower(),
        full_name=data.full_name,
        phone=data.phone,
        preferred_lang=data.preferred_lang,
        referral_code=_make_referral_code(),
        referred_by=referred_by,
        created_at=now,
        updated_at=now,
    )
    db.add(user)
    await db.flush()

    # 4. Create credentials
    await auth_repo.create_credentials(user.id, hash_password(data.password))

    # 5. Create default preferences
    prefs = UserPreference(user_id=user.id, created_at=now, updated_at=now)
    db.add(prefs)
    await db.flush()

    # 6. Create email verification token
    raw_token = generate_token()
    token_hash = hash_token(raw_token)
    await auth_repo.create_email_token(user.id, data.email, token_hash)

    # 7. Send verification email (async, via Celery)
    try:
        from app.workers.email_tasks import send_email
        send_email.delay(
            to=data.email,
            subject="Verify your AI Platform email",
            body=f"Click to verify: https://yourdomain.com/verify-email/{raw_token}",
        )
    except Exception:
        pass  # Never fail registration because of email

    return user
