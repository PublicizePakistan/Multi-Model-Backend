"""
app/services/billing/payments.py
Payment processing service.
Handles initiation, webhook processing, and invoice generation.
"""
from typing import Optional
from datetime import datetime, timezone
from decimal import Decimal
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from app.models.payments import PaymentTransaction, Invoice, TaxRate
from app.models.subscriptions import Subscription
from app.models.payments import Topup
from app.models.users import User
from app.providers.payment.safepay import initiate_payment, verify_webhook_signature
from fastapi import HTTPException, status


async def initiate_payment_flow(
    db: AsyncSession,
    user_id: uuid.UUID,
    payment_type: str,
    reference_id: uuid.UUID,
    amount_pkr: Decimal,
) -> dict:
    """
    Initiate a payment with Safepay.
    Creates a pending transaction record.
    Returns payment URL.
    """
    # 1. Get default payment provider
    from app.models.providers import Provider
    result = await db.execute(
        select(Provider).where(
            Provider.provider_type == 'payment',
            Provider.is_default == True,
            Provider.is_active == True,
        )
    )
    provider = result.scalar_one_or_none()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment provider not configured"
        )

    # 2. Get user details
    user_result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = user_result.scalar_one_or_none()

    # 3. Calculate tax
    tax_result = await db.execute(
        select(TaxRate).where(
            TaxRate.country_code == 'PK',
            TaxRate.is_active == True,
        )
    )
    tax_rate = tax_result.scalar_one_or_none()
    tax_pct = tax_rate.rate_pct if tax_rate else Decimal('0')
    tax_pkr = (amount_pkr * tax_pct / 100).quantize(Decimal('0.01'))
    fee_pkr = Decimal('0')

    # 4. Create pending transaction
    now = datetime.now(timezone.utc)
    order_id = str(uuid.uuid4())
    transaction = PaymentTransaction(
        user_id=user_id,
        provider_id=provider.id,
        transaction_type=payment_type,
        reference_id=reference_id,
        reference_type=payment_type,
        amount_pkr=amount_pkr,
        fee_pkr=fee_pkr,
        tax_pkr=tax_pkr,
        status='initiated',
        signature_verified=False,
        initiated_at=now,
    )
    db.add(transaction)
    await db.flush()
    await db.refresh(transaction)

    # 5. Initiate Safepay payment
    payment_result = await initiate_payment(
        amount_pkr=float(amount_pkr + tax_pkr),
        order_id=order_id,
        customer_email=user.email if user else "",
        customer_name=user.full_name or "Customer",
        redirect_url="https://yourdomain.com/payment/complete",
    )

    if not payment_result["success"]:
        transaction.status = 'failed'
        await db.flush()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Payment initiation failed: {payment_result['error']}"
        )

    # 6. Update transaction with provider reference
    transaction.provider_txn_id = payment_result.get("tracker")
    await db.flush()

    return {
        "transaction_id": str(transaction.id),
        "payment_url": payment_result["payment_url"],
        "amount_pkr": float(amount_pkr),
        "tax_pkr": float(tax_pkr),
        "total_pkr": float(amount_pkr + tax_pkr),
        "status": "initiated",
    }


