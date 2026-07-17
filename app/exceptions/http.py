"""app/exceptions/http.py — all custom HTTP exceptions"""
from fastapi import HTTPException, status

class InsufficientPointsError(HTTPException):
    def __init__(self, balance: int, required: int):
        super().__init__(status_code=status.HTTP_402_PAYMENT_REQUIRED,
            detail={"message": "Insufficient points", "balance": balance, "required": required})

class AccountLockedError(HTTPException):
    def __init__(self):
        super().__init__(status_code=423, detail="Account is locked due to too many failed attempts")

class SubscriptionRequiredError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_402_PAYMENT_REQUIRED, detail="Active subscription required")

class InvalidTokenError(HTTPException):
    def __init__(self, msg: str = "Token invalid or expired"):
        super().__init__(status_code=status.HTTP_401_UNAUTHORIZED, detail=msg)

class FileTooLargeError(HTTPException):
    def __init__(self, limit_mb: int):
        super().__init__(status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds plan limit of {limit_mb} MB")

class ContentPolicyError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Message violates content policy")

class ProviderUnavailableError(HTTPException):
    def __init__(self, provider: str):
        super().__init__(status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Service temporarily unavailable: {provider}")

class QuotaExceededError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Monthly model quota for your plan has been reached")

class SpendingLimitError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Daily spending limit reached")

class WebhookSignatureError(HTTPException):
    def __init__(self):
        super().__init__(status_code=status.HTTP_400_BAD_REQUEST,
            detail="Webhook signature verification failed")
