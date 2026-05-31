"""Pydantic models for notification API schemas."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


class NotificationResp(BaseModel):
    """Notification response."""

    id: int
    user_id: int
    title: str
    content: str
    notification_type: str
    is_read: bool
    reference_id: Optional[str] = None
    reference_type: Optional[str] = None
    create_time: Optional[str] = None


class NotificationListResp(BaseModel):
    """Paginated notification list."""

    items: List[NotificationResp]
    total: int
    page: int
    size: int
    total_pages: int
    unread_count: int = 0


class NotificationCreateReq(BaseModel):
    """Create a notification for a single user."""

    user_id: int = Field(..., description="目标用户ID", gt=0)
    title: str = Field(..., description="通知标题", min_length=1, max_length=200)
    content: str = Field(..., description="通知内容", min_length=1)
    notification_type: str = Field(default="system", description="通知类型")
    reference_id: Optional[str] = Field(default=None, description="关联业务ID")
    reference_type: Optional[str] = Field(default=None, description="关联业务类型")


class NotificationBatchCreateReq(BaseModel):
    """Batch-create notifications for multiple users."""

    user_ids: List[int] = Field(..., description="目标用户ID列表", min_length=1)
    title: str = Field(..., description="通知标题", min_length=1, max_length=200)
    content: str = Field(..., description="通知内容", min_length=1)
    notification_type: str = Field(default="system", description="通知类型")
    reference_id: Optional[str] = Field(default=None, description="关联业务ID")
    reference_type: Optional[str] = Field(default=None, description="关联业务类型")
