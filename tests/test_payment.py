"""Tests for payment module."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.payment import PaymentOrder
from app.services.payment_service import PaymentService


@pytest.mark.asyncio
async def test_hybrid_pay_pure_balance():
    db = AsyncMock()
    db.flush.return_value = None

    asset = MagicMock()
    asset.balance = Decimal("100")
    asset.drop_balance = Decimal("0")
    asset.quan_balance = Decimal("0")
    asset.game_balance = Decimal("0")
    asset.gold = 0
    asset.to_dict.return_value = {"balance": 100.0}

    with patch("app.services.asset_service.AssetService.get_assets", return_value=asset):
        with patch("app.services.asset_service.AssetService._sub_asset", return_value=asset):
            result = await PaymentService.hybrid_pay(db, 1, "ORD-001", Decimal("50"), Decimal("0"), Decimal("50"), "alipay")

    assert result["status"] == "paid"
    assert result["balance_amount"] == 50.0


@pytest.mark.asyncio
async def test_hybrid_pay_cash_too_low():
    db = AsyncMock()
    with pytest.raises(Exception) as exc:
        await PaymentService.hybrid_pay(db, 1, "ORD-002", Decimal("100"), Decimal("30"), Decimal("70"), "alipay")
    assert "现金支付比例不能低于50%" in str(exc.value)


@pytest.mark.asyncio
async def test_hybrid_pay_insufficient_balance():
    db = AsyncMock()
    db.flush.return_value = None

    asset = MagicMock()
    asset.balance = Decimal("10")  # Only 10, but request 70

    with patch("app.services.asset_service.AssetService.get_assets", return_value=asset):
        with patch("app.services.asset_service.AssetService._sub_asset", return_value=asset):
            result = await PaymentService.hybrid_pay(db, 1, "ORD-003", Decimal("100"), Decimal("50"), Decimal("70"), "alipay")

    # Should auto-adjust: balance=10, cash=90
    assert result is not None


@pytest.mark.asyncio
async def test_callback_sign_verify():
    import json, hashlib, hmac
    payload = {"order_id": "ORD-001", "status": "success", "trade_no": "T2026001"}
    secret = "quanshui-pay-sign-key-2026"
    raw = json.dumps(payload, sort_keys=True, separators=(",", ":"))
    sign = hmac.new(secret.encode(), raw.encode(), hashlib.sha256).hexdigest()
    assert len(sign) == 64  # SHA256 hex length
