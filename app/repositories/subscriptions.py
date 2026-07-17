from typing import Optional
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.subscriptions import Subscription, SubscriptionPlan, SubscriptionChange
from app.repositories.base import BaseRepository


class SubscriptionPlanRepository(BaseRepository):
    def __init__(self, db: AsyncSession):
        super().__init__(SubscriptionPlan, db)

    async def get_all_active(self):
        result = await self.db.execute(
            select(SubscriptionPlan)
            .where(SubscriptionPlan.is_active == True,
                   SubscriptionPlan.is_public == True)
            .order_by(SubscriptionPlan.sort_order)
        )
        return result.scalars().all()

    async def get_by_slug(self, slug: str) -> Optional[SubscriptionPlan]:
        result = await self.db.execute(
            select(SubscriptionPlan).where(SubscriptionPlan.slug == slug)
        )
        return result.scalar_one_or_none()


class SubscriptionRepository(BaseRepository):
    def __init__(self, db: AsyncSession):
        super().__init__(Subscription, db)

    async def get_active(self, user_id: uuid.UUID) -> Optional[Subscription]:
        result = await self.db.execute(
            select(Subscription).where(
                Subscription.user_id == user_id,
                Subscription.status.in_(
                    ['active', 'trialing', 'past_due', 'paused']
                )
            )
        )
        return result.scalar_one_or_none()

    async def get_by_user(self, user_id: uuid.UUID):
        result = await self.db.execute(
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .order_by(Subscription.created_at.desc())
        )
        return result.scalars().all()

    async def log_change(
        self, db: AsyncSession,
        subscription_id: uuid.UUID,
        user_id: uuid.UUID,
        change_type: str,
        from_status: Optional[str] = None,
        to_status: Optional[str] = None,
        from_plan_id: Optional[uuid.UUID] = None,
        to_plan_id: Optional[uuid.UUID] = None,
        changed_by: str = "user",
        reason: Optional[str] = None,
    ) -> SubscriptionChange:
        change = SubscriptionChange(
            subscription_id=subscription_id,
            user_id=user_id,
            change_type=change_type,
            from_status=from_status,
            to_status=to_status,
            from_plan_id=from_plan_id,
            to_plan_id=to_plan_id,
            changed_by=changed_by,
            reason=reason,
            effective_at=datetime.now(timezone.utc),
            created_at=datetime.now(timezone.utc),
        )
        db.add(change)
        await db.flush()
        return change