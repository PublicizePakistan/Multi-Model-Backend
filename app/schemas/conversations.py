# PLACE THIS FILE AT:
# D:\MultiModel\Platform\app\schemas\conversations.py
# (REPLACE the existing file completely)

from typing import Optional, List
from datetime import datetime
import uuid
from pydantic import BaseModel, ConfigDict


class ConversationCreate(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    title: Optional[str] = None
    model_slug: Optional[str] = "openai/gpt-4o-mini"


class ConversationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    id: uuid.UUID
    user_id: uuid.UUID
    title: Optional[str]
    model_id: Optional[uuid.UUID]
    is_pinned: bool
    is_archived: bool
    message_count: int
    total_pts_used: int
    last_message_at: Optional[datetime]
    created_at: datetime


class MessageCreate(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    content: str
    model_slug: Optional[str] = None
    web_search: bool = False
    file_id: Optional[uuid.UUID] = None   # ← new: attached file


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True, protected_namespaces=())
    id: uuid.UUID
    conversation_id: uuid.UUID
    role: str
    content_text: Optional[str]
    points_used: int
    model_id: Optional[uuid.UUID]
    status: str
    latency_ms: Optional[int]
    created_at: datetime


class SendMessageResponse(BaseModel):
    model_config = ConfigDict(protected_namespaces=())
    user_message: MessageResponse
    ai_message: MessageResponse
    points_deducted: int
    new_balance: int


class ConversationWithMessagesResponse(BaseModel):
    conversation: ConversationResponse
    messages: List[MessageResponse]
