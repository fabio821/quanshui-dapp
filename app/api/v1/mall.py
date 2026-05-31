"""Mall API routes — 12 endpoints for products, cart, and orders."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import success_response
from app.models.user import User
from app.schemas.mall import CartAddReq, CartUpdateReq, CheckoutReq
from app.services.mall_service import MallService

router = APIRouter()


# ── Categories ──────────────────────────────────────────────────────


@router.get("/mall/categories", summary="商品分类列表")
async def get_categories(
    db: AsyncSession = Depends(get_db),
):
    """Get all product categories."""
    result = await MallService.get_categories(db=db)
    return success_response(data=result)


# ── Products ────────────────────────────────────────────────────────


@router.get("/mall/products", summary="商品列表")
async def get_products(
    category_id: Optional[int] = Query(
        default=None, description="分类ID筛选"
    ),
    keyword: Optional[str] = Query(default=None, description="搜索关键词"),
    sort_by: str = Query(
        default="default", description="排序: default/price_asc/price_desc/sales"
    ),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated product list with optional filters and sorting."""
    result = await MallService.get_products(
        db=db,
        category_id=category_id,
        keyword=keyword,
        sort_by=sort_by,
        page=page,
        size=size,
    )
    return success_response(data=result)


@router.get("/mall/products/{product_id}", summary="商品详情")
async def get_product(
    product_id: int = Path(..., description="商品ID", gt=0),
    db: AsyncSession = Depends(get_db),
):
    """Get a single product's details."""
    result = await MallService.get_product(db=db, product_id=product_id)
    return success_response(data=result)


# ── Cart ────────────────────────────────────────────────────────────


@router.get("/mall/cart", summary="购物车列表")
async def get_cart(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the current user's shopping cart with product details."""
    result = await MallService.get_cart(db=db, user_id=current_user.id)
    return success_response(data=result)


@router.post("/mall/cart/add", summary="添加购物车")
async def add_to_cart(
    req: CartAddReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Add a product to the shopping cart.

    If the product is already in the cart, increases quantity.
    """
    result = await MallService.add_to_cart(
        db=db,
        user_id=current_user.id,
        product_id=req.product_id,
        quantity=req.quantity,
    )
    return success_response(data=result, message="已添加到购物车")


@router.put("/mall/cart/update", summary="更新购物车数量")
async def update_cart_item(
    req: CartUpdateReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update cart item quantity. Set to 0 to remove."""
    result = await MallService.update_cart_item(
        db=db,
        user_id=current_user.id,
        product_id=req.product_id,
        quantity=req.quantity,
    )
    return success_response(data=result)


@router.delete("/mall/cart/clear", summary="清空购物车")
async def clear_cart(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Remove all items from the shopping cart."""
    result = await MallService.clear_cart(
        db=db, user_id=current_user.id,
    )
    return success_response(data=result, message="购物车已清空")


# ── Orders ──────────────────────────────────────────────────────────


@router.post("/mall/orders/checkout", summary="创建订单(结算)")
async def checkout(
    req: CheckoutReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Create an order from cart items.

    - Deducts stock and removes cart items on success.
    - Returns pending order ready for payment.
    """
    result = await MallService.checkout(
        db=db,
        user_id=current_user.id,
        product_ids=req.product_ids,
        remark=req.remark,
    )
    return success_response(data=result, message="订单创建成功")


@router.post("/mall/orders/{order_no}/pay", summary="支付订单")
async def pay_order(
    order_no: str = Path(..., description="订单号"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Pay for an order using user's balance.

    Deducts from the user's balance and updates order status to paid.
    """
    result = await MallService.pay_order(
        db=db, user_id=current_user.id, order_no=order_no,
    )
    return success_response(data=result, message="支付成功")


@router.post("/mall/orders/{order_no}/cancel", summary="取消订单")
async def cancel_order(
    order_no: str = Path(..., description="订单号"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Cancel an order.

    - Restores product stock.
    - Refunds balance if the order was paid.
    - Only pending or paid orders can be cancelled.
    """
    result = await MallService.cancel_order(
        db=db, user_id=current_user.id, order_no=order_no,
    )
    return success_response(data=result, message="订单已取消")


@router.get("/mall/orders", summary="订单列表")
async def get_orders(
    status: Optional[str] = Query(default=None, description="筛选状态"),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated order list for the current user."""
    result = await MallService.get_orders(
        db=db,
        user_id=current_user.id,
        status=status,
        page=page,
        size=size,
    )
    return success_response(data=result)


@router.get("/mall/orders/{order_no}", summary="订单详情")
async def get_order(
    order_no: str = Path(..., description="订单号"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get a specific order's details."""
    result = await MallService.get_order(
        db=db, user_id=current_user.id, order_no=order_no,
    )
    return success_response(data=result)
