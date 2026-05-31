"""Tests for asset management module."""

from __future__ import annotations

from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.asset import UserAssets, AssetLog
from app.services.asset_service import AssetService


@pytest.mark.asyncio
async def test_ensure_assets_creates_new():
    db = AsyncMock()
    db.execute.return_value.scalar_one_or_none.return_value = None
    assets = await AssetService.ensure_assets(db, 1)
    assert assets.user_id == 1
    db.add.assert_called_once()


@pytest.mark.asyncio
async def test_mint_quan_success():
    db = AsyncMock()
    db.begin.return_value.__aenter__.return_value = db
    # Setup existing assets with enough DROP
    existing = UserAssets(user_id=1, drop_balance=Decimal("500"), quan_balance=Decimal("0"))
    db.execute.return_value.scalar_one_or_none.return_value = existing
    # Mock refresh
    db.refresh.return_value = existing

    with patch.object(AssetService, 'ensure_assets', return_value=existing):
        result = await AssetService.mint_quan(db, 1, Decimal("200"))

    assert result["quan_balance"] == 2.0


@pytest.mark.asyncio
async def test_mint_quan_not_multiple_of_100():
    db = AsyncMock()
    with pytest.raises(Exception) as exc:
        await AssetService.mint_quan(db, 1, Decimal("150"))
    assert "100 的倍数" in str(exc.value)


@pytest.mark.asyncio
async def test_mint_balance_success():
    db = AsyncMock()
    db.begin.return_value.__aenter__.return_value = db
    existing = UserAssets(user_id=1, drop_balance=Decimal("500"), balance=Decimal("0"))
    db.execute.return_value.scalar_one_or_none.return_value = existing

    with patch.object(AssetService, 'ensure_assets', return_value=existing):
        result = await AssetService.mint_balance(db, 1, Decimal("300"))

    assert result["balance"] == 3.0


@pytest.mark.asyncio
async def test_redeem_quan_to_balance():
    db = AsyncMock()
    db.begin.return_value.__aenter__.return_value = db
    existing = UserAssets(user_id=1, quan_balance=Decimal("10"), balance=Decimal("0"))
    db.execute.return_value.scalar_one_or_none.return_value = existing

    with patch.object(AssetService, 'ensure_assets', return_value=existing):
        result = await AssetService.redeem_quan_to_balance(db, 1, Decimal("5"))

    assert result["quan_balance"] == 5.0
    assert result["balance"] == 5.0
