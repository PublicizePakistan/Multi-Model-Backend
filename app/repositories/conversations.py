from typing import Optional, List
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from app.models.conversations import Conversation, Message
from app.repositories.base import BaseRepository


class ConversationRepository(BaseRepository):
    def __init__(self, db: AsyncSession):
        super().__init__(Conversation, db)

    async def get_by_user(
        self,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ) -> List[Conversation]:
        result = await self.db.execute(
            select(Conversation)
            .where(
                Conversation.user_id == user_id,
                Conversation.deleted_at.is_(None),
                Conversation.is_archived == False,
            )
            .order_by(Conversation.last_message_at.desc().nullslast())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()

    async def get_by_id_and_user(
        self,
        conversation_id: uuid.UUID,
        user_id: uuid.UUID,
    ) -> Optional[Conversation]:
        result = await self.db.execute(
            select(Conversation).where(
                Conversation.id == conversation_id,
                Conversation.user_id == user_id,
                Conversation.deleted_at.is_(None),
            )
        )
        return result.scalar_one_or_none()

    async def update_after_message(
        self,
        conversation_id: uuid.UUID,
        points_used: int,
        model_id: uuid.UUID,
    ) -> None:
        now = datetime.now(timezone.utc)
        await self.db.execute(
            update(Conversation)
            .where(Conversation.id == conversation_id)
            .values(
                last_message_at=now,
                message_count=Conversation.message_count + 2,
                total_pts_used=Conversation.total_pts_used + points_used,
                model_id=model_id,
                updated_at=now,
            )
        )


class MessageRepository(BaseRepository):
    def __init__(self, db: AsyncSession):
        super().__init__(Message, db)

    async def get_by_conversation(
        self,
        conversation_id: uuid.UUID,
        limit: int = 50,
        offset: int = 0,
    ) -> List[Message]:
        result = await self.db.execute(
            select(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.is_deleted == False,
            )
            .order_by(Message.created_at.asc())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()

    async def get_recent_for_context(
        self,
        conversation_id: uuid.UUID,
        limit: int = 10,
    ) -> List[Message]:
        """Get last N messages to send as context to AI."""
        result = await self.db.execute(
            select(Message)
            .where(
                Message.conversation_id == conversation_id,
                Message.is_deleted == False,
                Message.role.in_(['user', 'assistant']),
            )
            .order_by(Message.created_at.desc())
            .limit(limit)
        )
        messages = result.scalars().all()
        return list(reversed(messages))