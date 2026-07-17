from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.topups import (
    TopupPackageResponse,
    TopupResponse,
    PurchaseTopupRequest,
    TopupWithBalanceResponse,
)
from app.services.billing import topups as topup_svc

router = APIRouter(prefix="/topups", tags=["Top-Ups"])


@router.get("/packages", response_model=List[TopupPackageResponse],
            summary="List all available top-up packages")
async def get_packages(db: AsyncSession = Depends(get_db)):
    packages = await topup_svc.get_all_packages(db)
    return [TopupPackageResponse.model_validate(p) for p in packages]


@router.post("/purchase", response_model=TopupWithBalanceResponse,
             status_code=201,
             summary="Purchase a top-up package")
async def purchase(
    data: PurchaseTopupRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await topup_svc.purchase_topup(db, current_user.id, data)
    return TopupWithBalanceResponse(
        topup=TopupResponse.model_validate(result["topup"]),
        points_credited=result["points_credited"],
        new_balance=result["new_balance"],
    )


@router.get("/history", response_model=List[TopupResponse],
            summary="Get top-up purchase history")
async def get_history(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    topups = await topup_svc.get_topup_history(db, current_user.id)
    return [TopupResponse.model_validate(t) for t in topups]