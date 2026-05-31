"""Tests for game betting module."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.game import GameIssue, GameBet
from app.services.game_service import GameService


def _utcnow():
    return datetime.now(timezone.utc).replace(tzinfo=None)


@pytest.mark.asyncio
async def test_place_bet_success():
    db = AsyncMock()
    db.begin.return_value.__aenter__.return_value = db
    db.flush.return_value = None

    issue = GameIssue(
        id=1, game_type="btc", issue_number="BTC-001",
        status="open", options=json.dumps(["up", "down"]),
        close_time=_utcnow() + timedelta(hours=1),
        total_bet_amount=Decimal("0"),
    )
    db.execute.return_value.scalar_one_or_none.return_value = issue

    with patch("app.services.asset_service.AssetService._sub_asset", return_value=MagicMock()):
        result = await GameService.place_bet(db, 1, "btc", 1, "up", Decimal("100"))

    assert result["game_type"] == "btc"
    assert result["option"] == "up"
    assert result["bet_amount"] == 100.0


@pytest.mark.asyncio
async def test_place_bet_invalid_game_type():
    db = AsyncMock()
    with pytest.raises(Exception) as exc:
        await GameService.place_bet(db, 1, "invalid", 1, "up", Decimal("100"))
    assert "无效的游戏类型" in str(exc.value)


@pytest.mark.asyncio
async def test_place_bet_issue_closed():
    db = AsyncMock()
    issue = GameIssue(id=1, game_type="btc", status="closed")
    db.execute.return_value.scalar_one_or_none.return_value = issue
    with pytest.raises(Exception) as exc:
        await GameService.place_bet(db, 1, "btc", 1, "up", Decimal("100"))
    assert "已截止投注" in str(exc.value)


@pytest.mark.asyncio
async def test_settle_issue():
    db = AsyncMock()
    db.begin.return_value.__aenter__.return_value = db

    issue = GameIssue(id=1, game_type="btc", issue_number="BTC-001", status="closed")
    db.execute.return_value.scalar_one_or_none.return_value = issue

    bet = GameBet(id=1, user_id=1, issue_id=1, option="up", bet_amount=Decimal("100"),
                  odds=Decimal("1.5"), status="pending")
    db.execute.return_value.scalars.return_value.all.return_value = [bet]

    with patch("app.services.asset_service.AssetService._add_asset", return_value=MagicMock()):
        result = await GameService.settle_issue(db, "btc", 1, "up")

    assert result["winning_bets"] == 1
    assert result["total_bets"] == 1
