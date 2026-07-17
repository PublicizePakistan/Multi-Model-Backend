"""
app/services/notifications/notify.py
Notification service — create, send, and manage notifications.
"""
from typing import Optional
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update, func
from app.models.notifications import Notification


async def create_notification(
    db: AsyncSession,
    user_id: uuid.UUID,
    body: str,
    channel: str = "in_app",
    subject: Optional[str] = None,
    template_id: Optional[uuid.UUID] = None,
) -> Notification:
    now = datetime.now(timezone.utc)
    notification = Notification(
        user_id=user_id,
        template_id=template_id,
        channel=channel,
        subject=subject,
        body=body,
        is_read=False,
        status="sent",
        sent_at=now,
        created_at=now,
        updated_at=now,
    )
    db.add(notification)
    await db.flush()
    await db.refresh(notification)
    return notification


async def get_notifications(
    db: AsyncSession,
    user_id: uuid.UUID,
    limit: int = 20,
    offset: int = 0,
    unread_only: bool = False,
):
    query = select(Notification).where(
        Notification.user_id == user_id
    )
    if unread_only:
        query = query.where(Notification.is_read == False)

    query = query.order_by(
        Notification.created_at.desc()
    ).limit(limit).offset(offset)

    result = await db.execute(query)
    return result.scalars().all()


async def mark_as_read(
    db: AsyncSession,
    user_id: uuid.UUID,
    notification_id: uuid.UUID,
) -> bool:
    now = datetime.now(timezone.utc)
    result = await db.execute(
        select(Notification).where(
            Notification.id == notification_id,
            Notification.user_id == user_id,
        )
    )
    notification = result.scalar_one_or_none()
    if not notification:
        return False
    notification.is_read = True
    notification.read_at = now
    notification.updated_at = now
    await db.flush()
    return True


async def mark_all_as_read(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> int:
    now = datetime.now(timezone.utc)
    await db.execute(
        update(Notification)
        .where(
            Notification.user_id == user_id,
            Notification.is_read == False,
        )
        .values(is_read=True, read_at=now, updated_at=now)
    )
    await db.flush()
    return 1


async def get_unread_count(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> int:
    result = await db.execute(
        select(func.count(Notification.id)).where(
            Notification.user_id == user_id,
            Notification.is_read == False,
        )
    )
    return result.scalar() or 0