from __future__ import annotations
import hashlib
import secrets
from passlib.context import CryptContext
from app.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def hash_password(plain: str) -> str:
    # Hash the pepper separately then combine to avoid 72 byte bcrypt limit
    peppered = hashlib.sha256((plain + settings.PASSWORD_PEPPER).encode()).hexdigest()
    return pwd_context.hash(peppered)


def verify_password(plain: str, hashed: str) -> bool:
    peppered = hashlib.sha256((plain + settings.PASSWORD_PEPPER).encode()).hexdigest()
    return pwd_context.verify(peppered, hashed)


def hash_token(raw: str) -> str:
    """SHA-256 hash for reset tokens, OTP codes, refresh tokens."""
    return hashlib.sha256(raw.encode()).hexdigest()


def generate_token(nbytes: int = 32) -> str:
    """Cryptographically random hex token."""
    return secrets.token_hex(nbytes)


def generate_otp() -> str:
    """6-digit numeric OTP."""
    return str(secrets.randbelow(900000) + 100000)