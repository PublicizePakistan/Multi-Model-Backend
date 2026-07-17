"""
app/services/admin/users.py
Admin user management service.
"""
from typing import Optional
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from app.models.users import User
from app.models.subscriptions import Subscription
from fastapi import HTTPException, status


async def get_all_users(
    db: AsyncSession,
    limit: int = 50,
    offset: int = 0,
    search: Optional[str] = None,
    status_filter: Optional[str] = None,
) -> dict:
    query = select(User)

    if search:
        query = query.where(
            User.email.ilike(f"%{search}%")
        )

    if status_filter:
        query = query.where(User.status == status_filter)

    query = query.order_by(User.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    users = result.scalars().all()

    count_result = await db.execute(select(func.count(User.id)))
    total = count_result.scalar()

    return {"users": users, "total": total}


async def get_user_detail(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> User:
    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    return user


async def update_user_status(
    db: AsyncSession,
    user_id: uuid.UUID,
    new_status: str,
    admin_id: uuid.UUID,
) -> User:
    allowed = ['active', 'suspended', 'deleted']
    if new_status not in allowed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Status must be one of: {allowed}"
        )

    result = await db.execute(
        select(User).where(User.id == user_id)
    )
    user = result.scalar_one_or_none()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    old_status = user.status
    user.status = new_status
    user.updated_at = datetime.now(timezone.utc)
    await db.flush()

    # Write audit log
    from app.utils.audit import write_audit
    await write_audit(
        db=db,
        actor_id=admin_id,
        actor_type="admin",
        action="user.status_change",
        entity_type="users",
        entity_id=user_id,
        before_val={"status": old_status},
        after_val={"status": new_status},
    )

    return user


async def get_platform_metrics(db: AsyncSession) -> dict:
    """Get platform-wide statistics."""

    total_users = await db.execute(
        select(func.count(User.id))
    )

    active_subs = await db.execute(
        select(func.count(Subscription.id))
        .where(Subscription.status == 'active')
    )

    total_conversations = await db.execute(
        text("SELECT COUNT(*) FROM conversations WHERE deleted_at IS NULL")
    )

    total_messages = await db.execute(
        text("SELECT COUNT(*) FROM messages WHERE is_deleted = false")
    )

    total_revenue = await db.execute(
        text("""
            SELECT COALESCE(SUM(amount_pkr), 0)
            FROM payment_transactions
            WHERE status = 'completed'
        """)
    )

    total_pts_granted = await db.execute(
        text("""
            SELECT COALESCE(SUM(delta), 0)
            FROM points_ledger
            WHERE delta > 0
        """)
    )

    total_pts_used = await db.execute(
        text("""
            SELECT COALESCE(SUM(ABS(delta)), 0)
            FROM points_ledger
            WHERE delta < 0
        """)
    )

    return {
        "total_users": total_users.scalar() or 0,
        "active_subscribers": active_subs.scalar() or 0,
        "total_conversations": total_conversations.scalar() or 0,
        "total_messages": total_messages.scalar() or 0,
        "total_revenue_pkr": total_revenue.scalar() or 0,
        "total_points_granted": total_pts_granted.scalar() or 0,
        "total_points_used": total_pts_used.scalar() or 0,
    }