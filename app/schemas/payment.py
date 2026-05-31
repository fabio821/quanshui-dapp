"""Pydantic models for payment API request/response schemas."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field, field_validator


class HybridPayReq(BaseModel):
    """Request for hybrid payment (cash + balance)."""

    order_id: str = Field(..., description="业务订单号", min_length=1, max_length=64)
    total: Decimal = Field(..., description="总金额", gt=0)
    cash_amount: Decimal = Field(..., description="现金支付金额", ge=0)
    balance_amount: Decimal = Field(..., description="余额支付金额", ge=0)
    channel: str = Field(
        ..., description="现金支付渠道: alipay/wechat",
        pattern=r"^(alipay|wechat)$",
    )

    @field_validator("total")
    @classmethod
    def total_matches_sum(cls, v: Decimal, info) -> Decimal:
        data = info.data
        if "cash_amount" in data and "balance_amount" in data:
            total_from_parts = data["cash_amount"] + data["balance_amount"]
            if v != total_from_parts:
                raise ValueError("total 必须等于 cash_amount + balance_amount")
        return v


class PaymentResp(BaseModel):
    """Payment response."""

    order_id: str
    total_amount: float
    cash_amount: float
    balance_amount: float
    channel: Optional[str] = None
    status: str
    paid_at: Optional[str] = None
    message: str = "success"


class PayCallbackResp(BaseModel):
    """Callback response (for downstream use)."""

    code: int = 0
    message: str = "success"
    data: Optional[Dict[str, Any]] = None


class PaymentOrderResp(BaseModel):
    """Payment order record."""

    id: int
    order_id: str
    user_id: int
    total_amount: float
    cash_amount: float
    balance_amount: float
    cash_channel: Optional[str] = None
    status: str
    paid_at: Optional[str] = None
    create_time: Optional[str] = None
    update_time: Optional[str] = None


class PaymentOrderListResp(BaseModel):
    """Paginated payment order list."""

    items: List[PaymentOrderResp]
    total: int
    page: int
    size: int
    total_pages: int
