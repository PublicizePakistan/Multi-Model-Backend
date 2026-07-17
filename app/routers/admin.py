from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.dependencies import get_db, get_admin
from app.schemas.admin import (
    AdminUserResponse,
    UpdateUserStatusRequest,
    AuditLogResponse,
    PlatformMetricsResponse,
    PlatformSettingResponse,
    UpdateSettingRequest,
)
from app.services.admin import users as admin_user_svc
from app.services.admin import settings as settings_svc
from app.models.admin import AuditLog

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.get("/users", summary="List all users")
async def get_users(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    search: Optional[str] = Query(default=None),
    status: Optional[str] = Query(default=None),
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await admin_user_svc.get_all_users(
        db, limit=limit, offset=offset,
        search=search, status_filter=status
    )
    return {
        "users": [AdminUserResponse.model_validate(u)
                  for u in result["users"]],
        "total": result["total"],
        "limit": limit,
        "offset": offset,
    }


@router.get("/users/{user_id}",
            response_model=AdminUserResponse,
            summary="Get user details")
async def get_user(
    user_id: str,
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    user = await admin_user_svc.get_user_detail(
        db, uuid.UUID(user_id)
    )
    return AdminUserResponse.model_validate(user)


@router.patch("/users/{user_id}/status",
              response_model=AdminUserResponse,
              summary="Update user status")
async def update_user_status(
    user_id: str,
    data: UpdateUserStatusRequest,
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    user = await admin_user_svc.update_user_status(
        db=db,
        user_id=uuid.UUID(user_id),
        new_status=data.status,
        admin_id=current_admin.id,
    )
    return AdminUserResponse.model_validate(user)


@router.get("/metrics",
            response_model=PlatformMetricsResponse,
            summary="Get platform metrics")
async def get_metrics(
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    metrics = await admin_user_svc.get_platform_metrics(db)
    return PlatformMetricsResponse(**metrics)


@router.get("/audit-log",
            response_model=List[AuditLogResponse],
            summary="Get audit log")
async def get_audit_log(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(AuditLog)
        .order_by(AuditLog.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    logs = result.scalars().all()
    return [AuditLogResponse.model_validate(log) for log in logs]


@router.get("/settings",
            response_model=List[PlatformSettingResponse],
            summary="Get all platform settings")
async def get_settings(
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    settings_list = await settings_svc.get_all_settings(db)
    return [PlatformSettingResponse.model_validate(s)
            for s in settings_list]


@router.patch("/settings/{key}",
              response_model=PlatformSettingResponse,
              summary="Update a platform setting")
async def update_setting(
    key: str,
    data: UpdateSettingRequest,
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    setting = await settings_svc.update_setting(
        db=db,
        key=key,
        value=data.value,
        admin_id=current_admin.id,
    )
    return PlatformSettingResponse.model_validate(setting)