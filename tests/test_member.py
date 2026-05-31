"""Tests for member/level module."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from app.models.member import UserExp, ExpLog, LevelBenefit
from app.services.member_service import MemberService


@pytest.mark.asyncio
async def test_checkin_first_time():
    db = AsyncMock()
    db.begin.return_value.__aenter__.return_value = db
    db.execute.return_value.scalar_one_or_none.return_value = None  # No existing UserExp

    user_exp = UserExp(user_id=1)
    with patch.object(MemberService, '_ensure_user_exp', return_value=user_exp):
        with patch.object(MemberService, '_check_level_up', return_value=None):
            result = await MemberService.checkin(db, 1)

    assert result["streak"] == 1
    assert result["bonus_exp"] == 5
    assert result["bonus_drop"] == 100


@pytest.mark.asyncio
async def test_checkin_already_done():
    db = AsyncMock()
    user_exp = UserExp(user_id=1, last_checkin_date=date.today())
    db.execute.return_value.scalar_one_or_none.return_value = user_exp

    with patch.object(MemberService, '_ensure_user_exp', return_value=user_exp):
        with pytest.raises(Exception) as exc:
            await MemberService.checkin(db, 1)
        assert "今日已签到" in str(exc.value)


@pytest.mark.asyncio
async def test_get_level_info():
    db = AsyncMock()
    user_exp = UserExp(user_id=1, level=2, total_exp=150, current_exp=50)
    db.execute.return_value.scalar_one_or_none.side_effect = [
        user_exp,
        LevelBenefit(level=2, level_name="泉水涓流", min_exp=100, max_exp=299, benefits='[]'),
        LevelBenefit(level=3, level_name="泉水溪流", min_exp=300, max_exp=699, benefits='[]'),
    ]

    with patch.object(MemberService, '_ensure_user_exp', return_value=user_exp):
        info = await MemberService.get_level_info(db, 1)

    assert info["level"] == 2
    assert info["level_name"] == "泉水涓流"
    assert info["next_level_exp"] == 300


@pytest.mark.asyncio
async def test_get_ranking():
    db = AsyncMock()
    db.execute.return_value.scalars.return_value.all.return_value = []
    db.execute.return_value.scalar.return_value = 0
    ranking = await MemberService.get_ranking(db, 1, 10)
    assert ranking["total"] == 0
