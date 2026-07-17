"""
app/services/admin/settings.py
Platform settings management.
"""
from typing import Any
from datetime import datetime, timezone
import uuid
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.config import PlatformSetting
from fastapi import HTTPException, status


async def get_all_settings(db: AsyncSession):
    """Get all platform settings. Masks secret values."""
    result = await db.execute(
        select(PlatformSetting).order_by(PlatformSetting.key)
    )
    settings = result.scalars().all()
    return settings


async def get_setting(db: AsyncSession, key: str) -> PlatformSetting:
    result = await db.execute(
        select(PlatformSetting).where(PlatformSetting.key == key)
    )
    setting = result.scalar_one_or_none()
    if not setting:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Setting '{key}' not found"
        )
    return setting


async def update_setting(
    db: AsyncSession,
    key: str,
    value: Any,
    admin_id: uuid.UUID,
) -> PlatformSetting:
    result = await db.execute(
        select(PlatformSetting).where(PlatformSetting.key == key)
    )
    setting = result.scalar_one_or_none()

    now = datetime.now(timezone.utc)

    if not setting:
        # Create new setting
        setting = PlatformSetting(
            key=key,
            value=value,
            is_secret=False,
            updated_by=admin_id,
            created_at=now,
            updated_at=now,
        )
        db.add(setting)
    else:
        old_value = setting.value
        setting.value = value
        setting.updated_by = admin_id
        setting.updated_at = now

        # Write audit log
        from app.utils.audit import write_audit
        await write_audit(
            db=db,
            actor_id=admin_id,
            actor_type="admin",
            action="setting.updated",
            entity_type="platform_settings",
            before_val={"value": old_value},
            after_val={"value": value},
        )

    await db.flush()
    return setting