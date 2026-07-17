from typing import Optional, List
from datetime import datetime
import uuid
from pydantic import BaseModel


class SupportTicketCreate(BaseModel):
    subject: str
    category: str = "technical"
    body: str


class SupportMessageCreate(BaseModel):
    body: str


class SupportMessageResponse(BaseModel):
    id: uuid.UUID
    ticket_id: uuid.UUID
    sender_id: uuid.UUID
    sender_type: str
    body: str
    is_internal: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class SupportTicketResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    ticket_ref: str
    category: str
    subject: str
    status: str
    priority: str
    assigned_to: Optional[uuid.UUID]
    resolved_at: Optional[datetime]
    satisfaction: Optional[int]
    created_at: datetime

    model_config = {"from_attributes": True}


class SupportTicketWithMessagesResponse(BaseModel):
    ticket: SupportTicketResponse
    messages: List[SupportMessageResponse]


class UpdateTicketStatusRequest(BaseModel):
    status: str
    priority: Optional[str] = None