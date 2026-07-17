# PLACE THIS FILE AT:
# D:\MultiModel\Platform\app\providers\payment\dialogpay.py
# (REPLACE the existing file completely)

"""
app/providers/payment/dialogpay.py
DialogPay Hosted Checkout integration.
Live URL: https://checkout-ms.dialog-pay.com
Endpoint: POST /api/v1/checkout/session
Auth: HTTP Basic Auth (username:password)
"""
import hmac
import hashlib
import httpx
from app.config import settings

DIALOGPAY_LIVE_URL = "https://checkout-ms.dialog-pay.com"
DIALOGPAY_STAGING_URL = "https://checkout-ms.dev.dialog-pay.com"


def get_base_url() -> str:
    base = getattr(settings, 'DIALOGPAY_BASE_URL', DIALOGPAY_LIVE_URL)
    # If still set to old wrong value, use live URL
    if 'checkout.dialogpay.net' in base:
        return DIALOGPAY_LIVE_URL
    return base


def verify_redirect_hash(
    merchant_id: str,
    database_name: str,
    order_id: str,
    received_hash: str,
) -> bool:
    """Verify HMAC-SHA256 hash from DialogPay redirect."""
    payload = f"{merchant_id}|{database_name}|{order_id}"
    expected = hmac.new(
        settings.DIALOGPAY_PRIVATE_KEY.encode(),
        payload.encode(),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(expected, received_hash)


async def create_checkout_session(
    order_id: str,
    amount_pkr: float,
    description: str,
    customer_name: str,
    customer_email: str,
    customer_phone: str = "",
) -> dict:
    """
    Create a DialogPay hosted checkout session.
    Returns { success, checkout_url, error }
    """
    frontend_url = getattr(settings, 'FRONTEND_URL', 'http://localhost:5173')
    base_url = get_base_url()

    request_body = {
        "merchant_id": settings.DIALOGPAY_MERCHANT_ID,
        "database_name": settings.DIALOGPAY_DATABASE_NAME,
        "payment_service_id": settings.DIALOGPAY_PAYMENT_SERVICE_ID,
        "amount": round(amount_pkr, 2),
        "currency": "PKR",
        "order_id": order_id,
        "notification_url": f"{frontend_url.replace('5173', '8000').replace('localhost', '127.0.0.1')}/payments/webhook/dialogpay",
        "success_url": f"{frontend_url}/payment/success?order_id={order_id}",
        "error_url": f"{frontend_url}/payment/failed?order_id={order_id}",
        "products": [
            {
                "name": description,
                "quantity": 1,
                "price": round(amount_pkr, 2),
                "image": "https://www.dialogpay.net/static/images/avatar/1.jpg",
            }
        ],
    }

    # Generate x-signature-256
    # Format: public_key:hmac_sha256_hex_hash
    # dataToSign = database_name|merchant_id|payment_service_id|password
    import json as _json
    data_to_sign = (
        f"{settings.DIALOGPAY_DATABASE_NAME}"
        f"|{settings.DIALOGPAY_MERCHANT_ID}"
        f"|{settings.DIALOGPAY_PAYMENT_SERVICE_ID}"
        f"|{settings.DIALOGPAY_PASSWORD}"
    )
    hex_hash = hmac.new(
        settings.DIALOGPAY_PRIVATE_KEY.encode(),
        data_to_sign.encode(),
        hashlib.sha256,
    ).hexdigest()
    signature = f"{settings.DIALOGPAY_PUBLIC_KEY}:{hex_hash}"
    body_str = _json.dumps(request_body, separators=(',', ':'))

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{base_url}/api/v1/checkout/session",
                content=body_str,
                auth=(settings.DIALOGPAY_USERNAME, settings.DIALOGPAY_PASSWORD),
                headers={
                    "Content-Type": "application/json",
                    "x-signature-256": signature,
                },
            )
            data = response.json()

            if response.status_code in (200, 201) and data.get("is_success"):
                # DialogPay returns URLs inside data object
                payload = data.get("data") or {}
                checkout_url = (
                    payload.get("checkout_url")
                    or payload.get("checkout_card_url")
                    or data.get("checkout_url")
                    or data.get("url")
                )
                if checkout_url:
                    return {
                        "success": True,
                        "checkout_url": checkout_url,
                        "session_id": payload.get("checkout_session", order_id),
                    }
                else:
                    return {
                        "success": False,
                        "error": f"No checkout URL in response: {data}",
                    }
            else:
                error_msg = (
                    data.get("message")
                    or data.get("error")
                    or data.get("detail")
                    or str(data)
                )
                return {
                    "success": False,
                    "error": f"DialogPay error ({response.status_code}): {error_msg}",
                }

    except Exception as e:
        return {
            "success": False,
            "error": str(e),
        }
