# PLACE THIS FILE AT:
# D:\MultiModel\Platform\app\routers\chat.py
# (REPLACE the existing file completely)

from typing import List, Optional
import uuid
import httpx
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.conversations import (
    ConversationCreate, ConversationResponse,
    MessageCreate, SendMessageResponse,
    ConversationWithMessagesResponse,
)
from app.schemas.common import MessageResponse
from app.services.ai import chat as chat_svc
from app.config import settings

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.get("/models", summary="List available AI models from OpenRouter")
async def list_available_models():
    """Fetch live model list directly from OpenRouter."""
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(
                "https://openrouter.ai/api/v1/models",
                headers={"Authorization": f"Bearer {settings.OPENROUTER_API_KEY}"},
                timeout=15.0,
            )
            data = response.json()

        models = []
        for m in data.get("data", []):
            output_mods = m.get("architecture", {}).get("output_modalities", ["text"])
            if "text" not in output_mods:
                continue
            pricing = m.get("pricing", {})
            prompt_price = pricing.get("prompt", "0")
            is_free = str(prompt_price) == "0"
            models.append({
                "id": m["id"],
                "name": m.get("name", m["id"]),
                "context_length": m.get("context_length", 0),
                "is_free": is_free,
                "prompt_price": prompt_price,
                "description": (m.get("description") or "")[:120],
                "supports_vision": "image" in m.get("architecture", {}).get("input_modalities", []),
            })

        models.sort(key=lambda x: (not x["is_free"], x["name"].lower()))
        return {"models": models, "total": len(models)}

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Could not fetch models: {str(e)}"
        )


@router.post("/conversations", response_model=ConversationResponse,
             status_code=201, summary="Create a new conversation")
async def create_conversation(
    data: ConversationCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv = await chat_svc.create_conversation(db, current_user.id, data)
    return ConversationResponse.model_validate(conv)


@router.get("/conversations", response_model=List[ConversationResponse],
            summary="List all conversations")
async def list_conversations(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    convs = await chat_svc.get_conversations(db, current_user.id, limit, offset)
    return [ConversationResponse.model_validate(c) for c in convs]


@router.get("/conversations/{conversation_id}",
            response_model=ConversationWithMessagesResponse,
            summary="Get conversation with all messages")
async def get_conversation(
    conversation_id: str,
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    conv, messages = await chat_svc.get_messages(
        db, current_user.id, uuid.UUID(conversation_id), limit, offset
    )
    from app.schemas.conversations import ConversationWithMessagesResponse, MessageResponse
    return ConversationWithMessagesResponse(
        conversation=ConversationResponse.model_validate(conv),
        messages=[MessageResponse.model_validate(m) for m in messages],
    )


@router.delete("/conversations/{conversation_id}",
               summary="Delete a conversation")
async def delete_conversation(
    conversation_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    from app.repositories.conversations import ConversationRepository
    repo = ConversationRepository(db)
    conv = await repo.get_by_id_and_user(uuid.UUID(conversation_id), current_user.id)
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")
    conv.deleted_at = __import__('datetime').datetime.now(__import__('datetime').timezone.utc)
    await db.flush()
    return "deleted"


@router.post("/conversations/{conversation_id}/messages",
             response_model=SendMessageResponse,
             summary="Send a message and get AI response")
async def send_message(
    conversation_id: str,
    data: MessageCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await chat_svc.send_message(
        db, current_user.id, uuid.UUID(conversation_id), data
    )
    return SendMessageResponse(
        user_message=result["user_message"],
        ai_message=result["ai_message"],
        points_deducted=result["points_deducted"],
        new_balance=result["new_balance"],
    )
