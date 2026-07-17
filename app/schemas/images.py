# PLACE THIS FILE AT:
# D:\MultiModel\Platform\app\schemas\images.py
# (REPLACE the existing file completely)

from typing import Optional
from pydantic import BaseModel


class ImageGenerateRequest(BaseModel):
    prompt: str
    quality: str = "standard"
    size: str = "1024x1024"
    model_slug: Optional[str] = None  # if None, service picks default


class ImageGenerateResponse(BaseModel):
    image_url: Optional[str]
    prompt: str
    quality: str
    size: str
    model: Optional[str] = None
    points_deducted: int
    new_balance: int
    latency_ms: Optional[int]
