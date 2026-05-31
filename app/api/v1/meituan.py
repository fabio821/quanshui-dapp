"""Meituan business travel API — 8 endpoints for search and order management."""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import success_response
from app.models.user import User
from app.schemas.meituan import MeituanCreateOrderReq
from app.services.meituan_service import MeituanService

router = APIRouter()


# ── Search / Browse ─────────────────────────────────────────────────


@router.get("/meituan/hotels", summary="搜索酒店")
async def search_hotels(
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
):
    """Search hotels via Meituan MCP interface."""
    result = await MeituanService.search_hotels(
        keyword=keyword, page=page, size=size,
    )
    return success_response(data=result)


@router.get("/meituan/hotel/{hotel_id}", summary="酒店详情")
async def get_hotel_detail(
    hotel_id: str = Path(..., description="酒店ID"),
):
    """Get hotel detail information by ID."""
    result = await MeituanService.get_hotel_detail(hotel_id=hotel_id)
    return success_response(data=result)


@router.get("/meituan/food", summary="搜索美食")
async def search_food(
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
):
    """Search restaurants and food via Meituan MCP interface."""
    result = await MeituanService.search_food(
        keyword=keyword, page=page, size=size,
    )
    return success_response(data=result)


@router.get("/meituan/flights", summary="搜索机票")
async def search_flights(
    departure: Optional[str] = Query(default=None, description="出发城市"),
    arrival: Optional[str] = Query(default=None, description="到达城市"),
    date: Optional[str] = Query(default=None, description="出发日期(YYYY-MM-DD)"),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
):
    """Search flights via Meituan MCP interface."""
    result = await MeituanService.search_flights(
        departure=departure, arrival=arrival, date=date,
        page=page, size=size,
    )
    return success_response(data=result)


@router.get("/meituan/trains", summary="搜索火车票")
async def search_trains(
    departure: Optional[str] = Query(default=None, description="出发城市"),
    arrival: Optional[str] = Query(default=None, description="到达城市"),
    date: Optional[str] = Query(default=None, description="出发日期(YYYY-MM-DD)"),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
):
    """Search trains via Meituan MCP interface."""
    result = await MeituanService.search_trains(
        departure=departure, arrival=arrival, date=date,
        page=page, size=size,
    )
    return success_response(data=result)


# ── Order Management ────────────────────────────────────────────────


@router.post("/meituan/order/create", summary="创建美团订单")
async def create_meituan_order(
    req: MeituanCreateOrderReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create a Meituan business travel order.

    Supports hotel, food, flight, and train bookings.
    Deducts from user balance if balance_paid > 0.
    """
    result = await MeituanService.create_order(
        db=db,
        user_id=current_user.id,
        biz_type=req.biz_type,
        product_id=req.product_id,
        product_name=req.product_name,
        total_amount=req.total_amount,
        cash_paid=req.cash_paid,
        balance_paid=req.balance_paid,
        detail=req.detail,
    )
    return success_response(data=result, message="订单创建成功")


@router.post("/meituan/order/{order_no}/cancel", summary="取消美团订单")
async def cancel_meituan_order(
    order_no: str = Path(..., description="平台订单号"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Cancel a Meituan order.

    Refunds balance if balance was used for this order.
    Cannot cancel completed orders.
    """
    result = await MeituanService.cancel_order(
        db=db, user_id=current_user.id, order_no=order_no,
    )
    return success_response(data=result, message="订单已取消")


@router.get("/meituan/order/{order_no}", summary="美团订单详情")
async def get_meituan_order(
    order_no: str = Path(..., description="平台订单号"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get details of a specific Meituan order.

    Only returns orders belonging to the authenticated user.
    """
    result = await MeituanService.get_order(
        db=db, user_id=current_user.id, order_no=order_no,
    )
    return success_response(data=result)
