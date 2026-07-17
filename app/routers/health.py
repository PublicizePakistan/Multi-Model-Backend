"""app/routers/health.py"""
from fastapi import APIRouter
from app.config import settings

router = APIRouter(tags=["System"])

@router.get("/health")
async def health():
    return {"status": "ok", "env": settings.APP_ENV, "version": "1.0.0"}
