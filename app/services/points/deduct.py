from typing import Optional
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.points import PointsRepository
from app.exceptions.http import InsufficientPointsError


async def deduct_points(
    db: AsyncSession,
    user_id: uuid.UUID,
    points: int,
    entry_type: str,
    subscription_id: Optional[uuid.UUID] = None,
    note: Optional[str] = None,
) -> dict:
    repo = PointsRepository(db)

    # 1. Check balance
    current_balance = await repo.get_balance(user_id)
    if current_balance < points:
        raise InsufficientPointsError(
            balance=current_balance,
            required=points,
        )

    # 2. Get active blocks oldest first
    blocks = await repo.get_active_blocks(user_id)

    # 3. Deduct FIFO
    remaining = points
    used_block_id = None

    for block in blocks:
        if remaining <= 0:
            break
        available = block.pts_granted - block.pts_used
        if available <= 0:
            continue
        deduct_from_block = min(remaining, available)
        block.pts_used += deduct_from_block
        remaining -= deduct_from_block
        used_block_id = block.id
        await db.flush()

    # 4. New balance
    new_balance = current_balance - points

    # 5. Write ledger
    await repo.write_ledger(
        user_id=user_id,
        delta=-points,
        entry_type=entry_type,
        balance_after=new_balance,
        block_id=used_block_id,
        subscription_id=subscription_id,
        note=note,
    )

    return {
        "points_deducted": points,
        "new_balance": new_balance,
    }


async def check_balance(
    db: AsyncSession,
    user_id: uuid.UUID,
    required_points: int,
) -> bool:
    repo = PointsRepository(db)
    balance = await repo.get_balance(user_id)
    return balance >= required_points