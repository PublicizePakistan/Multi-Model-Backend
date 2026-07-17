from typing import List
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.subscriptions import (
    PlanResponse,
    SubscriptionResponse,
    SubscribeRequest,
    UpgradeRequest,
)
from app.schemas.common import MessageResponse
from app.services.billing import subscriptions as sub_svc
from app.repositories.subscriptions import SubscriptionRepository

router = APIRouter(prefix="/subscriptions", tags=["Subscriptions"])


@router.get("/plans", response_model=List[PlanResponse],
            summary="List all available subscription plans")
async def get_plans(db: AsyncSession = Depends(get_db)):
    plans = await sub_svc.get_all_plans(db)
    return [PlanResponse.model_validate(p) for p in plans]


@router.get("/me", response_model=SubscriptionResponse,
            summary="Get current active subscription")
async def get_my_subscription(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sub = await sub_svc.get_active_subscription(db, current_user.id)
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found"
        )
    return SubscriptionResponse.model_validate(sub)


@router.post("/subscribe", response_model=SubscriptionResponse,
             status_code=201,
             summary="Subscribe to a plan")
async def subscribe(
    data: SubscribeRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sub = await sub_svc.subscribe(db, current_user.id, data)
    return SubscriptionResponse.model_validate(sub)


@router.post("/upgrade", response_model=SubscriptionResponse,
             summary="Upgrade or downgrade current plan")
async def upgrade(
    data: UpgradeRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sub = await sub_svc.upgrade_subscription(db, current_user.id, data)
    return SubscriptionResponse.model_validate(sub)


@router.post("/pause", response_model=SubscriptionResponse,
             summary="Pause current subscription for 30 days")
async def pause(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sub = await sub_svc.pause_subscription(db, current_user.id)
    return SubscriptionResponse.model_validate(sub)


@router.post("/resume", response_model=SubscriptionResponse,
             summary="Resume a paused subscription")
async def resume(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sub = await sub_svc.resume_subscription(db, current_user.id)
    return SubscriptionResponse.model_validate(sub)


@router.post("/cancel", response_model=MessageResponse,
             summary="Cancel subscription at end of billing period")
async def cancel(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await sub_svc.cancel_subscription(db, current_user.id, at_period_end=True)
    return MessageResponse(
        message="Subscription will be cancelled at end of billing period"
    )


@router.get("/history", response_model=List[SubscriptionResponse],
            summary="Get all subscriptions history")
async def get_history(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    sub_repo = SubscriptionRepository(db)
    subs = await sub_repo.get_by_user(current_user.id)
    return [SubscriptionResponse.model_validate(s) for s in subs]