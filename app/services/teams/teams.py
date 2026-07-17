"""
app/services/teams/teams.py
Team and API key management service.
"""
from typing import Optional, List
from datetime import datetime, timezone, timedelta
import uuid
import secrets
import hashlib
from slugify import slugify
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from app.models.teams import Team, TeamMember, TeamInvitation, ApiKey
from app.utils.hashing import hash_token, generate_token
from fastapi import HTTPException, status


async def create_team(
    db: AsyncSession,
    user_id: uuid.UUID,
    name: str,
    max_members: int = 10,
) -> Team:
    # Check user does not already own a team
    result = await db.execute(
        select(Team).where(
            Team.owner_id == user_id,
            Team.is_active == True,
        )
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You already have an active team"
        )

    now = datetime.now(timezone.utc)
    slug = slugify(name) + "-" + secrets.token_hex(4)

    team = Team(
        name=name,
        slug=slug,
        owner_id=user_id,
        shared_pts_pool=0,
        max_members=max_members,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    db.add(team)
    await db.flush()

    # Add owner as member
    member = TeamMember(
        team_id=team.id,
        user_id=user_id,
        role="owner",
        joined_at=now,
        created_at=now,
    )
    db.add(member)
    await db.flush()
    await db.refresh(team)
    return team


async def get_my_team(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> Optional[Team]:
    result = await db.execute(
        select(Team).where(
            Team.owner_id == user_id,
            Team.is_active == True,
        )
    )
    return result.scalar_one_or_none()


async def get_team_members(
    db: AsyncSession,
    team_id: uuid.UUID,
    user_id: uuid.UUID,
) -> List[TeamMember]:
    # Verify user belongs to team
    member_check = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == user_id,
            TeamMember.removed_at.is_(None),
        )
    )
    if not member_check.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not a member of this team"
        )

    result = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.removed_at.is_(None),
        )
    )
    return result.scalars().all()


async def invite_member(
    db: AsyncSession,
    team_id: uuid.UUID,
    invited_by: uuid.UUID,
    email: str,
    role: str = "member",
) -> TeamInvitation:
    now = datetime.now(timezone.utc)
    raw_token = generate_token()

    invitation = TeamInvitation(
        team_id=team_id,
        invited_by=invited_by,
        email=email,
        role=role,
        token=raw_token,
        expires_at=now + timedelta(days=7),
        created_at=now,
    )
    db.add(invitation)
    await db.flush()
    return invitation


async def remove_member(
    db: AsyncSession,
    team_id: uuid.UUID,
    member_user_id: uuid.UUID,
    requesting_user_id: uuid.UUID,
) -> bool:
    # Verify requester is owner
    team_result = await db.execute(
        select(Team).where(Team.id == team_id)
    )
    team = team_result.scalar_one_or_none()
    if not team or team.owner_id != requesting_user_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only team owner can remove members"
        )

    result = await db.execute(
        select(TeamMember).where(
            TeamMember.team_id == team_id,
            TeamMember.user_id == member_user_id,
            TeamMember.removed_at.is_(None),
        )
    )
    member = result.scalar_one_or_none()
    if not member:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Member not found"
        )

    member.removed_at = datetime.now(timezone.utc)
    await db.flush()
    return True


# ── API Keys ──────────────────────────────────────────────────

async def create_api_key(
    db: AsyncSession,
    user_id: uuid.UUID,
    name: str,
    scopes: List[str],
    rate_limit_rpm: int = 60,
    monthly_pts_limit: Optional[int] = None,
) -> dict:
    now = datetime.now(timezone.utc)

    # Generate raw key
    raw_key = "sk-live-" + secrets.token_hex(32)
    key_hash = hashlib.sha256(raw_key.encode()).hexdigest()
    key_prefix = raw_key[:16] + "..."

    api_key = ApiKey(
        user_id=user_id,
        name=name,
        key_hash=key_hash,
        key_prefix=key_prefix,
        scopes=scopes,
        rate_limit_rpm=rate_limit_rpm,
        monthly_pts_limit=monthly_pts_limit,
        is_active=True,
        created_at=now,
        updated_at=now,
    )
    db.add(api_key)
    await db.flush()
    await db.refresh(api_key)

    return {
        "api_key": api_key,
        "raw_key": raw_key,
    }


async def get_api_keys(
    db: AsyncSession,
    user_id: uuid.UUID,
) -> List[ApiKey]:
    result = await db.execute(
        select(ApiKey).where(
            ApiKey.user_id == user_id,
            ApiKey.is_active == True,
        ).order_by(ApiKey.created_at.desc())
    )
    return result.scalars().all()


async def revoke_api_key(
    db: AsyncSession,
    user_id: uuid.UUID,
    key_id: uuid.UUID,
) -> bool:
    result = await db.execute(
        select(ApiKey).where(
            ApiKey.id == key_id,
            ApiKey.user_id == user_id,
        )
    )
    key = result.scalar_one_or_none()
    if not key:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="API key not found"
        )
    key.is_active = False
    key.updated_at = datetime.now(timezone.utc)
    await db.flush()
    return True