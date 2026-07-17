import uuid
from datetime import datetime
from decimal import Decimal
from typing import Optional
from sqlalchemy import String, Boolean, Text, Integer, ForeignKey, DateTime, Numeric, SmallInteger
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import Mapped, mapped_column
from app.database import Base
from app.models.base import TimestampMixin


class TopupPackage(Base, TimestampMixin):
    __tablename__ = "topup_packages"
    id:           Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    slug:         Mapped[str]       = mapped_column(String(50), unique=True, nullable=False)
    display_name: Mapped[str]       = mapped_column(String(100), nullable=False)
    price_pkr:    Mapped[Decimal]   = mapped_column(Numeric(12, 2), nullable=False)
    base_points:  Mapped[int]       = mapped_column(Integer, nullable=False)
    bonus_points: Mapped[int]       = mapped_column(Integer, default=0, nullable=False)
    is_active:    Mapped[bool]      = mapped_column(Boolean, default=True, nullable=False)
    sort_order:   Mapped[int]       = mapped_column(SmallInteger, default=0, nullable=False)


class Topup(Base, TimestampMixin):
    __tablename__ = "topups"
    id:                   Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:              Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    package_id:           Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("topup_packages.id"), nullable=False)
    payment_provider_id:  Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("providers.id"), nullable=False)
    price_pkr_paid:       Mapped[Decimal]            = mapped_column(Numeric(12, 2), nullable=False)
    points_credited:      Mapped[int]                = mapped_column(Integer, nullable=False)
    status:               Mapped[str]                = mapped_column(String(20), default="pending", nullable=False)
    provider_payment_ref: Mapped[Optional[str]]      = mapped_column(String(255), nullable=True)
    paid_at:              Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    expires_at:           Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    is_expired:           Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    metadata_:            Mapped[dict]               = mapped_column("metadata", JSONB, default=dict)


class PaymentTransaction(Base, TimestampMixin):
    __tablename__ = "payment_transactions"
    id:                Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:           Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    provider_id:       Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("providers.id"), nullable=False)
    transaction_type:  Mapped[str]                = mapped_column(String(30), nullable=False)
    reference_id:      Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), nullable=True)
    reference_type:    Mapped[Optional[str]]      = mapped_column(String(20), nullable=True)
    amount_pkr:        Mapped[Decimal]            = mapped_column(Numeric(12, 2), nullable=False)
    fee_pkr:           Mapped[Decimal]            = mapped_column(Numeric(12, 2), default=0, nullable=False)
    tax_pkr:           Mapped[Decimal]            = mapped_column(Numeric(12, 2), default=0, nullable=False)
    status:            Mapped[str]                = mapped_column(String(20), default="initiated", nullable=False)
    provider_txn_id:   Mapped[Optional[str]]      = mapped_column(String(255), unique=True, nullable=True)
    provider_status:   Mapped[Optional[str]]      = mapped_column(String(50), nullable=True)
    provider_payload:  Mapped[Optional[dict]]     = mapped_column(JSONB, nullable=True)
    signature_verified:Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    initiated_at:      Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    completed_at:      Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    failed_at:         Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    retry_count:       Mapped[int]                = mapped_column(SmallInteger, default=0, nullable=False)


class PaymentWebhook(Base):
    __tablename__ = "payment_webhooks"
    id:               Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    provider_id:      Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("providers.id"), nullable=False)
    event_type:       Mapped[str]                = mapped_column(String(100), nullable=False)
    idempotency_key:  Mapped[Optional[str]]      = mapped_column(String(255), unique=True, nullable=True)
    signature_hash:   Mapped[Optional[str]]      = mapped_column(String(255), nullable=True)
    signature_valid:  Mapped[Optional[bool]]     = mapped_column(Boolean, nullable=True)
    raw_headers:      Mapped[Optional[dict]]     = mapped_column(JSONB, nullable=True)
    raw_body:         Mapped[str]                = mapped_column(Text, nullable=False)
    is_processed:     Mapped[bool]               = mapped_column(Boolean, default=False, nullable=False)
    processed_at:     Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    error_message:    Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    created_at:       Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)


class TaxRate(Base):
    __tablename__ = "tax_rates"
    id:               Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name:             Mapped[str]                = mapped_column(String(200), nullable=False)
    country_code:     Mapped[str]                = mapped_column(String(3), default="PK", nullable=False)
    province_code:    Mapped[Optional[str]]      = mapped_column(String(10), nullable=True)
    transaction_type: Mapped[Optional[str]]      = mapped_column(String(50), nullable=True)
    rate_pct:         Mapped[Decimal]            = mapped_column(Numeric(5, 2), nullable=False)
    is_active:        Mapped[bool]               = mapped_column(Boolean, default=True, nullable=False)
    effective_from:   Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    effective_until:  Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at:       Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)


class Invoice(Base):
    __tablename__ = "invoices"
    id:             Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    invoice_number: Mapped[str]                = mapped_column(String(50), unique=True, nullable=False)
    user_id:        Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    transaction_id: Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("payment_transactions.id"), nullable=False)
    subscription_id:Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=True)
    topup_id:       Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("topups.id"), nullable=True)
    subtotal_pkr:   Mapped[Decimal]            = mapped_column(Numeric(12, 2), nullable=False)
    tax_pkr:        Mapped[Decimal]            = mapped_column(Numeric(12, 2), default=0, nullable=False)
    discount_pkr:   Mapped[Decimal]            = mapped_column(Numeric(12, 2), default=0, nullable=False)
    total_pkr:      Mapped[Decimal]            = mapped_column(Numeric(12, 2), nullable=False)
    tax_rate_id:    Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("tax_rates.id"), nullable=True)
    billing_name:   Mapped[str]                = mapped_column(String(255), nullable=False)
    billing_email:  Mapped[str]                = mapped_column(String(255), nullable=False)
    billing_phone:  Mapped[Optional[str]]      = mapped_column(String(20), nullable=True)
    issued_at:      Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)
    paid_at:        Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    pdf_url:        Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    created_at:     Mapped[datetime]           = mapped_column(DateTime(timezone=True), nullable=False)


class RefundRequest(Base, TimestampMixin):
    __tablename__ = "refund_requests"
    id:               Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id:          Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    transaction_id:   Mapped[uuid.UUID]          = mapped_column(UUID(as_uuid=True), ForeignKey("payment_transactions.id"), nullable=False)
    subscription_id:  Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=True)
    reason_category:  Mapped[str]                = mapped_column(String(50), nullable=False)
    reason_detail:    Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    amount_requested: Mapped[Decimal]            = mapped_column(Numeric(12, 2), nullable=False)
    status:           Mapped[str]                = mapped_column(String(20), default="pending", nullable=False)
    reviewed_by:      Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), nullable=True)
    reviewed_at:      Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    rejection_reason: Mapped[Optional[str]]      = mapped_column(Text, nullable=True)
    refund_txn_id:    Mapped[Optional[uuid.UUID]]= mapped_column(UUID(as_uuid=True), ForeignKey("payment_transactions.id"), nullable=True)
