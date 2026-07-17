"""
app/services/points/balance.py
Points balance and ledger history service.
"""
from typing import Optional
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from app.repositories.points import PointsRepository


async def get_balance(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> dict:
    """Returns current balance with block details."""
    repo = PointsRepository(db)

    # Current balance
    balance = await repo.get_balance(user_id)

    # Active blocks
    blocks = await repo.get_active_blocks(user_id)

    block_details = []
    for block in blocks:
        available = block.pts_granted - block.pts_used
        block_details.append({
            "block_id": str(block.id),
            "available_points": available,
            "expires_at": block.expires_at.isoformat(),
            "status": block.status,
        })

    return {
        "balance": balance,
        "active_blocks": block_details,
        "total_blocks": len(block_details),
    }


async def get_ledger_history(
    db: AsyncSession,
    user_id: uuid.UUID,
    limit: int = 20,
    offset: int = 0,
) -> dict:
    """Returns paginated ledger history."""
    repo = PointsRepository(db)

    entries = await repo.get_ledger(user_id, limit=limit, offset=offset)

    history = []
    for entry in entries:
        history.append({
            "id": str(entry.id),
            "delta": entry.delta,
            "balance_after": entry.balance_after,
            "entry_type": entry.entry_type,
            "note": entry.note,
            "created_at": entry.created_at.isoformat(),
        })

    return {
        "history": history,
        "limit": limit,
        "offset": offset,
    }