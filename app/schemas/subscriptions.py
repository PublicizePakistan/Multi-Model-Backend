from typing import Optional, List
from decimal import Decimal
from datetime import datetime
import uuid
from pydantic import BaseModel


class PlanFeaturesResponse(BaseModel):
    image_gen: bool = False
    web_search: bool = False
    pdf_upload: bool = False
    max_file_mb: int = 10
    api_access: bool = False
    priority_support: bool = False


class PlanResponse(BaseModel):
    id: uuid.UUID
    slug: str
    display_name: str
    description: Optional[str]
    price_pkr: Decimal
    billing_cycle: str
    daily_points: int
    max_block_points: int
    block_days: int
    features: dict
    free_fast_msg_limit: int
    sort_order: int
    is_active: bool

    model_config = {"from_attributes": True}


class SubscriptionResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    plan_id: uuid.UUID
    status: str
    billing_cycle: str
    current_period_start: datetime
    current_period_end: datetime
    trial_end_at: Optional[datetime]
    paused_at: Optional[datetime]
    pause_until: Optional[datetime]
    cancel_at_period_end: bool
    points_frozen: bool
    discount_code: Optional[str]
    discount_pct: Decimal
    created_at: datetime

    model_config = {"from_attributes": True}


class SubscribeRequest(BaseModel):
    plan_slug: str
    billing_cycle: str = "monthly"
    promo_code: Optional[str] = None


class UpgradeRequest(BaseModel):
    new_plan_slug: str


class SubscriptionWithPlanResponse(BaseModel):
    subscription: SubscriptionResponse
    plan: PlanResponse