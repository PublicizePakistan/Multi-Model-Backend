# PLACE THIS FILE AT:
# D:\MultiModel\Platform\app\schemas\payments.py
# (REPLACE the existing file completely)

from typing import Optional
from decimal import Decimal
import uuid
from datetime import datetime
from pydantic import BaseModel


class PaymentInitiateRequest(BaseModel):
    amount_pkr: Decimal
    description: str
    transaction_type: str  # "topup" or "subscription"
    plan_slug: Optional[str] = None
    topup_package_id: Optional[uuid.UUID] = None


class PaymentInitiateResponse(BaseModel):
    order_id: str
    checkout_url: str
    amount_pkr: Decimal
    description: str


class PaymentTransactionResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: uuid.UUID
    order_id: str
    transaction_type: str
    amount_pkr: Decimal
    status: str
    description: Optional[str]
    initiated_at: Optional[datetime]
    completed_at: Optional[datetime]
    created_at: datetime


class InvoiceResponse(BaseModel):
    model_config = {"from_attributes": True}
    id: uuid.UUID
    invoice_number: str
    amount_pkr: Decimal
    tax_pkr: Optional[Decimal]
    total_pkr: Optional[Decimal]
    issued_at: Optional[datetime]
    created_at: datetime
