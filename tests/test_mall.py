"""Tests for mall (e-commerce) module."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.mall import CartItem, Product, MallOrder, OrderItem
from app.services.mall_service import MallService


@pytest.mark.asyncio
async def test_get_cart_empty():
    db = AsyncMock()
    db.execute.return_value.scalars.return_value.all.return_value = []
    cart = await MallService.get_cart(db, 1)
    assert cart["items"] == []
    assert cart["total_amount"] == 0.0


@pytest.mark.asyncio
async def test_add_to_cart_new():
    db = AsyncMock()
    product = Product(id=1, name="测试商品", price=Decimal("29.9"), stock=100, status="active")
    db.execute.return_value.scalar_one_or_none.side_effect = [product, None]
    cart = await MallService.add_to_cart(db, 1, 1, 2)
    assert cart is not None


@pytest.mark.asyncio
async def test_checkout_empty_cart():
    db = AsyncMock()
    db.execute.return_value.scalars.return_value.all.return_value = []
    with pytest.raises(Exception) as exc:
        await MallService.checkout(db, 1)
    assert "购物车为空" in str(exc.value)


@pytest.mark.asyncio
async def test_checkout_success():
    db = AsyncMock()
    db.begin.return_value.__aenter__.return_value = db
    db.flush.return_value = None
    product = Product(id=1, name="测试商品", price=Decimal("29.9"), stock=100, status="active")
    cart_item = CartItem(user_id=1, product_id=1, quantity=2)

    db.execute.return_value.scalars.return_value.all.return_value = [cart_item]
    db.execute.return_value.scalar_one_or_none.return_value = product

    with patch.object(MallService, '_get_order_with_items', return_value={"order_no": "ML-TEST", "total_amount": 59.8, "status": "pending"}):
        result = await MallService.checkout(db, 1)
    assert result["total_amount"] == 59.8
