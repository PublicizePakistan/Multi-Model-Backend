from typing import Optional, List
from datetime import datetime
from decimal import Decimal
import uuid
from pydantic import BaseModel, EmailStr


class PromoCodeResponse(BaseModel):
    id: uuid.UUID
    code: str
    discount_type: str
    discount_value: Decimal
    max_uses: Optional[int]
    used_count: int
    valid_from: datetime
    valid_until: Optional[datetime]
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class PromoCodeCreate(BaseModel):
    code: str
    discount_type: str = "percent"
    discount_value: Decimal
    max_uses: Optional[int] = None
    valid_until: Optional[datetime] = None


class RedeemPromoRequest(BaseModel):
    code: str


class RedeemPromoResponse(BaseModel):
    code: str
    discount_type: str
    discount_value: Decimal
    message: str


class ReferralStatsResponse(BaseModel):
    referral_code: str
    total_referrals: int
    converted_referrals: int
    points_earned: int


class WaitlistRequest(BaseModel):
    email: EmailStr
    full_name: Optional[str] = None
    referral_source: Optional[str] = None


class WaitlistResponse(BaseModel):
    message: str
    position: int