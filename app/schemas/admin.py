from typing import Optional, List, Any
from datetime import datetime
from decimal import Decimal
import uuid
from pydantic import BaseModel


class AdminUserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: Optional[str]
    phone: Optional[str]
    role: str
    status: str
    is_email_verified: bool
    referral_code: Optional[str]
    created_at: datetime
    last_login_at: Optional[datetime]

    model_config = {"from_attributes": True}


class UpdateUserStatusRequest(BaseModel):
    status: str  # active | suspended | deleted


class AuditLogResponse(BaseModel):
    id: uuid.UUID
    actor_id: Optional[uuid.UUID]
    actor_type: str
    action: str
    entity_type: Optional[str]
    entity_id: Optional[uuid.UUID]
    ip_address: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class PlatformMetricsResponse(BaseModel):
    total_users: int
    active_subscribers: int
    total_conversations: int
    total_messages: int
    total_revenue_pkr: Decimal
    total_points_granted: int
    total_points_used: int


class PlatformSettingResponse(BaseModel):
    key: str
    value: Any
    is_secret: bool
    updated_at: datetime

    model_config = {"from_attributes": True}


class UpdateSettingRequest(BaseModel):
    value: Any