"""Pydantic models for Meituan business travel API schemas."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ── Search / Query Response ─────────────────────────────────────────


class SearchResultItem(BaseModel):
    """Generic search result item."""

    id: str = Field(..., description="ID")
    name: str = Field(..., description="名称")
    description: Optional[str] = None
    price: Optional[float] = None
    rating: Optional[float] = None
    image: Optional[str] = None
    address: Optional[str] = None
    extra: Optional[Dict[str, Any]] = None


class SearchResultResp(BaseModel):
    """Search results response."""

    items: List[SearchResultItem]
    total: int = 0


# ── Order Schemas ───────────────────────────────────────────────────


class MeituanCreateOrderReq(BaseModel):
    """Create a Meituan order request."""

    biz_type: str = Field(
        ..., description="业务类型: hotel/food/flight/train",
        pattern=r"^(hotel|food|flight|train)$",
    )
    product_id: str = Field(..., description="商品/服务ID", min_length=1)
    product_name: str = Field(..., description="商品名称", min_length=1)
    total_amount: Decimal = Field(..., description="总金额", gt=0)
    cash_paid: Decimal = Field(..., description="现金支付", ge=0)
    balance_paid: Decimal = Field(..., description="余额支付", ge=0)
    detail: Optional[Dict[str, Any]] = Field(
        default=None, description="订单详情(JSON)"
    )


class MeituanOrderResp(BaseModel):
    """Meituan order response."""

    id: int
    user_id: int
    biz_type: str
    order_no: str
    meituan_order_id: Optional[str] = None
    total_amount: float
    cash_paid: float
    balance_paid: float
    reach_half: bool
    bonus_points: int
    status: str
    detail: Optional[Any] = None
    create_time: Optional[str] = None
    update_time: Optional[str] = None


class MeituanOrderListResp(BaseModel):
    """Paginated order list."""

    items: List[MeituanOrderResp]
    total: int
    page: int
    size: int
    total_pages: int
