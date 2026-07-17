from typing import List
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user, get_admin
from app.schemas.growth import (
    PromoCodeResponse, PromoCodeCreate,
    RedeemPromoRequest, RedeemPromoResponse,
    ReferralStatsResponse,
    WaitlistRequest, WaitlistResponse,
)
from app.services.growth import promo as promo_svc

router = APIRouter(prefix="/growth", tags=["Growth"])


@router.post("/promo-codes",
             response_model=PromoCodeResponse,
             status_code=201,
             summary="Create a promo code — admin only")
async def create_promo_code(
    data: PromoCodeCreate,
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    promo = await promo_svc.create_promo_code(
        db=db,
        code=data.code,
        discount_type=data.discount_type,
        discount_value=data.discount_value,
        max_uses=data.max_uses,
        valid_until=data.valid_until,
    )
    return PromoCodeResponse.model_validate(promo)


@router.get("/promo-codes",
            response_model=List[PromoCodeResponse],
            summary="List all promo codes — admin only")
async def get_promo_codes(
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    codes = await promo_svc.get_all_promo_codes(db)
    return [PromoCodeResponse.model_validate(c) for c in codes]


@router.post("/promo-codes/redeem",
             response_model=RedeemPromoResponse,
             summary="Redeem a promo code")
async def redeem_promo_code(
    data: RedeemPromoRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await promo_svc.redeem_promo_code(
        db=db,
        user_id=current_user.id,
        code=data.code,
    )
    return RedeemPromoResponse(**result)


@router.get("/referrals",
            response_model=ReferralStatsResponse,
            summary="Get my referral stats")
async def get_referral_stats(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    stats = await promo_svc.get_referral_stats(db, current_user.id)
    return ReferralStatsResponse(**stats)


@router.post("/waitlist",
             response_model=WaitlistResponse,
             status_code=201,
             summary="Join the waitlist")
async def join_waitlist(
    data: WaitlistRequest,
    db: AsyncSession = Depends(get_db),
):
    result = await promo_svc.join_waitlist(
        db=db,
        email=data.email,
        full_name=data.full_name,
        referral_source=data.referral_source,
    )
    return WaitlistResponse(**result)