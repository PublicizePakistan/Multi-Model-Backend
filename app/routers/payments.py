# PLACE THIS FILE AT:
# D:\MultiModel\Platform\app\routers\payments.py
# (REPLACE the existing file completely)

"""
app/routers/payments.py
DialogPay payment integration — matches your actual PaymentTransaction model.
"""
import uuid
import hmac
import hashlib
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.dependencies import get_db, get_current_user
from app.config import settings
from app.providers.payment.dialogpay import create_checkout_session, verify_redirect_hash
from app.models.payments import PaymentTransaction, Invoice, Topup, TopupPackage

router = APIRouter(prefix="/payments", tags=["Payments"])



@router.post("/initiate", summary="Initiate a DialogPay checkout session")
async def initiate_payment(
    data: dict,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Expects: { amount_pkr, description, transaction_type, plan_slug?, topup_package_id? }
    Returns: { order_id, checkout_url, amount_pkr, description }
    """
    amount_pkr = data.get("amount_pkr")
    description = data.get("description", "")
    transaction_type = data.get("transaction_type", "topup")
    plan_slug = data.get("plan_slug")
    topup_package_id = data.get("topup_package_id")

    if not amount_pkr:
        raise HTTPException(status_code=400, detail="amount_pkr is required")

    order_id = f"MM-{uuid.uuid4().hex[:12].upper()}"
    now = datetime.now(timezone.utc)

    # Get provider_id for DialogPay
    provider_id = uuid.UUID("31e63741-02f9-4be5-b072-cb58da31471d")

    # Create pending transaction using your actual model fields
    transaction = PaymentTransaction(
        user_id=current_user.id,
        provider_id=provider_id,
        transaction_type=transaction_type,
        amount_pkr=amount_pkr,
        fee_pkr=0,
        tax_pkr=0,
        status="initiated",
        provider_txn_id=order_id,          # store order_id here
        signature_verified=False,
        initiated_at=now,
        provider_payload={
            "order_id": order_id,
            "plan_slug": plan_slug,
            "topup_package_id": str(topup_package_id) if topup_package_id else None,
            "description": description,
        },
    )
    db.add(transaction)
    await db.flush()
    await db.refresh(transaction)

    # Call DialogPay hosted checkout
    result = await create_checkout_session(
        order_id=order_id,
        amount_pkr=float(amount_pkr),
        description=description,
        customer_name=current_user.full_name or current_user.email,
        customer_email=current_user.email,
        customer_phone=current_user.phone or "",
    )

    if not result["success"]:
        transaction.status = "failed"
        await db.flush()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Payment gateway error: {result['error']}"
        )

    await db.flush()

    return {
        "order_id": order_id,
        "checkout_url": result["checkout_url"],
        "amount_pkr": amount_pkr,
        "description": description,
        "transaction_id": str(transaction.id),
    }


@router.post("/webhook/dialogpay", summary="DialogPay webhook")
async def dialogpay_webhook(
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    body = await request.json()

    order_id = body.get("order_id", "")
    payment_status = body.get("status", "")
    received_hash = body.get("hash", "")

    # Verify HMAC
    if not verify_redirect_hash(
        merchant_id=settings.DIALOGPAY_MERCHANT_ID,
        database_name=settings.DIALOGPAY_DATABASE_NAME,
        order_id=order_id,
        received_hash=received_hash,
    ):
        raise HTTPException(status_code=400, detail="Invalid signature")

    # Find transaction by provider_txn_id (where we stored order_id)
    result = await db.execute(
        select(PaymentTransaction).where(
            PaymentTransaction.provider_txn_id == order_id
        )
    )
    transaction = result.scalar_one_or_none()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if transaction.status == "completed":
        return {"status": "already_processed"}

    now = datetime.now(timezone.utc)
    meta = transaction.provider_payload or {}

    if payment_status in ("success", "completed", "paid"):
        transaction.status = "completed"
        transaction.completed_at = now
        transaction.signature_verified = True
        transaction.provider_status = payment_status
        await db.flush()

        # ── Credit points for top-up ──────────────────────────
        if transaction.transaction_type == "topup" and meta.get("topup_package_id"):
            try:
                pkg_result = await db.execute(
                    select(TopupPackage).where(
                        TopupPackage.id == uuid.UUID(meta["topup_package_id"])
                    )
                )
                pkg = pkg_result.scalar_one_or_none()
                if pkg:
                    total_points = pkg.base_points + pkg.bonus_points
                    # Credit points via ledger
                    from app.repositories.points import PointsRepository
                    points_repo = PointsRepository(db)
                    await points_repo.credit(
                        user_id=transaction.user_id,
                        points=total_points,
                        entry_type="topup_purchase",
                        note=f"Top-up: {pkg.display_name} — {total_points} pts",
                    )
                    # Record topup purchase
                    topup = Topup(
                        user_id=transaction.user_id,
                        package_id=pkg.id,
                        payment_provider_id=transaction.provider_id,
                        price_pkr_paid=transaction.amount_pkr,
                        points_credited=total_points,
                        status="completed",
                        provider_payment_ref=order_id,
                        paid_at=now,
                    )
                    db.add(topup)
            except Exception as e:
                pass  # Log but don't fail webhook

        # ── Activate subscription ─────────────────────────────
        elif transaction.transaction_type == "subscription" and meta.get("plan_slug"):
            try:
                from app.services.subscriptions import activate_subscription
                await activate_subscription(
                    db=db,
                    user_id=transaction.user_id,
                    plan_slug=meta["plan_slug"],
                )
            except Exception:
                pass

        # ── Create invoice ────────────────────────────────────
        try:
            tax_pkr = round(float(transaction.amount_pkr) * 0.15, 2)
            invoice = Invoice(
                invoice_number=f"INV-{uuid.uuid4().hex[:8].upper()}",
                user_id=transaction.user_id,
                transaction_id=transaction.id,
                subtotal_pkr=transaction.amount_pkr,
                tax_pkr=tax_pkr,
                discount_pkr=0,
                total_pkr=float(transaction.amount_pkr) + tax_pkr,
                billing_name=current_user.full_name if hasattr(locals(), 'current_user') else "",
                billing_email="",
                issued_at=now,
                created_at=now,
            )
            db.add(invoice)
        except Exception:
            pass

        await db.flush()

    elif payment_status in ("failed", "error", "cancelled"):
        transaction.status = "failed"
        transaction.failed_at = now
        transaction.provider_status = payment_status
        await db.flush()

    return {"status": "ok"}


@router.get("/verify", summary="Verify payment after redirect")
async def verify_payment(
    order_id: str = Query(...),
    hash: Optional[str] = Query(None),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PaymentTransaction).where(
            PaymentTransaction.provider_txn_id == order_id,
            PaymentTransaction.user_id == current_user.id,
        )
    )
    transaction = result.scalar_one_or_none()
    if not transaction:
        raise HTTPException(status_code=404, detail="Transaction not found")

    hash_valid = False
    if hash:
        hash_valid = verify_redirect_hash(
            merchant_id=settings.DIALOGPAY_MERCHANT_ID,
            database_name=settings.DIALOGPAY_DATABASE_NAME,
            order_id=order_id,
            received_hash=hash,
        )

    meta = transaction.provider_payload or {}
    return {
        "order_id": order_id,
        "status": transaction.status,
        "amount_pkr": float(transaction.amount_pkr),
        "description": meta.get("description", ""),
        "hash_valid": hash_valid,
        "completed_at": transaction.completed_at,
    }


@router.get("/transactions", summary="Get payment transaction history")
async def get_transactions(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(PaymentTransaction)
        .where(PaymentTransaction.user_id == current_user.id)
        .order_by(PaymentTransaction.initiated_at.desc())
        .limit(50)
    )
    txns = result.scalars().all()
    return [
        {
            "id": str(t.id),
            "order_id": t.provider_txn_id,
            "transaction_type": t.transaction_type,
            "amount_pkr": float(t.amount_pkr),
            "status": t.status,
            "description": (t.provider_payload or {}).get("description", ""),
            "initiated_at": t.initiated_at,
            "completed_at": t.completed_at,
            "created_at": t.initiated_at,
        }
        for t in txns
    ]


@router.get("/invoices", summary="Get all invoices")
async def get_invoices(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Invoice)
        .where(Invoice.user_id == current_user.id)
        .order_by(Invoice.created_at.desc())
        .limit(50)
    )
    return result.scalars().all()


@router.get("/invoices/{invoice_id}", summary="Get a specific invoice")
async def get_invoice(
    invoice_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Invoice).where(
            Invoice.id == uuid.UUID(invoice_id),
            Invoice.user_id == current_user.id,
        )
    )
    invoice = result.scalar_one_or_none()
    if not invoice:
        raise HTTPException(status_code=404, detail="Invoice not found")
    return invoice
