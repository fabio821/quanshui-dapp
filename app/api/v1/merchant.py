"""API routes for merchant/settlement system."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.schemas.merchant import (
    ApiResponse,
    BalancePayRequest,
    BalancePayResponse,
    ConfirmReceiptRequest,
    MerchantBalanceResponse,
    MerchantWithdrawResponse,
    MerchantWithdrawRequest as WithdrawReq,
    SettlementOrderResponse,
    MerchantRecordResponse,
)
from app.services.merchant_service import MerchantService
from app.core.exceptions import NotFoundException, BadRequestException

router = APIRouter(prefix="")


@router.post("/order/balance_pay", response_model=ApiResponse)
async def balance_pay(
    req: BalancePayRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    余额消费下单（合作商选择结算模式）。
    
    - settle_mode=1: 即时到账（微信分账）
    - settle_mode=2: 到账提现（内部余额）
    """
    if current_user.id != req.user_id:
        raise BadRequestException("用户ID不匹配")
    
    order = await MerchantService.process_balance_pay(
        db=db,
        merchant_id=req.merchant_id,
        user_id=req.user_id,
        balance_amount=req.balance_amount,
        settle_mode=req.settle_mode,
        remark=req.remark,
    )
    
    settle_type_map = {1: "instant", 2: "account_balance"}
    
    return ApiResponse(
        code=0,
        message="success",
        data=BalancePayResponse(
            order_no=order.order_no,
            settle_type=settle_type_map.get(req.settle_mode, "unknown"),
        ),
    )


@router.get("/merchant/balance", response_model=ApiResponse)
async def get_merchant_balance(
    merchant_id: int = Query(..., description="商户ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """合作商查询余额（含可提现余额）。"""
    try:
        balance = await MerchantService.get_merchant_balance_info(db, merchant_id)
        merchant = await MerchantService.get_merchant(db, merchant_id)
    except NotFoundException as e:
        raise e
    
    return ApiResponse(
        code=0,
        message="success",
        data=MerchantBalanceResponse(
            balance=balance.balance,
            withdrawable=balance.withdrawable,
            frozen=balance.frozen_balance,
            settle_mode=merchant.balance_settle_mode,
        ),
    )


@router.post("/merchant/withdraw", response_model=ApiResponse)
async def merchant_withdraw(
    req: WithdrawReq,
    merchant_id: int = Query(..., description="商户ID"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """合作商提现申请（从泉水内部余额提现到微信商户号或银行卡）。"""
    try:
        withdraw = await MerchantService.withdraw_from_balance(
            db=db,
            merchant_id=merchant_id,
            amount=req.amount,
            withdraw_type=req.withdraw_type,
            bank_card_no=req.bank_card_no,
            bank_name=req.bank_name,
        )
    except BadRequestException as e:
        raise e
    
    status_map = {0: "pending", 1: "processing", 2: "completed", 3: "rejected"}
    
    return ApiResponse(
        code=0,
        message="提现申请已提交，请等待审核",
        data=MerchantWithdrawResponse(
            withdraw_id=withdraw.id,
            amount=withdraw.amount,
            status=status_map.get(withdraw.status, "pending"),
        ),
    )


@router.post("/order/confirm_receipt", response_model=ApiResponse)
async def confirm_receipt(
    req: ConfirmReceiptRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """确认收货并触发余额结算（适用于购物订单）。"""
    try:
        result = await MerchantService.confirm_receipt_and_settle(db, req.order_no)
    except (NotFoundException, BadRequestException) as e:
        raise e
    
    return ApiResponse(code=0, message=result.get("message", "success"), data=result)


@router.get("/settlement/orders", response_model=ApiResponse)
async def get_settlement_orders(
    merchant_id: Optional[int] = Query(None, description="商户ID"),
    user_id: Optional[int] = Query(None, description="用户ID"),
    status: Optional[int] = Query(None, description="订单状态"),
    biz_type: Optional[str] = Query(None, description="业务类型"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查询结算订单列表。"""
    orders, total = await MerchantService.get_settlement_orders(
        db=db,
        merchant_id=merchant_id,
        user_id=user_id,
        status=status,
        biz_type=biz_type,
        page=page,
        page_size=page_size,
    )
    
    return ApiResponse(
        code=0,
        message="success",
        data={
            "items": [
                SettlementOrderResponse(
                    order_no=o.order_no,
                    merchant_id=o.merchant_id,
                    user_id=o.user_id,
                    biz_type=o.biz_type,
                    total_amount=o.total_amount,
                    balance_amount=o.balance_amount,
                    merchant_share=o.merchant_share,
                    platform_fee=o.platform_fee,
                    settle_mode=o.settle_mode,
                    settle_type=o.settle_type,
                    status=o.status,
                    paid_at=o.paid_at,
                    confirm_time=o.confirm_time,
                    settle_time=o.settle_time,
                    create_time=o.create_time,
                )
                for o in orders
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        },
    )


@router.get("/merchant/records", response_model=ApiResponse)
async def get_merchant_records(
    merchant_id: int = Query(..., description="商户ID"),
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(20, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """查询合作商余额到账记录。"""
    records, total = await MerchantService.get_merchant_records(
        db=db, merchant_id=merchant_id, page=page, page_size=page_size,
    )
    
    source_names = {1: "余额消费到账", 2: "周期结算到账", 3: "提现"}
    status_names = {0: "待入账", 1: "已入账", 2: "已提现"}
    
    return ApiResponse(
        code=0,
        message="success",
        data={
            "items": [
                MerchantRecordResponse(
                    id=r.id,
                    merchant_id=r.merchant_id,
                    amount=r.amount,
                    source_type=r.source_type,
                    status=r.status,
                    source_type_name=source_names.get(r.source_type, ""),
                    status_name=status_names.get(r.status, ""),
                    create_time=r.create_time,
                    settle_time=r.settle_time,
                )
                for r in records
            ],
            "total": total,
            "page": page,
            "page_size": page_size,
        },
    )
