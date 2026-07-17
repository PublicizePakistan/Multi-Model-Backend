# PLACE THIS FILE AT:
# D:\MultiModel\Platform\app\services\ai\images.py
# (REPLACE the existing file completely)
# Supports model_slug parameter — user can choose which image model to use

"""
app/services/ai/images.py
Image generation via OpenRouter dedicated image API.
Supports 7 paid models selectable by the user.
Standard = 50 points, HD = 100 points.
"""
import httpx
import time
import base64
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.ai_models import FeatureCost
from app.repositories.points import PointsRepository
from app.services.points.deduct import deduct_points, check_balance
from app.exceptions.http import InsufficientPointsError
from app.config import settings
from fastapi import HTTPException, status

# All supported image generation models
IMAGE_MODEL_DEFAULTS = {
    "standard": "black-forest-labs/flux.2-pro",
    "hd":       "black-forest-labs/flux.2-pro",
}

# Valid model IDs that can be passed from frontend
VALID_IMAGE_MODELS = {
    "black-forest-labs/flux.2-pro",
    "black-forest-labs/flux.2-flex",
    "black-forest-labs/flux.2-klein",
    "google/gemini-3.1-flash-image",
    "google/gemini-2.5-flash-image",
    "bytedance-seed/seedream-4.5",
    "openai/gpt-image-1",
}


async def create_image(
    db: AsyncSession,
    user_id: uuid.UUID,
    prompt: str,
    size: str = "1024x1024",
    quality: str = "standard",
    model_slug: str = None,
) -> dict:
    points_repo = PointsRepository(db)

    # 1. Get feature cost
    slug = 'image_hd' if quality == 'hd' else 'image_standard'
    result = await db.execute(
        select(FeatureCost).where(FeatureCost.slug == slug)
    )
    feature = result.scalar_one_or_none()
    if not feature:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Image generation feature cost not configured"
        )
    points_required = feature.points_per_use

    # 2. Check balance
    has_enough = await check_balance(db, user_id, points_required)
    if not has_enough:
        balance = await points_repo.get_balance(user_id)
        raise InsufficientPointsError(balance=balance, required=points_required)

    # 3. Resolve model — use user choice if valid, else default
    if model_slug and model_slug in VALID_IMAGE_MODELS:
        model = model_slug
    else:
        model = IMAGE_MODEL_DEFAULTS.get(quality, IMAGE_MODEL_DEFAULTS["standard"])

    start = time.time()

    try:
        async with httpx.AsyncClient(timeout=120.0) as client:
            response = await client.post(
                "https://openrouter.ai/api/v1/images/generations",
                headers={
                    "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://mindchanger.pk",
                    "X-Title": "Multi Model Chatbot",
                },
                json={
                    "model": model,
                    "prompt": prompt,
                    "n": 1,
                    "size": size,
                },
            )

            latency_ms = int((time.time() - start) * 1000)

            if response.status_code != 200:
                error_body = response.json()
                error_msg = (
                    error_body.get("error", {}).get("message")
                    or str(error_body)
                )
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=f"Image generation failed: {error_msg}"
                )

            data = response.json()

            image_url = None
            items = data.get("data", [])
            if items:
                item = items[0]
                if item.get("url"):
                    image_url = item["url"]
                elif item.get("b64_json"):
                    b64 = item["b64_json"]
                    media_type = item.get("media_type", "image/png")
                    image_url = f"data:{media_type};base64,{b64}"

            if not image_url:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail=(
                        "Image generation did not return an image. "
                        "This model requires OpenRouter credits — "
                        "add credits at openrouter.ai/settings/credits"
                    )
                )

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Image generation error: {str(e)}"
        )

    # 4. Deduct points only on success
    deduct_result = await deduct_points(
        db=db,
        user_id=user_id,
        points=points_required,
        entry_type='feature_usage',
        note=f"Image generation ({quality}) via {model} — {points_required} pts",
    )

    return {
        "image_url": image_url,
        "prompt": prompt,
        "quality": quality,
        "size": size,
        "model": model,
        "points_deducted": points_required,
        "new_balance": deduct_result["new_balance"],
        "latency_ms": latency_ms,
    }
