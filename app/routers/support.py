from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user, get_admin
from app.schemas.support import (
    SupportTicketCreate, SupportTicketResponse,
    SupportMessageCreate, SupportMessageResponse,
    SupportTicketWithMessagesResponse,
    UpdateTicketStatusRequest,
)
from app.schemas.common import MessageResponse
from app.services.support import tickets as ticket_svc

router = APIRouter(prefix="/support", tags=["Support"])


@router.post("/tickets",
             response_model=SupportTicketResponse,
             status_code=201,
             summary="Create a support ticket")
async def create_ticket(
    data: SupportTicketCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await ticket_svc.create_ticket(
        db=db,
        user_id=current_user.id,
        subject=data.subject,
        category=data.category,
        body=data.body,
    )
    return SupportTicketResponse.model_validate(ticket)


@router.get("/tickets",
            response_model=List[SupportTicketResponse],
            summary="List my support tickets")
async def get_my_tickets(
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    tickets = await ticket_svc.get_my_tickets(
        db, current_user.id, limit=limit, offset=offset
    )
    return [SupportTicketResponse.model_validate(t) for t in tickets]


@router.get("/tickets/{ticket_id}",
            response_model=SupportTicketWithMessagesResponse,
            summary="Get ticket with all messages")
async def get_ticket(
    ticket_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await ticket_svc.get_ticket_with_messages(
        db, uuid.UUID(ticket_id), current_user.id
    )
    return SupportTicketWithMessagesResponse(
        ticket=SupportTicketResponse.model_validate(result["ticket"]),
        messages=[SupportMessageResponse.model_validate(m)
                  for m in result["messages"]],
    )


@router.post("/tickets/{ticket_id}/messages",
             response_model=SupportMessageResponse,
             status_code=201,
             summary="Reply to a support ticket")
async def add_message(
    ticket_id: str,
    data: SupportMessageCreate,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    message = await ticket_svc.add_message(
        db=db,
        ticket_id=uuid.UUID(ticket_id),
        user_id=current_user.id,
        body=data.body,
        sender_type="user",
    )
    return SupportMessageResponse.model_validate(message)


@router.patch("/tickets/{ticket_id}/close",
              response_model=SupportTicketResponse,
              summary="Close a support ticket")
async def close_ticket(
    ticket_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    ticket = await ticket_svc.close_ticket(
        db, uuid.UUID(ticket_id), current_user.id
    )
    return SupportTicketResponse.model_validate(ticket)


# ── Admin endpoints ───────────────────────────────────────────

@router.get("/admin/tickets",
            response_model=List[SupportTicketResponse],
            summary="List all tickets — admin only")
async def get_all_tickets(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    status: Optional[str] = Query(default=None),
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    tickets = await ticket_svc.get_all_tickets(
        db, limit=limit, offset=offset, status_filter=status
    )
    return [SupportTicketResponse.model_validate(t) for t in tickets]


@router.patch("/admin/tickets/{ticket_id}/status",
              response_model=SupportTicketResponse,
              summary="Update ticket status — admin only")
async def update_ticket_status(
    ticket_id: str,
    data: UpdateTicketStatusRequest,
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    ticket = await ticket_svc.update_ticket_status(
        db=db,
        ticket_id=uuid.UUID(ticket_id),
        new_status=data.status,
        priority=data.priority,
    )
    return SupportTicketResponse.model_validate(ticket)