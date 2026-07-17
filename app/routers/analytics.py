"""app/routers/analytics.py"""
from typing import List, Optional
import uuid
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from app.dependencies import get_db, get_current_user, get_admin
from app.schemas.analytics import (
    DailyMetricResponse, ABTestCreate, ABTestResponse,
    ABTestAssignResponse, PlatformStatsResponse,
)
from app.services.analytics import metrics as analytics_svc

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/stats",
            response_model=PlatformStatsResponse,
            summary="Get today platform stats — admin only")
async def get_stats(
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    stats = await analytics_svc.get_platform_stats(db)
    return PlatformStatsResponse(**stats)


@router.post("/metrics/snapshot",
             response_model=DailyMetricResponse,
             summary="Take daily metrics snapshot — admin only")
async def snapshot_metrics(
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    metric = await analytics_svc.snapshot_daily_metrics(db)
    return DailyMetricResponse.model_validate(metric)


@router.get("/metrics",
            response_model=List[DailyMetricResponse],
            summary="Get metrics history — admin only")
async def get_metrics(
    days: int = Query(default=30, ge=1, le=365),
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    metrics = await analytics_svc.get_metrics_history(db, days=days)
    return [DailyMetricResponse.model_validate(m) for m in metrics]


@router.post("/ab-tests",
             response_model=ABTestResponse,
             status_code=201,
             summary="Create A/B test — admin only")
async def create_ab_test(
    data: ABTestCreate,
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    test = await analytics_svc.create_ab_test(
        db=db,
        name=data.name,
        variants=data.variants,
        target_metric=data.target_metric,
        hypothesis=data.hypothesis,
    )
    return ABTestResponse.model_validate(test)


@router.get("/ab-tests",
            response_model=List[ABTestResponse],
            summary="List all A/B tests — admin only")
async def get_ab_tests(
    current_admin=Depends(get_admin),
    db: AsyncSession = Depends(get_db),
):
    tests = await analytics_svc.get_ab_tests(db)
    return [ABTestResponse.model_validate(t) for t in tests]


@router.post("/ab-tests/{test_id}/assign",
             response_model=ABTestAssignResponse,
             summary="Assign current user to A/B test variant")
async def assign_to_test(
    test_id: str,
    current_user=Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    assignment = await analytics_svc.assign_user_to_test(
        db=db,
        test_id=uuid.UUID(test_id),
        user_id=current_user.id,
    )
    return ABTestAssignResponse.model_validate(assignment)
