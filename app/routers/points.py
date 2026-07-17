from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.points import (
    PointsBalanceResponse,
    LedgerHistoryResponse,
    GrantPointsResponse,
)
from app.services.points import balance as balance_svc
from app.services.points import grant as grant_svc
from app.repositories.subscriptions import SubscriptionRepository

router = APIRouter(prefix="/points", tags=["Points"])


@router.get("/balance", response_model=PointsBalanceResponse,
            summary="Get current points balance and active blocks")
async def get_balance(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await balance_svc.get_balance(db, current_user.id)
    return PointsBalanceResponse(**result)


@router.get("/ledger", response_model=LedgerHistoryResponse,
            summary="Get points transaction history")
async def get_ledger(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await balance_svc.get_ledger_history(
        db, current_user.id, limit=limit, offset=offset
    )
    return LedgerHistoryResponse(**result)


@router.post("/grant-daily", response_model=GrantPointsResponse,
             summary="Grant daily points — for testing only")
async def grant_daily(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Manually trigger daily points grant for current user.
    In production this is called by the cron job at midnight.
    Exposed here for testing Phase 3.
    """
    sub_repo = SubscriptionRepository(db)
    subscription = await sub_repo.get_active(current_user.id)

    if not subscription:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="No active subscription found. Subscribe first."
        )

    result = await grant_svc.grant_daily_points(
        db=db,
        user_id=current_user.id,
        subscription_id=subscription.id,
    )
    return GrantPointsResponse(**result)