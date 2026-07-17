# PLACE THIS FILE AT:
# D:\MultiModel\Platform\app\routers\images.py
# (REPLACE the existing file completely)

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.images import ImageGenerateRequest, ImageGenerateResponse
from app.services.ai import images as image_svc

router = APIRouter(prefix="/images", tags=["Image Generation"])


@router.post("/generate", response_model=ImageGenerateResponse,
             summary="Generate an image from a text prompt")
async def generate_image(
    data: ImageGenerateRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await image_svc.create_image(
        db=db,
        user_id=current_user.id,
        prompt=data.prompt,
        size=data.size,
        quality=data.quality,
        model_slug=data.model_slug,
    )
    return ImageGenerateResponse(**result)
