from typing import List
import uuid
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user
from app.schemas.teams import (
    TeamCreate, TeamResponse, TeamMemberResponse,
    InviteMemberRequest, ApiKeyCreate,
    ApiKeyResponse, ApiKeyCreatedResponse,
)
from app.schemas.common import MessageResponse
from app.services.teams import teams as team_svc

router = APIRouter(prefix="/teams", tags=["Teams & API Keys"])


@router.post("/", response_model=TeamResponse,
             status_code=201,
             summary="Create a new team")
async def create_team(
    data: TeamCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team = await team_svc.create_team(
        db=db,
        user_id=current_user.id,
        name=data.name,
        max_members=data.max_members,
    )
    return TeamResponse.model_validate(team)


@router.get("/me", response_model=TeamResponse,
            summary="Get my team")
async def get_my_team(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    team = await team_svc.get_my_team(db, current_user.id)
    if not team:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="You do not have a team yet"
        )
    return TeamResponse.model_validate(team)


@router.get("/{team_id}/members",
            response_model=List[TeamMemberResponse],
            summary="List team members")
async def get_members(
    team_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    members = await team_svc.get_team_members(
        db, uuid.UUID(team_id), current_user.id
    )
    return [TeamMemberResponse.model_validate(m) for m in members]


@router.post("/{team_id}/invite",
             response_model=MessageResponse,
             summary="Invite a member to the team")
async def invite_member(
    team_id: str,
    data: InviteMemberRequest,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await team_svc.invite_member(
        db=db,
        team_id=uuid.UUID(team_id),
        invited_by=current_user.id,
        email=data.email,
        role=data.role,
    )
    return MessageResponse(
        message=f"Invitation sent to {data.email}"
    )


@router.delete("/{team_id}/members/{member_user_id}",
               response_model=MessageResponse,
               summary="Remove a member from the team")
async def remove_member(
    team_id: str,
    member_user_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await team_svc.remove_member(
        db=db,
        team_id=uuid.UUID(team_id),
        member_user_id=uuid.UUID(member_user_id),
        requesting_user_id=current_user.id,
    )
    return MessageResponse(message="Member removed successfully")


# ── API Keys ──────────────────────────────────────────────────

@router.post("/api-keys", response_model=ApiKeyCreatedResponse,
             status_code=201,
             summary="Create a new API key")
async def create_api_key(
    data: ApiKeyCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await team_svc.create_api_key(
        db=db,
        user_id=current_user.id,
        name=data.name,
        scopes=data.scopes,
        rate_limit_rpm=data.rate_limit_rpm,
        monthly_pts_limit=data.monthly_pts_limit,
    )
    return ApiKeyCreatedResponse(
        api_key=ApiKeyResponse.model_validate(result["api_key"]),
        raw_key=result["raw_key"],
        message="API key created. Copy the key now — it will not be shown again.",
    )


@router.get("/api-keys", response_model=List[ApiKeyResponse],
            summary="List all API keys")
async def get_api_keys(
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    keys = await team_svc.get_api_keys(db, current_user.id)
    return [ApiKeyResponse.model_validate(k) for k in keys]


@router.delete("/api-keys/{key_id}",
               response_model=MessageResponse,
               summary="Revoke an API key")
async def revoke_api_key(
    key_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    await team_svc.revoke_api_key(
        db=db,
        user_id=current_user.id,
        key_id=uuid.UUID(key_id),
    )
    return MessageResponse(message="API key revoked successfully")