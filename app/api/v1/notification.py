"""Notification API routes — 5 endpoints for notification management."""

from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import success_response
from app.models.user import User
from app.schemas.notification import (
    NotificationBatchCreateReq,
    NotificationCreateReq,
)
from app.services.notification_service import NotificationService

router = APIRouter()


@router.get("/notifications", summary="通知列表")
async def get_notifications(
    unread_only: bool = Query(default=False, description="仅未读"),
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated notifications for the current user.

    Includes unread_count for badge display.
    """
    result = await NotificationService.get_notifications(
        db=db,
        user_id=current_user.id,
        unread_only=unread_only,
        page=page,
        size=size,
    )
    return success_response(data=result)


@router.post("/notifications/read", summary="标记已读")
async def mark_read(
    notification_ids: Optional[List[int]] = Query(
        default=None, description="通知ID列表(空=全部标已读)"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Mark notifications as read.

    If no IDs are provided, marks ALL unread notifications as read.
    """
    result = await NotificationService.mark_read(
        db=db,
        user_id=current_user.id,
        notification_ids=notification_ids,
    )
    return success_response(data=result, message="已标记为已读")


@router.delete("/notifications", summary="删除通知")
async def delete_notifications(
    notification_ids: Optional[List[int]] = Query(
        default=None, description="通知ID列表(空=删除全部已读)"
    ),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Delete notifications.

    If no IDs provided, deletes all READ notifications.
    """
    result = await NotificationService.delete_notifications(
        db=db,
        user_id=current_user.id,
        notification_ids=notification_ids,
    )
    return success_response(data=result, message="删除成功")


@router.post("/notifications/send", summary="发送通知(管理)")
async def send_notification(
    req: NotificationCreateReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send a single notification to a specific user (admin)."""
    result = await NotificationService.create_notification(
        db=db,
        user_id=req.user_id,
        title=req.title,
        content=req.content,
        notification_type=req.notification_type,
        reference_id=req.reference_id,
        reference_type=req.reference_type,
    )
    return success_response(data=result, message="通知已发送")


@router.post("/notifications/batch-send", summary="批量发送通知(管理)")
async def batch_send_notification(
    req: NotificationBatchCreateReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Send the same notification to multiple users (admin).

    Uses bulk insert for efficiency.
    """
    result = await NotificationService.batch_create_notifications(
        db=db,
        user_ids=req.user_ids,
        title=req.title,
        content=req.content,
        notification_type=req.notification_type,
        reference_id=req.reference_id,
        reference_type=req.reference_type,
    )
    return success_response(data=result, message="批量通知已发送")
