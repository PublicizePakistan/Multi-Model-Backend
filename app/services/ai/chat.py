# PLACE THIS FILE AT:
# D:\MultiModel\Platform\app\services\ai\chat.py
# (REPLACE the existing file completely)

"""
app/services/ai/chat.py
Core chat service — handles message sending, file context injection, model selection.
"""
from typing import Optional
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.conversations import Conversation, Message
from app.models.ai_models import AiModel, FeatureCost
from app.repositories.conversations import ConversationRepository, MessageRepository
from app.repositories.points import PointsRepository
from app.services.points.deduct import deduct_points, check_balance
from app.providers.ai_gateway.openrouter import call_openrouter
from app.providers.search.tavily import search_web, format_search_results_for_ai
from app.schemas.conversations import ConversationCreate, MessageCreate
from app.exceptions.http import InsufficientPointsError
from fastapi import HTTPException, status


async def create_conversation(
    db: AsyncSession,
    user_id: uuid.UUID,
    data: ConversationCreate,
) -> Conversation:
    model_id = None
    if data.model_slug:
        result = await db.execute(
            select(AiModel).where(
                AiModel.slug == data.model_slug,
                AiModel.is_active == True,
            )
        )
        model = result.scalar_one_or_none()
        if model:
            model_id = model.id

    now = datetime.now(timezone.utc)
    conversation = Conversation(
        user_id=user_id,
        title=data.title,
        model_id=model_id,
        is_pinned=False,
        is_archived=False,
        message_count=0,
        total_pts_used=0,
        created_at=now,
        updated_at=now,
    )
    db.add(conversation)
    await db.flush()
    await db.refresh(conversation)
    return conversation


