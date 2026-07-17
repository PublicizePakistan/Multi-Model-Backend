"""app/schemas/analytics.py"""
from typing import Optional, List
from datetime import datetime, date
from decimal import Decimal
import uuid
from pydantic import BaseModel


class DailyMetricResponse(BaseModel):
    metric_date: date
    dau: int
    new_signups: int
    new_subscribers: int
    churned: int
    total_messages: int
    total_pts_used: int
    api_cost_pkr: Decimal
    revenue_pkr: Decimal
    gross_margin_pkr: Decimal
    active_subs: int
    mrr_pkr: Decimal

    model_config = {"from_attributes": True}


class ABTestCreate(BaseModel):
    name: str
    hypothesis: Optional[str] = None
    variants: list
    target_metric: str = "conversion_rate"


class ABTestResponse(BaseModel):
    id: uuid.UUID
    name: str
    hypothesis: Optional[str]
    variants: list
    target_metric: str
    status: str
    started_at: Optional[datetime]
    ended_at: Optional[datetime]
    winner_variant: Optional[str]
    created_at: datetime

    model_config = {"from_attributes": True}


class ABTestAssignResponse(BaseModel):
    test_id: uuid.UUID
    user_id: uuid.UUID
    variant: str
    assigned_at: datetime

    model_config = {"from_attributes": True}


class PlatformStatsResponse(BaseModel):
    today_dau: int
    today_revenue_pkr: Decimal
    today_messages: int
    today_new_users: int
    total_users: int
    total_revenue_pkr: Decimal
    mrr_pkr: Decimal
