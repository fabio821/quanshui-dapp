"""Game betting API routes — 8 endpoints for BTC, football, futures games."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import success_response
from app.models.user import User
from app.schemas.game import PlaceBetReq
from app.services.game_service import GameService

router = APIRouter()


# ── Issue Queries ───────────────────────────────────────────────────


@router.get("/game/btc/issues", summary="BTC期号列表")
async def get_btc_issues(
    status: Optional[str] = Query(
        default=None, description="筛选状态: open/closed/settled/cancelled"
    ),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """Get BTC price prediction game issues."""
    result = await GameService.get_issues(
        db=db, game_type="btc", status=status, page=page, size=size,
    )
    return success_response(data=result)


@router.get("/game/football/matches", summary="足球比赛列表")
async def get_football_matches(
    status: Optional[str] = Query(
        default=None, description="筛选状态: open/closed/settled/cancelled"
    ),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """Get football match betting issues."""
    result = await GameService.get_issues(
        db=db, game_type="football", status=status, page=page, size=size,
    )
    return success_response(data=result)


@router.get("/game/futures/issues", summary="期货期号列表")
async def get_futures_issues(
    status: Optional[str] = Query(
        default=None, description="筛选状态: open/closed/settled/cancelled"
    ),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """Get futures price prediction game issues."""
    result = await GameService.get_issues(
        db=db, game_type="futures", status=status, page=page, size=size,
    )
    return success_response(data=result)


# ── Place Bets ──────────────────────────────────────────────────────


@router.post("/game/btc/place", summary="BTC投注")
async def place_btc_bet(
    req: PlaceBetReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Place a bet on a BTC price prediction issue.

    Deducts game coins from the user's balance and records the bet.
    """
    result = await GameService.place_bet(
        db=db,
        user_id=current_user.id,
        game_type="btc",
        issue_id=req.issue_id,
        option=req.option,
        amount=req.amount,
    )
    return success_response(data=result, message="投注成功")


@router.post("/game/football/place", summary="足球投注")
async def place_football_bet(
    req: PlaceBetReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Place a bet on a football match issue.

    Deducts game coins from the user's balance and records the bet.
    """
    result = await GameService.place_bet(
        db=db,
        user_id=current_user.id,
        game_type="football",
        issue_id=req.issue_id,
        option=req.option,
        amount=req.amount,
    )
    return success_response(data=result, message="投注成功")


@router.post("/game/futures/place", summary="期货投注")
async def place_futures_bet(
    req: PlaceBetReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Place a bet on a futures price prediction issue.

    Deducts game coins from the user's balance and records the bet.
    """
    result = await GameService.place_bet(
        db=db,
        user_id=current_user.id,
        game_type="futures",
        issue_id=req.issue_id,
        option=req.option,
        amount=req.amount,
    )
    return success_response(data=result, message="投注成功")


# ── Order Queries ───────────────────────────────────────────────────


@router.get("/game/orders", summary="投注记录列表")
async def get_game_orders(
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get all betting orders for the current user.

    Sorted by newest first. Supports pagination.
    """
    result = await GameService.get_user_orders(
        db=db, user_id=current_user.id, page=page, size=size,
    )
    return success_response(data=result)


@router.get("/game/orders/{order_id}", summary="投注记录详情")
async def get_game_order_detail(
    order_id: int = Path(..., description="投注记录ID", gt=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get details of a specific betting order.

    Only returns orders belonging to the authenticated user.
    """
    result = await GameService.get_user_order_by_id(
        db=db, user_id=current_user.id, bet_id=order_id,
    )
    return success_response(data=result)
