"""Dividend API routes — 4 endpoints for daily dividend."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import success_response
from app.models.user import User
from app.services.dividend_service import DividendService

router = APIRouter()


@router.post("/dividend/trigger", summary="触发每日分红(管理)")
async def trigger_dividend(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Trigger the daily dividend snapshot (admin).

    Calculates the dividend pool (0.1% of total QUAN), allocates
    proportionally to all QUAN holders, and builds a Merkle Tree
    for verifiable claims.
    """
    result = await DividendService.trigger_daily_dividend(db=db)
    return success_response(data=result, message="分红快照已创建")


@router.post("/dividend/claim/{snapshot_id}", summary="领取分红")
async def claim_dividend(
    snapshot_id: int = Path(..., description="分红快照ID", gt=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Claim dividend for a specific snapshot.

    Verifies the Merkle proof before releasing QUAN tokens.
    """
    result = await DividendService.claim_dividend(
        db=db, user_id=current_user.id, snapshot_id=snapshot_id,
    )
    return success_response(data=result, message="分红领取成功")


@router.get("/dividend/claimable", summary="可领取分红")
async def get_claimable(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all unclaimed dividend allocations for the current user."""
    result = await DividendService.get_claimable(
        db=db, user_id=current_user.id,
    )
    return success_response(data=result)


@router.get("/dividend/history", summary="分红记录")
async def get_dividend_history(
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated dividend history for the current user."""
    result = await DividendService.get_history(
        db=db, user_id=current_user.id, page=page, size=size,
    )
    return success_response(data=result)
