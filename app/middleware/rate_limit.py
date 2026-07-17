"""
app/middleware/rate_limit.py
Simple in-memory rate limiter for production hardening.
For multi-server deployments, swap this for Redis-backed limiting.
"""
import time
from collections import defaultdict
from fastapi import Request, HTTPException, status
from starlette.middleware.base import BaseHTTPMiddleware

# IP -> list of request timestamps
_request_log: dict = defaultdict(list)

WINDOW_SECONDS = 60
MAX_REQUESTS_PER_WINDOW = 120  # per IP per minute


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        # Skip rate limiting for health checks
        if request.url.path == "/health":
            return await call_next(request)

        client_ip = request.client.host if request.client else "unknown"
        now = time.time()

        # Clean old entries
        _request_log[client_ip] = [
            t for t in _request_log[client_ip]
            if now - t < WINDOW_SECONDS
        ]

        if len(_request_log[client_ip]) >= MAX_REQUESTS_PER_WINDOW:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please slow down."
            )

        _request_log[client_ip].append(now)
        return await call_next(request)