async def process_webhook(
    db: AsyncSession,
    raw_body: str,
    signature: str,
    provider_name: str = "safepay",
) -> dict:
    """
    Process incoming payment webhook.
    Verifies signature, updates transaction, activates subscription or credits topup.
    """
    # 1. Verify signature
    sig_valid = verify_webhook_signature(raw_body, signature)

    # 2. Get provider
    from app.models.providers import Provider
    result = await db.execute(
        select(Provider).where(Provider.name == provider_name)
    )
    provider = result.scalar_one_or_none()

    # 3. Save webhook log
    import json as json_mod
    now = datetime.now(timezone.utc)
    await db.execute(
        text("""
            INSERT INTO payment_webhooks
            (id, provider_id, event_type, signature_hash,
             signature_valid, raw_body, is_processed, created_at)
            VALUES
            (:id, :provider_id, :event_type, :signature_hash,
             :signature_valid, :raw_body, :is_processed, :created_at)
        """),
        {
            "id": uuid.uuid4(),
            "provider_id": provider.id if provider else None,
            "event_type": "payment.completed",
            "signature_hash": signature,
            "signature_valid": sig_valid,
            "raw_body": raw_body,
            "is_processed": False,
            "created_at": now,
        }
    )

    if not sig_valid:
        return {"status": "rejected", "reason": "invalid_signature"}

    # 4. Parse payload
    try:
        payload = json_mod.loads(raw_body)
    except Exception:
        return {"status": "rejected", "reason": "invalid_payload"}

    tracker = payload.get("tracker") or payload.get("reference")
    payment_status = payload.get("status", "").lower()

    if not tracker:
        return {"status": "ignored", "reason": "no_tracker"}

    # 5. Find transaction
    txn_result = await db.execute(
        select(PaymentTransaction).where(
            PaymentTransaction.provider_txn_id == tracker
        )
    )
    transaction = txn_result.scalar_one_or_none()

    if not transaction:
        return {"status": "ignored", "reason": "transaction_not_found"}

    # 6. Update transaction status
    if payment_status in ['paid', 'completed', 'success']:
        transaction.status = 'completed'
        transaction.completed_at = now
        transaction.signature_verified = True

        # 7. Activate subscription or credit topup
        if transaction.transaction_type == 'subscription':
            await _activate_subscription(db, transaction)
        elif transaction.transaction_type == 'topup':
            await _complete_topup(db, transaction)

        # 8. Generate invoice
        await _generate_invoice(db, transaction)

    elif payment_status in ['failed', 'cancelled']:
        transaction.status = 'failed'
        transaction.failed_at = now

    await db.flush()
    return {"status": "processed", "transaction_id": str(transaction.id)}


async def _activate_subscription(
    db: AsyncSession,
    transaction: PaymentTransaction,
) -> None:
    """Activate subscription after successful payment."""
    if not transaction.reference_id:
        return
    result = await db.execute(
        select(Subscription).where(Subscription.id == transaction.reference_id)
    )
    subscription = result.scalar_one_or_none()
    if subscription:
        subscription.status = 'active'
        await db.flush()


async def _complete_topup(
    db: AsyncSession,
    transaction: PaymentTransaction,
) -> None:
    """Mark topup as paid after successful payment."""
    if not transaction.reference_id:
        return
    result = await db.execute(
        select(Topup).where(Topup.id == transaction.reference_id)
    )
    topup = result.scalar_one_or_none()
    if topup:
        topup.status = 'paid'
        topup.paid_at = datetime.now(timezone.utc)
        await db.flush()


async def _generate_invoice(
    db: AsyncSession,
    transaction: PaymentTransaction,
) -> Invoice:
    """Generate invoice for a completed payment."""
    # Get user
    user_result = await db.execute(
        select(User).where(User.id == transaction.user_id)
    )
    user = user_result.scalar_one_or_none()

    # Generate invoice number
    now = datetime.now(timezone.utc)
    count_result = await db.execute(
        text("SELECT COUNT(*) FROM invoices")
    )
    count = count_result.scalar() or 0
    invoice_number = f"INV-{now.year}-{str(count + 1).zfill(6)}"

    invoice = Invoice(
        invoice_number=invoice_number,
        user_id=transaction.user_id,
        transaction_id=transaction.id,
        subtotal_pkr=transaction.amount_pkr,
        tax_pkr=transaction.tax_pkr,
        discount_pkr=Decimal('0'),
        total_pkr=transaction.amount_pkr + transaction.tax_pkr,
        billing_name=user.full_name or "Customer" if user else "Customer",
        billing_email=user.email if user else "",
        issued_at=now,
        paid_at=now,
        created_at=now,
    )
    db.add(invoice)
    await db.flush()
    return invoice


async def get_invoices(
    db: AsyncSession,
    user_id: uuid.UUID,
):
    """Get all invoices for a user."""
    result = await db.execute(
        select(Invoice)
        .where(Invoice.user_id == user_id)
        .order_by(Invoice.issued_at.desc())
    )
    return result.scalars().all()


async def get_transactions(
    db: AsyncSession,
    user_id: uuid.UUID,
):
    """Get all payment transactions for a user."""
    result = await db.execute(
        select(PaymentTransaction)
        .where(PaymentTransaction.user_id == user_id)
        .order_by(PaymentTransaction.initiated_at.desc())
    )
    return result.scalars().all()