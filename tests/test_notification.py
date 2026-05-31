"""Tests for notification module."""

from __future__ import annotations

from unittest.mock import AsyncMock, patch

import pytest

from app.models.notification import Notification
from app.services.notification_service import NotificationService


@pytest.mark.asyncio
async def test_create_notification():
    db = AsyncMock()
    db.flush.return_value = None

    result = await NotificationService.create_notification(
        db, 1, "测试标题", "测试内容", "system",
    )
    assert result["title"] == "测试标题"
    assert result["user_id"] == 1
    assert result["is_read"] is False
    db.add.assert_called_once()


@pytest.mark.asyncio
async def test_batch_create_notifications():
    db = AsyncMock()
    result = await NotificationService.batch_create_notifications(
        db, [1, 2, 3], "批量通知", "批量内容",
    )
    assert result["total"] == 3
    assert db.add_all.called


@pytest.mark.asyncio
async def test_mark_read():
    db = AsyncMock()
    db.execute.return_value.rowcount = 2
    result = await NotificationService.mark_read(db, 1)
    assert result["updated"] == 2


@pytest.mark.asyncio
async def test_get_notifications():
    db = AsyncMock()
    db.execute.return_value.scalars.return_value.all.return_value = []
    db.execute.return_value.scalar.return_value = 0
    result = await NotificationService.get_notifications(db, 1)
    assert result["total"] == 0
    assert result["unread_count"] == 0
