from __future__ import annotations
from typing import Optional, Dict, List, Any
"""app/utils/audit.py — shortcut to write to audit_log"""
import uuid
from datetime import datetime, timezone
from sqlalchemy.ext.asyncio import AsyncSession

async def write_audit(
    db: AsyncSession,
    actor_id: Optional[uuid.UUID],
    actor_type: str,
    action: str,
    entity_type: Optional[str] = None,
    entity_id: Optional[uuid.UUID] = None,
    before_val: Optional[dict] = None,
    after_val: Optional[dict] = None,
    ip_address: Optional[str] = None,
) -> None:
    from app.models.admin import AuditLog  # lazy import avoids circular
    entry = AuditLog(
        actor_id=actor_id,
        actor_type=actor_type,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        before_val=before_val,
        after_val=after_val,
        ip_address=ip_address,
        created_at=datetime.now(timezone.utc),
    )
    db.add(entry)
    # caller must commit
