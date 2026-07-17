from typing import Optional
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.payments import Topup
from app.models.providers import Provider
from app.repositories.topups import TopupPackageRepository, TopupRepository
from app.repositories.points import PointsRepository
from app.schemas.topups import PurchaseTopupRequest
from fastapi import HTTPException, status


async def get_all_packages(db: AsyncSession):
    repo = TopupPackageRepository(db)
    return await repo.get_all_active()


async def purchase_topup(
    db: AsyncSession,
    user_id: uuid.UUID,
    data: PurchaseTopupRequest,
) -> dict:
    package_repo = TopupPackageRepository(db)
    topup_repo = TopupRepository(db)
    points_repo = PointsRepository(db)

    # 1. Get package
    package = await package_repo.get_by_slug(data.package_slug)
    if not package:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Package '{data.package_slug}' not found"
        )

    # 2. Get default payment provider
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

    # 3. Calculate total points
    total_points = package.base_points + package.bonus_points

    # 4. Create topup record
    now = datetime.now(timezone.utc)
    topup = Topup(
        user_id=user_id,
        package_id=package.id,
        payment_provider_id=provider.id,
        price_pkr_paid=package.price_pkr,
        points_credited=total_points,
        status='paid',
        paid_at=now,
    )
    db.add(topup)
    await db.flush()
    await db.refresh(topup)

    # 5. Get current balance
    current_balance = await points_repo.get_balance(user_id)
    new_balance = current_balance + total_points

    # 6. Write to points ledger
    await points_repo.write_ledger(
        user_id=user_id,
        delta=total_points,
        entry_type='topup_purchase',
        balance_after=new_balance,
        note=f"Top-up: {package.display_name} — Rs {package.price_pkr}",
    )

    return {
        "topup": topup,
        "points_credited": total_points,
        "new_balance": new_balance,
    }


async def get_topup_history(
    db: AsyncSession,
    user_id: uuid.UUID,
):
    repo = TopupRepository(db)
    return await repo.get_by_user(user_id)