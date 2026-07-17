"""
app/services/growth/promo.py
Promo codes, referrals and waitlist service.
"""
from typing import Optional
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.growth import PromoCode, PromoRedemption, ReferralReward, Waitlist
from app.models.users import User
from fastapi import HTTPException, status


async def create_promo_code(
    db: AsyncSession,
    code: str,
    discount_type: str,
    discount_value,
    max_uses: Optional[int] = None,
    valid_until: Optional[datetime] = None,
) -> PromoCode:
    # Check code not already taken
    existing = await db.execute(
        select(PromoCode).where(PromoCode.code == code.upper())
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Promo code '{code}' already exists"
        )

    now = datetime.now(timezone.utc)
    promo = PromoCode(
        code=code.upper(),
        discount_type=discount_type,
        discount_value=discount_value,
        max_uses=max_uses,
        used_count=0,
        valid_from=now,
        valid_until=valid_until,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    db.add(promo)
    await db.flush()
    await db.refresh(promo)
    return promo


async def redeem_promo_code(
    db: AsyncSession,
    user_id: uuid.UUID,
    code: str,
) -> dict:
    now = datetime.now(timezone.utc)

    # Find code
    result = await db.execute(
        select(PromoCode).where(
            PromoCode.code == code.upper(),
            PromoCode.is_active == True,
        )
    )
    promo = result.scalar_one_or_none()
    if not promo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Promo code not found or inactive"
        )

    # Check expiry
    if promo.valid_until and promo.valid_until < now:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promo code has expired"
        )

    # Check usage limit
    if promo.max_uses and promo.used_count >= promo.max_uses:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promo code has reached its usage limit"
        )

    # Check not already redeemed by this user
    already = await db.execute(
        select(PromoRedemption).where(
            PromoRedemption.promo_id == promo.id,
            PromoRedemption.user_id == user_id,
        )
    )
    if already.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already redeemed this promo code"
        )

    # Record redemption
    redemption = PromoRedemption(
        promo_id=promo.id,
        user_id=user_id,
        redeemed_at=now,
        created_at=now,
    )
    db.add(redemption)

    # Increment usage count
    promo.used_count += 1
    await db.flush()

    return {
        "code": promo.code,
        "discount_type": promo.discount_type,
        "discount_value": promo.discount_value,
        "message": f"Promo code applied — {promo.discount_type} discount of {promo.discount_value}",
    }


async def get_all_promo_codes(db: AsyncSession):
    result = await db.execute(
        select(PromoCode).order_by(PromoCode.created_at.desc())
    )
    return result.scalars().all()


async def get_referral_stats(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> dict:
    # Get user referral code
    user_result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = user_result.scalar_one_or_none()

    # Count referrals
    total_result = await db.execute(
        select(func.count(ReferralReward.id)).where(
            ReferralReward.referrer_id == user_id
        )
    )
    total = total_result.scalar() or 0

    converted_result = await db.execute(
        select(func.count(ReferralReward.id)).where(
            ReferralReward.referrer_id == user_id,
            ReferralReward.status == 'rewarded',
        )
    )
    converted = converted_result.scalar() or 0

    points_result = await db.execute(
        select(func.coalesce(func.sum(ReferralReward.points_rewarded), 0))
        .where(ReferralReward.referrer_id == user_id)
    )
    points = points_result.scalar() or 0

    return {
        "referral_code": user.referral_code or "",
        "total_referrals": total,
        "converted_referrals": converted,
        "points_earned": points,
    }


async def join_waitlist(
    db: AsyncSession,
    email: str,
    full_name: Optional[str] = None,
    referral_source: Optional[str] = None,
) -> dict:
    # Check not already on waitlist
    existing = await db.execute(
        select(Waitlist).where(Waitlist.email == email.lower())
    )
    if existing.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This email is already on the waitlist"
        )

    # Get current count for position
    count_result = await db.execute(select(func.count(Waitlist.id)))
    position = (count_result.scalar() or 0) + 1

    now = datetime.now(timezone.utc)
    entry = Waitlist(
        email=email.lower(),
        full_name=full_name,
        referral_source=referral_source,
        priority_score=0,
        is_invited=False,
        converted=False,
        created_at=now,
    )
    db.add(entry)
    await db.flush()

    return {
        "message": "You have been added to the waitlist",
        "position": position,
    }