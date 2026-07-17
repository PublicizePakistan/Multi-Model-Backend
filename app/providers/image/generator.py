"""
app/providers/image/generator.py
Image generation via OpenRouter API.
Supports standard (50pts) and HD (100pts) quality.
"""
import httpx
import time
from app.config import settings


async def generate_image(
    prompt: str,
    quality: str = "standard",
) -> dict:
    """
    Generate an image using OpenRouter.
    quality: standard = 50pts, hd = 100pts
    Returns image URL.
    """
    if not settings.OPENROUTER_API_KEY:
        return {
            "success": False,
            "error": "Image generation not configured",
            "image_url": None,
        }

    model = "openai/dall-e-3" if quality == "hd" else "openai/dall-e-3"
    size = "1024x1024" if quality == "standard" else "1792x1024"

    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://yourdomain.com",
        "X-Title": "Multi Model Chatbot",
    }

    payload = {
        "model": model,
        "prompt": prompt,
        "n": 1,
        "size": size,
    }

    start_time = time.time()

    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(
                "https://openrouter.ai/api/v1/images/generations",
                json=payload,
                headers=headers,
            )
            response.raise_for_status()
            data = response.json()

        latency_ms = int((time.time() - start_time) * 1000)

        image_url = None
        if data.get("data") and len(data["data"]) > 0:
            image_url = data["data"][0].get("url")

        return {
            "success": True,
            "image_url": image_url,
            "latency_ms": latency_ms,
            "error": None,
        }

    except Exception as e:
        return {
            "success": False,
            "image_url": None,
            "error": str(e),
            "latency_ms": 0,
        }