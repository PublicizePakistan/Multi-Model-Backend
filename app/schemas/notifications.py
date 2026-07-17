from typing import Optional, List
from datetime import datetime
import uuid
from pydantic import BaseModel


class NotificationResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    channel: str
    subject: Optional[str]
    body: str
    is_read: bool
    read_at: Optional[datetime]
    status: str
    sent_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class UnreadCountResponse(BaseModel):
    unread_count: int


class SendNotificationRequest(BaseModel):
    user_id: uuid.UUID
    channel: str = "in_app"
    subject: Optional[str] = None
    body: str