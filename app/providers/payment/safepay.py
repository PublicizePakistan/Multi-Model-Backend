"""
app/providers/payment/safepay.py
Safepay payment gateway integration.
Handles payment initiation and webhook verification.
"""
import hmac
import hashlib
import json
from typing import Optional
import httpx
from app.config import settings


def verify_webhook_signature(
    payload: str,
    signature: str,
) -> bool:
    """
    Verify Safepay webhook HMAC signature.
    Safepay signs the payload with your webhook secret.
    """
    if not settings.SAFEPAY_WEBHOOK_SECRET:
        return True  # Skip verification in dev if not configured

    expected = hmac.new(
        settings.SAFEPAY_WEBHOOK_SECRET.encode(),
        payload.encode(),
        hashlib.sha256,
    ).hexdigest()

    return hmac.compare_digest(expected, signature)


async def initiate_payment(
    amount_pkr: float,
    order_id: str,
    customer_email: str,
    customer_name: str,
    redirect_url: str,
) -> dict:
    """
    Create a payment session with Safepay.
    Returns payment URL to redirect user to.
    """
    if not settings.SAFEPAY_SECRET_KEY:
        # Dev mode — return mock payment URL
        return {
            "success": True,
            "payment_url": f"https://sandbox.api.getsafepay.com/mock?order={order_id}",
            "tracker": f"mock-tracker-{order_id}",
            "error": None,
        }

    headers = {
        "X-SFPY-MERCHANT-SECRET": settings.SAFEPAY_SECRET_KEY,
        "Content-Type": "application/json",
    }

    payload = {
        "merchant": {"order_id": order_id},
        "intent": "CYBERSOURCE",
        "mode": "payment",
        "currency": "PKR",
        "amount": int(amount_pkr * 100),  # Safepay uses paisa
        "customer": {
            "email": customer_email,
            "name": customer_name,
        },
        "redirect_url": redirect_url,
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{settings.SAFEPAY_BASE_URL}/order/create",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()

        return {
            "success": True,
            "payment_url": data.get("redirect_url"),
            "tracker": data.get("tracker"),
            "error": None,
        }

    except Exception as e:
        return {
            "success": False,
            "payment_url": None,
            "tracker": None,
            "error": str(e),
        }