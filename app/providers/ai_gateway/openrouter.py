"""
app/providers/ai_gateway/openrouter.py
Handles all communication with OpenRouter API.
OpenRouter gives access to GPT-4o, Claude, Gemini all through one API.
"""
from typing import List, Optional
import httpx
import time
from app.config import settings


OPENROUTER_URL = "https://openrouter.ai/api/v1/chat/completions"


async def call_openrouter(
    model_id: str,
    messages: List[dict],
    max_tokens: int = 2000,
    temperature: float = 0.7,
) -> dict:
    """
    Call OpenRouter API and return response.
    messages format: [{"role": "user", "content": "..."}]
    """
    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
        "Content-Type": "application/json",
        "HTTP-Referer": "https://yourdomain.com",
        "X-Title": "Multi Model Chatbot",
    }

    payload = {
        "model": model_id,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
    }

    start_time = time.time()

    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.post(
            OPENROUTER_URL,
            json=payload,
            headers=headers,
        )
        response.raise_for_status()
        data = response.json()

    latency_ms = int((time.time() - start_time) * 1000)

    # Extract response text
    content = ""
    if data.get("choices") and len(data["choices"]) > 0:
        content = data["choices"][0]["message"]["content"] or ""

    # Extract token usage
    usage = data.get("usage", {})
    input_tokens = usage.get("prompt_tokens", 0)
    output_tokens = usage.get("completion_tokens", 0)

    return {
        "content": content,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "latency_ms": latency_ms,
        "model_used": data.get("model", model_id),
        "raw_response": data,
    }


async def get_available_models() -> List[dict]:
    """Fetch list of available models from OpenRouter."""
    headers = {
        "Authorization": f"Bearer {settings.OPENROUTER_API_KEY}",
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        response = await client.get(
            "https://openrouter.ai/api/v1/models",
            headers=headers,
        )
        response.raise_for_status()
        return response.json().get("data", [])