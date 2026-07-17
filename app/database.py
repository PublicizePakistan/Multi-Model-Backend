"""
app/database.py
Async SQLAlchemy engine, session factory, and Base class.
All models inherit from Base.
"""
from sqlalchemy.ext.asyncio import (
    create_async_engine,
    AsyncSession,
    async_sessionmaker,
)
from sqlalchemy.orm import DeclarativeBase
from app.config import settings


# ── Engine ────────────────────────────────────────────────────
engine = create_async_engine(
    settings.DATABASE_URL,
    echo=settings.DEBUG,          # logs SQL queries in dev
    pool_pre_ping=True,           # tests connection before using from pool
    pool_size=10,
    max_overflow=20,
)

# ── Session factory ───────────────────────────────────────────
AsyncSessionLocal = async_sessionmaker(
    engine,
    class_=AsyncSession,
    expire_on_commit=False,       # objects stay usable after commit
)


# ── Base class for all models ─────────────────────────────────
class Base(DeclarativeBase):
    pass
