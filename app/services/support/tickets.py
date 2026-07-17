"""
app/services/support/tickets.py
Support ticket management service.
"""
from typing import Optional, List
from datetime import datetime, timezone
import uuid
import secrets
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from app.models.support import SupportTicket, SupportMessage
from fastapi import HTTPException, status


async def create_ticket(
    db: AsyncSession,
    user_id: uuid.UUID,
    subject: str,
    category: str,
    body: str,
) -> SupportTicket:
    now = datetime.now(timezone.utc)

    # Generate ticket reference
    count_result = await db.execute(select(func.count(SupportTicket.id)))
    count = count_result.scalar() or 0
    ticket_ref = f"TKT-{str(count + 1).zfill(6)}"

    ticket = SupportTicket(
        user_id=user_id,
        ticket_ref=ticket_ref,
        category=category,
        subject=subject,
        status="open",
        priority="normal",
        created_at=now,
        updated_at=now,
    )
    db.add(ticket)
    await db.flush()

    # Add first message
    message = SupportMessage(
        ticket_id=ticket.id,
        sender_id=user_id,
        sender_type="user",
        body=body,
        is_internal=False,
        created_at=now,
        updated_at=now,
    )
    db.add(message)
    await db.flush()
    await db.refresh(ticket)
    return ticket


async def get_my_tickets(
    db: AsyncSession,
    user_id: uuid.UUID,
    limit: int = 20,
    offset: int = 0,
) -> List[SupportTicket]:
    result = await db.execute(
        select(SupportTicket)
        .where(SupportTicket.user_id == user_id)
        .order_by(SupportTicket.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return result.scalars().all()


async def get_ticket_with_messages(
    db: AsyncSession,
    ticket_id: uuid.UUID,
    user_id: uuid.UUID,
) -> dict:
    result = await db.execute(
        select(SupportTicket).where(
            SupportTicket.id == ticket_id,
            SupportTicket.user_id == user_id,
        )
    )
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    messages_result = await db.execute(
        select(SupportMessage)
        .where(
            SupportMessage.ticket_id == ticket_id,
            SupportMessage.is_internal == False,
        )
        .order_by(SupportMessage.created_at.asc())
    )
    messages = messages_result.scalars().all()
    return {"ticket": ticket, "messages": messages}


async def add_message(
    db: AsyncSession,
    ticket_id: uuid.UUID,
    user_id: uuid.UUID,
    body: str,
    sender_type: str = "user",
    is_internal: bool = False,
) -> SupportMessage:
    # Verify ticket exists
    result = await db.execute(
        select(SupportTicket).where(SupportTicket.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    now = datetime.now(timezone.utc)
    message = SupportMessage(
        ticket_id=ticket_id,
        sender_id=user_id,
        sender_type=sender_type,
        body=body,
        is_internal=is_internal,
        created_at=now,
        updated_at=now,
    )
    db.add(message)

    # Update ticket status to in_progress if was open
    if ticket.status == "open":
        ticket.status = "in_progress"
        ticket.updated_at = now

    await db.flush()
    await db.refresh(message)
    return message


async def close_ticket(
    db: AsyncSession,
    ticket_id: uuid.UUID,
    user_id: uuid.UUID,
) -> SupportTicket:
    result = await db.execute(
        select(SupportTicket).where(
            SupportTicket.id == ticket_id,
            SupportTicket.user_id == user_id,
        )
    )
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    now = datetime.now(timezone.utc)
    ticket.status = "closed"
    ticket.resolved_at = now
    ticket.updated_at = now
    await db.flush()
    return ticket


async def get_all_tickets(
    db: AsyncSession,
    limit: int = 50,
    offset: int = 0,
    status_filter: Optional[str] = None,
) -> List[SupportTicket]:
    query = select(SupportTicket)
    if status_filter:
        query = query.where(SupportTicket.status == status_filter)
    query = query.order_by(SupportTicket.created_at.desc()).limit(limit).offset(offset)
    result = await db.execute(query)
    return result.scalars().all()


async def update_ticket_status(
    db: AsyncSession,
    ticket_id: uuid.UUID,
    new_status: str,
    priority: Optional[str] = None,
) -> SupportTicket:
    result = await db.execute(
        select(SupportTicket).where(SupportTicket.id == ticket_id)
    )
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Ticket not found"
        )

    now = datetime.now(timezone.utc)
    ticket.status = new_status
    if priority:
        ticket.priority = priority
    if new_status == "resolved":
        ticket.resolved_at = now
    ticket.updated_at = now
    await db.flush()
    return ticket