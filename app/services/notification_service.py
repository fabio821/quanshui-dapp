"""Notification service — create, read, delete notifications."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, desc, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.notification import Notification, NotificationTemplate


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class NotificationService:
    """Service layer for notification operations."""

    # ── Create (Sync) ───────────────────────────────────────────────

    @staticmethod
    async def create_notification(
        db: AsyncSession,
        user_id: int,
        title: str,
        content: str,
        notification_type: str = "system",
        reference_id: Optional[str] = None,
        reference_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create a single notification for a user (synchronous).

        Args:
            db: Database session.
            user_id: Target user.
            title: Notification title.
            content: Notification content.
            notification_type: Type label.
            reference_id: Optional reference ID.
            reference_type: Optional reference type.

        Returns:
            Dict with created notification data.
        """
        notification = Notification(
            user_id=user_id,
            title=title,
            content=content,
            notification_type=notification_type,
            reference_id=reference_id,
            reference_type=reference_type,
        )
        db.add(notification)
        await db.flush()
        await db.refresh(notification)

        return NotificationService._to_dict(notification)

    # ── Batch Create (Async-friendly, background) ───────────────────

    @staticmethod
    async def batch_create_notifications(
        db: AsyncSession,
        user_ids: List[int],
        title: str,
        content: str,
        notification_type: str = "system",
        reference_id: Optional[str] = None,
        reference_type: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Create the same notification for multiple users.

        Executes a bulk insert for efficiency.

        Args:
            db: Database session.
            user_ids: List of target user IDs.
            title: Notification title.
            content: Notification content.
            notification_type: Type label.
            reference_id: Optional reference ID.
            reference_type: Optional reference type.

        Returns:
            Dict with count of created notifications.
        """
        notifications = [
            Notification(
                user_id=uid,
                title=title,
                content=content,
                notification_type=notification_type,
                reference_id=reference_id,
                reference_type=reference_type,
            )
            for uid in user_ids
        ]
        db.add_all(notifications)
        await db.flush()

        return {
            "total": len(notifications),
            "user_ids": user_ids,
            "title": title,
        }

    # ── Mark as Read ────────────────────────────────────────────────

    @staticmethod
    async def mark_read(
        db: AsyncSession,
        user_id: int,
        notification_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """Mark notifications as read.

        Args:
            db: Database session.
            user_id: The notification owner.
            notification_ids: Specific IDs to mark (None = mark all).

        Returns:
            Dict with count of marked notifications.
        """
        conditions = [
            Notification.user_id == user_id,
            Notification.is_read == False,
        ]
        if notification_ids:
            conditions.append(Notification.id.in_(notification_ids))

        result = await db.execute(
            update(Notification)
            .where(and_(*conditions))
            .values(is_read=True)
        )

        return {"updated": result.rowcount}

    # ── Delete ──────────────────────────────────────────────────────

    @staticmethod
    async def delete_notifications(
        db: AsyncSession,
        user_id: int,
        notification_ids: Optional[List[int]] = None,
    ) -> Dict[str, Any]:
        """Delete notifications.

        Args:
            db: Database session.
            user_id: The notification owner.
            notification_ids: Specific IDs to delete (None = delete all read).

        Returns:
            Dict with count of deleted notifications.
        """
        conditions = [Notification.user_id == user_id]
        if notification_ids:
            conditions.append(Notification.id.in_(notification_ids))
        else:
            # Default: delete all read notifications
            conditions.append(Notification.is_read == True)

        result = await db.execute(
            select(Notification).where(and_(*conditions))
        )
        notifications = result.scalars().all()

        for n in notifications:
            await db.delete(n)

        return {"deleted": len(notifications)}

    # ── Query ───────────────────────────────────────────────────────

    @staticmethod
    async def get_notifications(
        db: AsyncSession,
        user_id: int,
        unread_only: bool = False,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get paginated notifications for a user."""
        conditions = [Notification.user_id == user_id]
        if unread_only:
            conditions.append(Notification.is_read == False)

        query = (
            select(Notification)
            .where(and_(*conditions))
            .order_by(desc(Notification.create_time))
            .offset((page - 1) * size)
            .limit(size)
        )
        count_query = select(func.count(Notification.id)).where(
            and_(*conditions)
        )
        unread_query = select(func.count(Notification.id)).where(
            and_(
                Notification.user_id == user_id,
                Notification.is_read == False,
            )
        )

        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        unread_result = await db.execute(unread_query)
        unread_count = unread_result.scalar() or 0

        result = await db.execute(query)
        notifications = result.scalars().all()

        return {
            "items": [
                NotificationService._to_dict(n) for n in notifications
            ],
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
            "unread_count": unread_count,
        }

    # ── Helpers ─────────────────────────────────────────────────────

    @staticmethod
    def _to_dict(n: Notification) -> Dict[str, Any]:
        return {
            "id": n.id,
            "user_id": n.user_id,
            "title": n.title,
            "content": n.content,
            "notification_type": n.notification_type,
            "is_read": n.is_read,
            "reference_id": n.reference_id,
            "reference_type": n.reference_type,
            "create_time": (
                n.create_time.isoformat() if n.create_time else None
            ),
        }
