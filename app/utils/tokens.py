from __future__ import annotations
from typing import Optional, Dict, List, Any
"""app/utils/tokens.py — JWT creation and decoding"""
from datetime import datetime, timedelta, timezone
from jose import jwt, JWTError
from app.config import settings

def create_access_token(user_id: str, password_version: int) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    return jwt.encode(
        {"sub": user_id, "pv": password_version, "exp": expire, "type": "access"},
        settings.SECRET_KEY, algorithm="HS256",
    )

def create_refresh_jwt(user_id: str) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    return jwt.encode(
        {"sub": user_id, "exp": expire, "type": "refresh"},
        settings.REFRESH_SECRET_KEY, algorithm="HS256",
    )

def decode_access_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        return payload if payload.get("type") == "access" else None
    except JWTError:
        return None

def decode_refresh_token(token: str) -> Optional[dict]:
    try:
        payload = jwt.decode(token, settings.REFRESH_SECRET_KEY, algorithms=["HS256"])
        return payload if payload.get("type") == "refresh" else None
    except JWTError:
        return None