async def send_message(
    db: AsyncSession,
    user_id: uuid.UUID,
    conversation_id: uuid.UUID,
    data: MessageCreate,
) -> dict:
    conv_repo = ConversationRepository(db)
    msg_repo = MessageRepository(db)
    points_repo = PointsRepository(db)
    now = datetime.now(timezone.utc)

    # 1. Verify conversation
    conversation = await conv_repo.get_by_id_and_user(conversation_id, user_id)
    if not conversation:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Conversation not found"
        )

    # 2. Get AI model — use model_slug from request, fall back to default
    model_slug = data.model_slug or "openai/gpt-4o-mini"

    # For models not in our DB, we still allow them via OpenRouter
    # by using the slug directly — no DB lookup required
    result = await db.execute(
        select(AiModel).where(
            AiModel.slug == model_slug,
            AiModel.is_active == True,
        )
    )
    ai_model = result.scalar_one_or_none()

    # If model not in our DB, use default points cost and pass slug directly
    points_per_message = ai_model.points_per_message if ai_model else 8
    provider_model_id = ai_model.provider_model_id if ai_model else model_slug
    ai_model_id = ai_model.id if ai_model else None

    # 3. Calculate total points
    points_required = points_per_message
    search_points = 0
    search_results = None
    search_queries = []

    if data.web_search:
        search_cost = await db.execute(
            select(FeatureCost).where(FeatureCost.slug == 'web_search')
        )
        search_feature = search_cost.scalar_one_or_none()
        if search_feature:
            search_points = search_feature.points_per_use

    total_points = points_required + search_points

    # 4. Check balance
    has_enough = await check_balance(db, user_id, total_points)
    if not has_enough:
        balance = await points_repo.get_balance(user_id)
        raise InsufficientPointsError(balance=balance, required=total_points)

    # 4b. Load file content if attached
    file_context = ""
    file_image_url = None
    if data.file_id:
        try:
            from app.models.conversations import FileAttachment
            file_result = await db.execute(
                select(FileAttachment).where(
                    FileAttachment.id == data.file_id,
                )
            )
            file_obj = file_result.scalar_one_or_none()
            if file_obj:
                mime = (file_obj.mime_type or "").lower()
                if "pdf" in mime and file_obj.extracted_text:
                    # PDF — inject extracted text into system prompt
                    file_context = (
                        f"The user has attached a PDF file named '{file_obj.original_filename}'.\n"
                        f"Here is the full extracted text from the PDF:\n\n"
                        f"{file_obj.extracted_text[:12000]}\n\n"
                        f"Answer the user's question based on this document."
                    )
                elif "image" in mime:
                    # Image — pass URL directly for vision models
                    file_image_url = file_obj.file_path or file_obj.storage_url
        except Exception:
            pass  # Non-fatal — continue without file context

    # 5. Run web search if enabled
    search_context = ""
    if data.web_search:
        search_data = await search_web(query=data.content)
        search_results = search_data
        search_queries = [data.content]
        search_context = format_search_results_for_ai(search_data)

    # 6. Save user message
    user_message = Message(
        conversation_id=conversation_id,
        user_id=user_id,
        model_id=ai_model_id,
        role='user',
        content_text=data.content,
        points_used=0,
        web_search_used=data.web_search,
        search_queries=search_queries if search_queries else None,
        search_results=search_results,
        is_edited=False,
        is_deleted=False,
        status='complete',
        created_at=now,
    )
    db.add(user_message)
    await db.flush()

    # 7. Build context for AI
    history = await msg_repo.get_recent_for_context(conversation_id, limit=10)
    messages_for_api = []

    # System message: search context
    if search_context:
        messages_for_api.append({"role": "system", "content": search_context})

    # System message: PDF file context
    if file_context:
        messages_for_api.append({"role": "system", "content": file_context})

    # Conversation history
    for msg in history:
        if msg.id != user_message.id:
            messages_for_api.append({
                "role": msg.role,
                "content": msg.content_text or "",
            })

    # Current user message — with image if attached
    if file_image_url:
        # Vision message format for GPT-4o and other vision models
        messages_for_api.append({
            "role": "user",
            "content": [
                {"type": "text", "text": data.content or "What does this image contain?"},
                {"type": "image_url", "image_url": {"url": file_image_url}},
            ]
        })
    else:
        messages_for_api.append({"role": "user", "content": data.content})

    # 8. Call OpenRouter with the selected model
    try:
        ai_response = await call_openrouter(
            model_id=provider_model_id,
            messages=messages_for_api,
        )
    except Exception as e:
        await db.delete(user_message)
        await db.flush()
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI service error: {str(e)}"
        )

    # 9. Deduct points
    deduct_result = await deduct_points(
        db=db,
        user_id=user_id,
        points=total_points,
        entry_type='ai_usage',
        note=f"Model: {model_slug} — {total_points} pts",
    )

    # 10. Save AI response
    ai_message = Message(
        conversation_id=conversation_id,
        user_id=user_id,
        model_id=ai_model_id,
        role='assistant',
        content_text=ai_response["content"],
        points_used=total_points,
        input_tokens=ai_response.get("input_tokens"),
        output_tokens=ai_response.get("output_tokens"),
        is_edited=False,
        is_deleted=False,
        status='complete',
        latency_ms=ai_response.get("latency_ms"),
        created_at=datetime.now(timezone.utc),
    )
    db.add(ai_message)
    await db.flush()

    # 11. Update conversation stats
    await conv_repo.update_after_message(
        conversation_id=conversation_id,
        points_used=total_points,
        model_id=ai_model_id,
    )

    return {
        "user_message": user_message,
        "ai_message": ai_message,
        "points_deducted": total_points,
        "new_balance": deduct_result["new_balance"],
    }


async def get_conversations(
    db: AsyncSession,
    user_id: uuid.UUID,
    limit: int = 20,
    offset: int = 0,
):
    conv_repo = ConversationRepository(db)
    return await conv_repo.get_by_user(user_id, limit=limit, offset=offset)


async def get_messages(
    db: AsyncSession,
    user_id: uuid.UUID,
    conversation_id: uuid.UUID,
    limit: int = 50,
    offset: int = 0,
):
    conv_repo = ConversationRepository(db)
    msg_repo = MessageRepository(db)
    conversation = await conv_repo.get_by_id_and_user(conversation_id, user_id)
    if not conversation:
        raise HTTPException(status_code=404, detail="Conversation not found")
    messages = await msg_repo.get_by_conversation(conversation_id, limit=limit, offset=offset)
    return conversation, messages
