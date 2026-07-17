"""app/services/analytics/metrics.py"""
from typing import Optional, List
from datetime import datetime, timezone, date, timedelta
from decimal import Decimal
import uuid
import random
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func, text
from app.models.analytics import DailyPlatformMetric, ABTest, ABTestAssignment
from app.models.users import User
from app.models.subscriptions import Subscription
from fastapi import HTTPException, status


async def snapshot_daily_metrics(db: AsyncSession) -> DailyPlatformMetric:
    """Take a snapshot of today's platform metrics."""
    today = date.today()
    now = datetime.now(timezone.utc)

    # Check if already exists
    existing = await db.execute(
        select(DailyPlatformMetric).where(DailyPlatformMetric.metric_date == today)
    )
    existing_metric = existing.scalar_one_or_none()

    # Calculate metrics
    dau_result = await db.execute(
        text("SELECT COUNT(DISTINCT user_id) FROM messages WHERE created_at >= :today"),
        {"today": datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)}
    )
    dau = dau_result.scalar() or 0

    new_signups_result = await db.execute(
        text("SELECT COUNT(*) FROM users WHERE DATE(created_at) = :today"),
        {"today": today}
    )
    new_signups = new_signups_result.scalar() or 0

    total_messages_result = await db.execute(
        text("SELECT COUNT(*) FROM messages WHERE DATE(created_at) = :today AND role = 'user'"),
        {"today": today}
    )
    total_messages = total_messages_result.scalar() or 0

    active_subs_result = await db.execute(
        select(func.count(Subscription.id)).where(Subscription.status == 'active')
    )
    active_subs = active_subs_result.scalar() or 0

    revenue_result = await db.execute(
        text("""
            SELECT COALESCE(SUM(amount_pkr), 0)
            FROM payment_transactions
            WHERE status = 'completed' AND DATE(initiated_at) = :today
        """),
        {"today": today}
    )
    revenue = Decimal(str(revenue_result.scalar() or 0))

    pts_result = await db.execute(
        text("SELECT COALESCE(SUM(ABS(delta)), 0) FROM points_ledger WHERE delta < 0 AND DATE(created_at) = :today"),
        {"today": today}
    )
    pts_used = pts_result.scalar() or 0

    if existing_metric:
        existing_metric.dau = dau
        existing_metric.new_signups = new_signups
        existing_metric.total_messages = total_messages
        existing_metric.active_subs = active_subs
        existing_metric.revenue_pkr = revenue
        existing_metric.total_pts_used = pts_used
        existing_metric.gross_margin_pkr = revenue * Decimal('0.7')
        await db.flush()
        return existing_metric

    metric = DailyPlatformMetric(
        metric_date=today,
        dau=dau,
        new_signups=new_signups,
        new_subscribers=0,
        churned=0,
        total_messages=total_messages,
        total_pts_used=pts_used,
        api_cost_pkr=Decimal('0'),
        revenue_pkr=revenue,
        gross_margin_pkr=revenue * Decimal('0.7'),
        active_subs=active_subs,
        mrr_pkr=Decimal(str(active_subs)) * Decimal('9999'),
        created_at=now,
    )
    db.add(metric)
    await db.flush()
    await db.refresh(metric)
    return metric


async def get_metrics_history(
    db: AsyncSession,
    days: int = 30,
) -> List[DailyPlatformMetric]:
    since = date.today() - timedelta(days=days)
    result = await db.execute(
        select(DailyPlatformMetric)
        .where(DailyPlatformMetric.metric_date >= since)
        .order_by(DailyPlatformMetric.metric_date.desc())
    )
    return result.scalars().all()


async def get_platform_stats(db: AsyncSession) -> dict:
    today = date.today()
    now_start = datetime.combine(today, datetime.min.time()).replace(tzinfo=timezone.utc)

    today_dau = await db.execute(
        text("SELECT COUNT(DISTINCT user_id) FROM messages WHERE created_at >= :today"),
        {"today": now_start}
    )
    today_messages = await db.execute(
        text("SELECT COUNT(*) FROM messages WHERE created_at >= :today AND role = 'user'"),
        {"today": now_start}
    )
    today_new_users = await db.execute(
        text("SELECT COUNT(*) FROM users WHERE created_at >= :today"),
        {"today": now_start}
    )
    total_users = await db.execute(select(func.count(User.id)))
    total_revenue = await db.execute(
        text("SELECT COALESCE(SUM(amount_pkr), 0) FROM payment_transactions WHERE status = 'completed'")
    )
    active_subs = await db.execute(
        select(func.count(Subscription.id)).where(Subscription.status == 'active')
    )
    active_count = active_subs.scalar() or 0

    return {
        "today_dau": today_dau.scalar() or 0,
        "today_revenue_pkr": Decimal('0'),
        "today_messages": today_messages.scalar() or 0,
        "today_new_users": today_new_users.scalar() or 0,
        "total_users": total_users.scalar() or 0,
        "total_revenue_pkr": Decimal(str(total_revenue.scalar() or 0)),
        "mrr_pkr": Decimal(str(active_count)) * Decimal('9999'),
    }


async def create_ab_test(
    db: AsyncSession,
    name: str,
    variants: list,
    target_metric: str,
    hypothesis: Optional[str] = None,
) -> ABTest:
    existing = await db.execute(select(ABTest).where(ABTest.name == name))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,
                            detail=f"A/B test '{name}' already exists")

    now = datetime.now(timezone.utc)
    test = ABTest(
        name=name,
        hypothesis=hypothesis,
        variants=variants,
        target_metric=target_metric,
        status="draft",
        created_at=now,
        updated_at=now,
    )
    db.add(test)
    await db.flush()
    await db.refresh(test)
    return test


async def get_ab_tests(db: AsyncSession) -> List[ABTest]:
    result = await db.execute(
        select(ABTest).order_by(ABTest.created_at.desc())
    )
    return result.scalars().all()


async def assign_user_to_test(
    db: AsyncSession,
    test_id: uuid.UUID,
    user_id: uuid.UUID,
) -> ABTestAssignment:
    # Check existing assignment
    existing = await db.execute(
        select(ABTestAssignment).where(
            ABTestAssignment.test_id == test_id,
            ABTestAssignment.user_id == user_id,
        )
    )
    existing_assignment = existing.scalar_one_or_none()
    if existing_assignment:
        return existing_assignment

    # Get test
    test_result = await db.execute(select(ABTest).where(ABTest.id == test_id))
    test = test_result.scalar_one_or_none()
    if not test:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="A/B test not found")

    # Assign variant randomly based on weights
    variants = test.variants
    total_weight = sum(v.get('weight', 50) for v in variants)
    rand = random.uniform(0, total_weight)
    cumulative = 0
    assigned_variant = variants[0]['name']
    for v in variants:
        cumulative += v.get('weight', 50)
        if rand <= cumulative:
            assigned_variant = v['name']
            break

    now = datetime.now(timezone.utc)
    assignment = ABTestAssignment(
        test_id=test_id,
        user_id=user_id,
        variant=assigned_variant,
        converted=False,
        assigned_at=now,
    )
    db.add(assignment)
    await db.flush()
    await db.refresh(assignment)
    return assignment
