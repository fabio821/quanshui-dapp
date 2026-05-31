"""Celery tasks for notification automation."""

from __future__ import annotations

import asyncio
import logging

from app.tasks.celery_app import celery_app

logger = logging.getLogger("tasks.notification")


@celery_app.task(bind=True, max_retries=3)
def schedule_batch_notification(
    self,
    user_ids: list,
    title: str,
    content: str,
    notification_type: str = "system",
    reference_id: str = None,
    reference_type: str = None,
):
    """Send batch notification asynchronously via Celery."""
    try:
        from app.core.database import AsyncSessionFactory
        from app.services.notification_service import NotificationService

        async def _run():
            async with AsyncSessionFactory() as db:
                result = await NotificationService.batch_create_notifications(
                    db,
                    user_ids=user_ids,
                    title=title,
                    content=content,
                    notification_type=notification_type,
                    reference_id=reference_id,
                    reference_type=reference_type,
                )
                await db.commit()
                logger.info(f"Batch notification sent to {len(user_ids)} users")
                return result

        result = asyncio.run(_run())
        return result
    except Exception as exc:
        logger.error(f"Batch notification failed: {exc}")
        raise self.retry(exc=exc, countdown=60)
