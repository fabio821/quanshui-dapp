"""Pydantic models for mall (e-commerce) API schemas."""

from __future__ import annotations

from decimal import Decimal
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# ── Category ────────────────────────────────────────────────────────


class CategoryResp(BaseModel):
    """Product category."""

    id: int
    name: str
    icon: Optional[str] = None
    sort_order: int = 0


# ── Product ─────────────────────────────────────────────────────────


class ProductResp(BaseModel):
    """Product response."""

    id: int
    category_id: int
    name: str
    description: Optional[str] = None
    price: float
    stock: int
    sales: int
    image: Optional[str] = None
    images: Optional[List[str]] = None
    status: str


class ProductListResp(BaseModel):
    """Paginated product list."""

    items: List[ProductResp]
    total: int
    page: int
    size: int
    total_pages: int


# ── Cart ────────────────────────────────────────────────────────────


class CartAddReq(BaseModel):
    """Add item to cart."""

    product_id: int = Field(..., description="商品ID", gt=0)
    quantity: int = Field(default=1, description="数量", ge=1, le=999)


class CartUpdateReq(BaseModel):
    """Update cart item quantity."""

    product_id: int = Field(..., description="商品ID", gt=0)
    quantity: int = Field(..., description="新数量(0=删除)", ge=0, le=999)


class CartItemResp(BaseModel):
    """Cart item response."""

    id: int
    product_id: int
    product_name: Optional[str] = None
    product_image: Optional[str] = None
    price: float
    quantity: int
    sub_total: float


class CartResp(BaseModel):
    """Full cart response."""

    items: List[CartItemResp]
    total_amount: float


# ── Order ────────────────────────────────────────────────────────────


class CheckoutReq(BaseModel):
    """Checkout request — create order from cart items."""

    product_ids: Optional[List[int]] = Field(
        default=None, description="要结算的商品ID列表(空=全部)"
    )
    remark: Optional[str] = Field(default=None, max_length=500, description="订单备注")


class OrderItemResp(BaseModel):
    """Order item in response."""

    id: int
    product_id: int
    product_name: str
    product_image: Optional[str] = None
    price: float
    quantity: int
    sub_total: float


class MallOrderResp(BaseModel):
    """Mall order response."""

    id: int
    order_no: str
    user_id: int
    total_amount: float
    status: str
    paid_at: Optional[str] = None
    paid_amount: Optional[float] = None
    remark: Optional[str] = None
    items: List[OrderItemResp] = []
    create_time: Optional[str] = None
    update_time: Optional[str] = None


class MallOrderListResp(BaseModel):
    """Paginated order list."""

    items: List[MallOrderResp]
    total: int
    page: int
    size: int
    total_pages: int
