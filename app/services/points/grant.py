from datetime import datetime, timezone, timedelta, date
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.subscriptions import Subscription, SubscriptionPlan
from app.models.points import PointsBlock
from app.repositories.points import PointsRepository


async def grant_daily_points(
    db: AsyncSession,
    user_id: uuid.UUID,
    subscription_id: uuid.UUID,
) -> dict:
    repo = PointsRepository(db)
    today = date.today()

    # 1. Idempotency check
    already_done = await repo.already_granted_today(user_id, today)
    if already_done:
        return {
            "status": "skipped",
            "reason": "already_granted_today",
            "points": 0,
        }

    # 2. Load subscription
    result = await db.execute(
        select(Subscription).where(Subscription.id == subscription_id)
    )
    subscription = result.scalar_one_or_none()
    if not subscription or subscription.status != 'active':
        return {
            "status": "skipped",
            "reason": "subscription_not_active",
            "points": 0,
        }

    if subscription.points_frozen:
        return {
            "status": "skipped",
            "reason": "points_frozen",
            "points": 0,
        }

    # 3. Load plan
    plan_result = await db.execute(
        select(SubscriptionPlan).where(
            SubscriptionPlan.id == subscription.plan_id
        )
    )
    plan = plan_result.scalar_one_or_none()
    if not plan:
        return {
            "status": "skipped",
            "reason": "plan_not_found",
            "points": 0,
        }

    # 4. Get or create active block
    now = datetime.now(timezone.utc)
    active_block = await repo.get_active_block(user_id)

    if not active_block:
        block_result = await db.execute(
            select(PointsBlock).where(
                PointsBlock.subscription_id == subscription_id
            )
        )
        existing_blocks = block_result.scalars().all()
        block_number = len(existing_blocks) + 1

        active_block = PointsBlock(
            user_id=user_id,
            subscription_id=subscription_id,
            block_number=block_number,
            starts_at=now,
            expires_at=now + timedelta(days=plan.block_days),
            status='active',
            pts_granted=0,
            pts_used=0,
            pts_expired=0,
        )
        db.add(active_block)
        await db.flush()

    # 5. Check block capacity
    points_to_grant = plan.daily_points
    remaining_capacity = plan.max_block_points - active_block.pts_granted
    if remaining_capacity <= 0:
        return {
            "status": "skipped",
            "reason": "block_capacity_full",
            "points": 0,
        }

    points_to_grant = min(points_to_grant, remaining_capacity)

    # 6. Get current balance
    current_balance = await repo.get_balance(user_id)
    new_balance = current_balance + points_to_grant

    # 7. Update block
    active_block.pts_granted += points_to_grant
    await db.flush()

    # 8. Write to ledger
    await repo.write_ledger(
        user_id=user_id,
        delta=points_to_grant,
        entry_type='subscription_daily',
        balance_after=new_balance,
        block_id=active_block.id,
        subscription_id=subscription_id,
        note=f"Daily grant — {plan.display_name} plan — {today}",
    )

    # 9. Write grant log
    await repo.create_grant_log(
        user_id=user_id,
        subscription_id=subscription_id,
        block_id=active_block.id,
        grant_date=today,
        points_granted=points_to_grant,
    )

    return {
        "status": "granted",
        "points": points_to_grant,
        "new_balance": new_balance,
        "block_id": str(active_block.id),
    }