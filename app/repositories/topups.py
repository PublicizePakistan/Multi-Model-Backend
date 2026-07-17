from typing import Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.payments import TopupPackage, Topup
from app.repositories.base import BaseRepository


class TopupPackageRepository(BaseRepository):
    def __init__(self, db: AsyncSession):
        super().__init__(TopupPackage, db)

    async def get_all_active(self):
        result = await self.db.execute(
            select(TopupPackage)
            .where(TopupPackage.is_active == True)
            .order_by(TopupPackage.sort_order)
        )
        return result.scalars().all()

    async def get_by_slug(self, slug: str) -> Optional[TopupPackage]:
        result = await self.db.execute(
            select(TopupPackage).where(TopupPackage.slug == slug)
        )
        return result.scalar_one_or_none()


class TopupRepository(BaseRepository):
    def __init__(self, db: AsyncSession):
        super().__init__(Topup, db)

    async def get_by_user(self, user_id: uuid.UUID):
        result = await self.db.execute(
            select(Topup)
            .where(Topup.user_id == user_id)
            .order_by(Topup.created_at.desc())
        )
        return result.scalars().all()

    async def get_by_id(self, topup_id: uuid.UUID) -> Optional[Topup]:
        result = await self.db.execute(
            select(Topup).where(Topup.id == topup_id)
        )
        return result.scalar_one_or_none()