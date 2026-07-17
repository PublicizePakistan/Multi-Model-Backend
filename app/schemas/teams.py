from typing import Optional, List
from datetime import datetime
import uuid
from pydantic import BaseModel, EmailStr


class TeamCreate(BaseModel):
    name: str
    max_members: int = 10


class TeamResponse(BaseModel):
    id: uuid.UUID
    name: str
    slug: str
    owner_id: uuid.UUID
    shared_pts_pool: int
    max_members: int
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TeamMemberResponse(BaseModel):
    id: uuid.UUID
    team_id: uuid.UUID
    user_id: uuid.UUID
    role: str
    daily_pts_limit: Optional[int]
    joined_at: datetime

    model_config = {"from_attributes": True}


class InviteMemberRequest(BaseModel):
    email: EmailStr
    role: str = "member"


class ApiKeyCreate(BaseModel):
    name: str
    scopes: List[str] = ["chat"]
    rate_limit_rpm: int = 60
    monthly_pts_limit: Optional[int] = None


class ApiKeyResponse(BaseModel):
    id: uuid.UUID
    name: str
    key_prefix: str
    scopes: List[str]
    rate_limit_rpm: int
    monthly_pts_limit: Optional[int]
    is_active: bool
    last_used_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class ApiKeyCreatedResponse(BaseModel):
    api_key: ApiKeyResponse
    raw_key: str
    message: str