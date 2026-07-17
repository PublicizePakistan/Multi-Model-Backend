import uuid
from typing import Optional
from sqlalchemy import String, Boolean, Text, SmallInteger, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID, JSONB, ARRAY
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class ProviderType(Base):
    __tablename__ = "provider_types"
    id:   Mapped[int] = mapped_column(SmallInteger, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)


class Provider(Base, TimestampMixin):
    __tablename__ = "providers"
    id:                   Mapped[uuid.UUID]      = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_type:        Mapped[str]             = mapped_column(String(50), nullable=False)
    name:                 Mapped[str]             = mapped_column(String(100), nullable=False)
    display_name:         Mapped[str]             = mapped_column(String(200), nullable=False)
    is_active:            Mapped[bool]            = mapped_column(Boolean, default=True, nullable=False)
    is_default:           Mapped[bool]            = mapped_column(Boolean, default=False, nullable=False)
    config:               Mapped[Optional[dict]]  = mapped_column(JSONB, nullable=True)
    secret_ref:           Mapped[Optional[str]]   = mapped_column(String(200), nullable=True)
    supported_currencies: Mapped[Optional[list]]  = mapped_column(ARRAY(Text), nullable=True)
    __table_args__ = (UniqueConstraint("provider_type", "name", name="uq_provider_type_name"),)
