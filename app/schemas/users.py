from typing import Optional, Dict, List, Any
"""app/schemas/users.py"""
import uuid
from datetime import datetime
from pydantic import BaseModel, EmailStr

class UserResponse(BaseModel):
    id: uuid.UUID
    email: str
    full_name: Optional[str]
    phone: Optional[str]
    preferred_lang: str
    avatar_url: Optional[str]
    is_email_verified: bool
    is_phone_verified: bool
    referral_code: Optional[str]
    role: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}

class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    phone: Optional[str] = None
    preferred_lang: Optional[str] = None
    avatar_url: Optional[str] = None
