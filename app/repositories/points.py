from typing import Optional
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, and_
from app.models.points import PointsBlock, PointsLedger, PointsGrantLog
from app.models.subscriptions import Subscription


class PointsRepository:
    def __init__(self, db: AsyncSession):
        self.db = db

    # ── Balance ───────────────────────────────────────────────
    async def get_balance(self, user_id: uuid.UUID) -> int:
        """Sum all ledger entries for this user."""
        result = await self.db.execute(
            select(func.coalesce(func.sum(PointsLedger.delta), 0))
            .where(PointsLedger.user_id == user_id)
        )
        return int(result.scalar())

    # ── Active block ──────────────────────────────────────────
    async def get_active_block(
        self, user_id: uuid.UUID
    ) -> Optional[PointsBlock]:
        now = datetime.now(timezone.utc)
        result = await self.db.execute(
            select(PointsBlock).where(
                and_(
                    PointsBlock.user_id == user_id,
                    PointsBlock.status == 'active',
                    PointsBlock.expires_at > now,
                )
            ).order_by(PointsBlock.expires_at.asc())
        )
        return result.scalars().first()

    async def get_active_blocks(
        self, user_id: uuid.UUID
    ):
        """Get all active blocks ordered by expiry — oldest first."""
        now = datetime.now(timezone.utc)
        result = await self.db.execute(
            select(PointsBlock).where(
                and_(
                    PointsBlock.user_id == user_id,
                    PointsBlock.status == 'active',
                    PointsBlock.expires_at > now,
                )
            ).order_by(PointsBlock.expires_at.asc())
        )
        return result.scalars().all()

    # ── Ledger ────────────────────────────────────────────────
    async def write_ledger(
        self,
        user_id: uuid.UUID,
        delta: int,
        entry_type: str,
        balance_after: int,
        block_id: Optional[uuid.UUID] = None,
        subscription_id: Optional[uuid.UUID] = None,
        note: Optional[str] = None,
    ) -> PointsLedger:
        entry = PointsLedger(
            user_id=user_id,
            delta=delta,
            balance_after=balance_after,
            entry_type=entry_type,
            block_id=block_id,
            subscription_id=subscription_id,
            note=note,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(entry)
        await self.db.flush()
        return entry

    # ── Grant log ─────────────────────────────────────────────
    async def already_granted_today(
        self,
        user_id: uuid.UUID,
        grant_date,
    ) -> bool:
        from datetime import date
        result = await self.db.execute(
            select(PointsGrantLog).where(
                and_(
                    PointsGrantLog.user_id == user_id,
                    PointsGrantLog.grant_date == grant_date,
                )
            )
        )
        return result.scalar_one_or_none() is not None

    async def create_grant_log(
        self,
        user_id: uuid.UUID,
        subscription_id: uuid.UUID,
        block_id: uuid.UUID,
        grant_date,
        points_granted: int,
    ) -> PointsGrantLog:
        log = PointsGrantLog(
            user_id=user_id,
            subscription_id=subscription_id,
            block_id=block_id,
            grant_date=grant_date,
            points_granted=points_granted,
            created_at=datetime.now(timezone.utc),
        )
        self.db.add(log)
        await self.db.flush()
        return log

    # ── Ledger history ────────────────────────────────────────
    async def get_ledger(
        self,
        user_id: uuid.UUID,
        limit: int = 20,
        offset: int = 0,
    ):
        result = await self.db.execute(
            select(PointsLedger)
            .where(PointsLedger.user_id == user_id)
            .order_by(PointsLedger.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        return result.scalars().all()