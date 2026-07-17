"""
app/main.py
FastAPI application entry point.
"""
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.middleware.rate_limit import RateLimitMiddleware
from app.middleware.logging import LoggingMiddleware
from app.routers import (
    auth, users, health, subscriptions,
    points, topups, chat, images, files,
    payments, admin, teams, notifications,
    growth, support, analytics
)

app = FastAPI(
    title="Multi Model Chatbot API",
    description="Pakistan's All-in-One AI Subscription Platform — Mind Changer (Pvt) Ltd",
    version="1.0.0",
    docs_url="/docs" if settings.APP_ENV != "production" else None,
    redoc_url="/redoc" if settings.APP_ENV != "production" else None,
)

# ── Middleware ────────────────────────────────────────────────
app.add_middleware(LoggingMiddleware)
app.add_middleware(RateLimitMiddleware)

# ── CORS ──────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────
app.include_router(health.router)
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(subscriptions.router)
app.include_router(points.router)
app.include_router(topups.router)
app.include_router(chat.router)
app.include_router(images.router)
app.include_router(files.router)
app.include_router(payments.router)
app.include_router(admin.router)
app.include_router(teams.router)
app.include_router(notifications.router)
app.include_router(growth.router)
app.include_router(support.router)
app.include_router(analytics.router)

# ── Startup ───────────────────────────────────────────────────
@app.on_event("startup")
async def startup():
    print(f"🚀 Multi Model Chatbot API started | env={settings.APP_ENV}")