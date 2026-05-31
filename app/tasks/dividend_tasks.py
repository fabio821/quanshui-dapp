"""Celery tasks for daily dividend automation."""

from __future__ import annotations

import asyncio
import logging

from app.tasks.celery_app import celery_app

logger = logging.getLogger("tasks.dividend")


@celery_app.task(bind=True, max_retries=3)
def trigger_daily_dividend(self):
    """Trigger the daily dividend snapshot via Celery Beat.

    Calls the DividendService.trigger_daily_dividend() asynchronously.
    """
    try:
        from app.core.database import AsyncSessionFactory
        from app.services.dividend_service import DividendService

        async def _run():
            async with AsyncSessionFactory() as db:
                result = await DividendService.trigger_daily_dividend(db)
                await db.commit()
                logger.info(f"Daily dividend triggered: {result}")
                return result

        result = asyncio.run(_run())
        return result
    except Exception as exc:
        logger.error(f"Dividend trigger failed: {exc}")
        raise self.retry(exc=exc, countdown=300)
