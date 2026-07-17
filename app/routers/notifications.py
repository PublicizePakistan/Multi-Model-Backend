from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.notifications import (
    NotificationResponse,
    UnreadCountResponse,
    SendNotificationRequest,
)
from app.schemas.common import MessageResponse
from app.services.notifications import notify as notify_svc

router = APIRouter(prefix="/notifications", tags=["Notifications"])


@router.get("/", response_model=List[NotificationResponse],
            summary="Get my notifications")
async def get_notifications(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    unread_only: bool = Query(default=False),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    notifications = await notify_svc.get_notifications(
        db=db,
        user_id=current_user.id,
        limit=limit,
        offset=offset,
        unread_only=unread_only,
    )
    return [NotificationResponse.model_validate(n)
            for n in notifications]


@router.get("/unread-count", response_model=UnreadCountResponse,
            summary="Get unread notification count")
async def get_unread_count(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    count = await notify_svc.get_unread_count(db, current_user.id)
    return UnreadCountResponse(unread_count=count)


@router.post("/send", response_model=NotificationResponse,
             status_code=201,
             summary="Send a notification to a user")
async def send_notification(
    data: SendNotificationRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    notification = await notify_svc.create_notification(
        db=db,
        user_id=data.user_id,
        body=data.body,
        channel=data.channel,
        subject=data.subject,
    )
    return NotificationResponse.model_validate(notification)


@router.patch("/{notification_id}/read",
              response_model=MessageResponse,
              summary="Mark notification as read")
async def mark_as_read(
    notification_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    success = await notify_svc.mark_as_read(
        db=db,
        user_id=current_user.id,
        notification_id=uuid.UUID(notification_id),
    )
    if not success:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Notification not found"
        )
    return MessageResponse(message="Notification marked as read")


@router.patch("/read-all",
              response_model=MessageResponse,
              summary="Mark all notifications as read")
async def mark_all_as_read(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await notify_svc.mark_all_as_read(db, current_user.id)
    return MessageResponse(message="All notifications marked as read")