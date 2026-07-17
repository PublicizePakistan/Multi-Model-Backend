from typing import Optional, List
from decimal import Decimal
from datetime import datetime
import uuid
from pydantic import BaseModel, computed_field


class TopupPackageResponse(BaseModel):
    id: uuid.UUID
    slug: str
    display_name: str
    price_pkr: Decimal
    base_points: int
    bonus_points: int
    is_active: bool
    sort_order: int

    model_config = {"from_attributes": True}

    @computed_field
    @property
    def total_points(self) -> int:
        return self.base_points + self.bonus_points


class TopupResponse(BaseModel):
    id: uuid.UUID
    user_id: uuid.UUID
    package_id: uuid.UUID
    price_pkr_paid: Decimal
    points_credited: int
    status: str
    paid_at: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class PurchaseTopupRequest(BaseModel):
    package_slug: str


class TopupWithBalanceResponse(BaseModel):
    topup: TopupResponse
    points_credited: int
    new_balance: int