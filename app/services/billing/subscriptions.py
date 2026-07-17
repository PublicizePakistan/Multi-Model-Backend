from typing import Optional
from datetime import datetime, timezone, timedelta
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.subscriptions import Subscription
from app.models.providers import Provider
from app.repositories.subscriptions import (
    SubscriptionRepository,
    SubscriptionPlanRepository,
)
from app.schemas.subscriptions import SubscribeRequest, UpgradeRequest
from fastapi import HTTPException, status


async def get_all_plans(db: AsyncSession):
    repo = SubscriptionPlanRepository(db)
    return await repo.get_all_active()


async def get_active_subscription(db: AsyncSession, user_id: uuid.UUID):
    repo = SubscriptionRepository(db)
    return await repo.get_active(user_id)


async def subscribe(
    db: AsyncSession,
    user_id: uuid.UUID,
    data: SubscribeRequest,
) -> Subscription:
    plan_repo = SubscriptionPlanRepository(db)
    sub_repo = SubscriptionRepository(db)

    # 1. Check no existing active subscription
    existing = await sub_repo.get_active(user_id)
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have an active subscription"
        )

    # 2. Get plan
    plan = await plan_repo.get_by_slug(data.plan_slug)
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Plan '{data.plan_slug}' not found"
        )

    # 3. Get default payment provider
    result = await db.execute(
        select(Provider).where(
            Provider.provider_type == 'payment',
            Provider.is_default == True,
            Provider.is_active == True,
        )
    )
    provider = result.scalar_one_or_none()
    if not provider:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Payment provider not configured"
        )

    # 4. Calculate period dates
    now = datetime.now(timezone.utc)
    if data.billing_cycle == 'annual':
        period_end = now + timedelta(days=365)
    else:
        period_end = now + timedelta(days=30)

    # 5. Create subscription
    subscription = Subscription(
        user_id=user_id,
        plan_id=plan.id,
        payment_provider_id=provider.id,
        status='active',
        billing_cycle=data.billing_cycle,
        current_period_start=now,
        current_period_end=period_end,
        discount_code=data.promo_code,
        discount_pct=0,
    )
    db.add(subscription)
    await db.flush()
    await db.refresh(subscription)

    # 6. Log the change
    await sub_repo.log_change(
        db=db,
        subscription_id=subscription.id,
        user_id=user_id,
        change_type='created',
        to_status='active',
        to_plan_id=plan.id,
        changed_by='user',
    )

    return subscription


async def cancel_subscription(
    db: AsyncSession,
    user_id: uuid.UUID,
    at_period_end: bool = True,
) -> Subscription:
    sub_repo = SubscriptionRepository(db)

    sub = await sub_repo.get_active(user_id)
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found"
        )

    old_status = sub.status

    if at_period_end:
        sub.cancel_at_period_end = True
    else:
        sub.status = 'cancelled'
        sub.cancelled_at = datetime.now(timezone.utc)

    await db.flush()

    await sub_repo.log_change(
        db=db,
        subscription_id=sub.id,
        user_id=user_id,
        change_type='cancelled',
        from_status=old_status,
        to_status=sub.status,
        changed_by='user',
    )

    return sub


async def pause_subscription(
    db: AsyncSession,
    user_id: uuid.UUID,
    pause_days: int = 30,
) -> Subscription:
    sub_repo = SubscriptionRepository(db)

    sub = await sub_repo.get_active(user_id)
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found"
        )
    if sub.status != 'active':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Cannot pause a subscription with status '{sub.status}'"
        )

    now = datetime.now(timezone.utc)
    old_status = sub.status
    sub.status = 'paused'
    sub.paused_at = now
    sub.pause_until = now + timedelta(days=pause_days)
    await db.flush()

    await sub_repo.log_change(
        db=db,
        subscription_id=sub.id,
        user_id=user_id,
        change_type='paused',
        from_status=old_status,
        to_status='paused',
        changed_by='user',
    )

    return sub


async def resume_subscription(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> Subscription:
    sub_repo = SubscriptionRepository(db)

    sub = await sub_repo.get_active(user_id)
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found"
        )
    if sub.status != 'paused':
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Subscription is not paused"
        )

    old_status = sub.status
    sub.status = 'active'
    sub.paused_at = None
    sub.pause_until = None
    await db.flush()

    await sub_repo.log_change(
        db=db,
        subscription_id=sub.id,
        user_id=user_id,
        change_type='resumed',
        from_status=old_status,
        to_status='active',
        changed_by='user',
    )

    return sub


async def upgrade_subscription(
    db: AsyncSession,
    user_id: uuid.UUID,
    data: UpgradeRequest,
) -> Subscription:
    plan_repo = SubscriptionPlanRepository(db)
    sub_repo = SubscriptionRepository(db)

    sub = await sub_repo.get_active(user_id)
    if not sub:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found"
        )

    new_plan = await plan_repo.get_by_slug(data.new_plan_slug)
    if not new_plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Plan '{data.new_plan_slug}' not found"
        )

    if sub.plan_id == new_plan.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You are already on this plan"
        )

    old_plan_id = sub.plan_id
    sub.plan_id = new_plan.id
    await db.flush()

    await sub_repo.log_change(
        db=db,
        subscription_id=sub.id,
        user_id=user_id,
        change_type='upgraded',
        from_plan_id=old_plan_id,
        to_plan_id=new_plan.id,
        changed_by='user',
    )

    return sub