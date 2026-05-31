"""Payment API routes — 4 endpoints for hybrid pay, callbacks, orders."""

from __future__ import annotations

from typing import Any, Dict

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import success_response
from app.models.user import User
from app.schemas.payment import HybridPayReq
from app.services.payment_service import PaymentService

router = APIRouter()


@router.post("/pay/hybrid", summary="混合支付")
async def hybrid_pay(
    req: HybridPayReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Execute a hybrid payment (cash channel + balance).

    Rules:
    - Cash amount must be ≥ 50% of total (unless paying entirely with balance).
    - Balance is deducted first; if insufficient, cash covers the shortfall.
    - Pure balance payments complete immediately.
    - Hybrid payments return a pending order for downstream cash channel processing.
    """
    result = await PaymentService.hybrid_pay(
        db=db,
        user_id=current_user.id,
        order_id=req.order_id,
        total=req.total,
        cash_amount=req.cash_amount,
        balance_amount=req.balance_amount,
        channel=req.channel,
    )
    return success_response(data=result, message=result.get("message", "处理中"))


@router.post("/pay/alipay/callback", summary="支付宝回调")
async def alipay_callback(
    callback_data: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
):
    """Handle Alipay payment callback (async notification).

    Verifies HMAC signature and updates payment status.
    Expects a JSON body with order_id, trade_no, status, and sign fields.
    """
    result = await PaymentService.handle_alipay_callback(
        db=db, callback_data=callback_data,
    )
    return result


@router.post("/pay/wechat/callback", summary="微信支付回调")
async def wechat_callback(
    callback_data: Dict[str, Any],
    db: AsyncSession = Depends(get_db),
):
    """Handle WeChat payment callback (async notification).

    Verifies HMAC signature and updates payment status.
    Expects a JSON body with order_id, trade_no, status, and sign fields.
    """
    result = await PaymentService.handle_wechat_callback(
        db=db, callback_data=callback_data,
    )
    return result


@router.get("/pay/orders", summary="支付订单列表")
async def get_payment_orders(
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get payment order history for the authenticated user."""
    result = await PaymentService.get_orders(
        db=db, user_id=current_user.id, page=page, size=size,
    )
    return success_response(data=result)
