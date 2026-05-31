"""Pydantic schemas for merchant/settlement system."""

from __future__ import annotations

from datetime import datetime
from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ===== Request Schemas =====


class BalancePayRequest(BaseModel):
    """余额消费下单请求."""

    merchant_id: int = Field(..., description="商户ID")
    merchant_order_no: str = Field(..., description="商户订单号", max_length=64)
    user_id: int = Field(..., description="用户ID")
    balance_amount: Decimal = Field(..., ge=0.01, description="余额支付金额")
    settle_mode: int = Field(
        default=1, ge=1, le=2,
        description="1:即时到账(微信分账) 2:到账提现(内部余额)"
    )
    remark: Optional[str] = Field(None, description="备注")


class MerchantWithdrawRequest(BaseModel):
    """合作商提现申请."""

    amount: Decimal = Field(..., ge=1, description="提现金额(元)")
    withdraw_type: int = Field(
        default=1, ge=1, le=2,
        description="1:提现到微信商户号 2:提现到银行卡"
    )
    bank_card_no: Optional[str] = Field(None, description="银行卡号(withdraw_type=2时必填)")
    bank_name: Optional[str] = Field(None, description="开户行(withdraw_type=2时必填)")


class ConfirmReceiptRequest(BaseModel):
    """确认收货请求."""

    order_no: str = Field(..., description="结算订单号")


# ===== Response Schemas =====


class BalancePayResponse(BaseModel):
    """余额消费下单响应."""

    order_no: str = Field(..., description="结算订单号")
    settle_type: str = Field(..., description="结算类型: instant/account_balance")


class MerchantBalanceResponse(BaseModel):
    """合作商余额查询响应."""

    balance: Decimal = Field(..., description="总余额")
    withdrawable: Decimal = Field(..., description="可提现余额")
    frozen: Decimal = Field(..., description="冻结余额")
    settle_mode: int = Field(..., description="1:即时到账 2:到账提现")


class MerchantWithdrawResponse(BaseModel):
    """提现申请响应."""

    withdraw_id: int = Field(..., description="提现申请ID")
    amount: Decimal = Field(..., description="提现金额")
    status: str = Field(..., description="状态: pending/processing/completed/rejected")


class SettlementOrderResponse(BaseModel):
    """结算订单查询响应."""

    order_no: str
    merchant_id: int
    user_id: Optional[int]
    biz_type: str
    total_amount: Decimal
    balance_amount: Decimal
    merchant_share: Decimal
    platform_fee: Decimal
    settle_mode: int
    settle_type: Optional[str]
    status: int
    paid_at: Optional[datetime]
    confirm_time: Optional[datetime]
    settle_time: Optional[datetime]
    create_time: datetime


class MerchantRecordResponse(BaseModel):
    """余额到账记录."""

    id: int
    merchant_id: int
    amount: Decimal
    source_type: int
    status: int
    source_type_name: Optional[str] = None
    status_name: Optional[str] = None
    create_time: datetime
    settle_time: Optional[datetime]


# ===== API Response Wrapper =====


class ApiResponse(BaseModel):
    """统一API响应格式."""

    code: int = 0
    message: str = "success"
    data: Optional[Any] = None
