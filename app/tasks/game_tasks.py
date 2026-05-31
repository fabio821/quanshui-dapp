"""Celery tasks for game automation (auto-close expired issues)."""

from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timezone

from app.tasks.celery_app import celery_app

logger = logging.getLogger("tasks.game")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


@celery_app.task(bind=True, max_retries=3)
def close_expired_issues(self):
    """Automatically close game issues whose close_time has passed."""
    try:
        from app.core.database import AsyncSessionFactory
        from app.models.game import GameIssue
        from sqlalchemy import select, update

        async def _run():
            async with AsyncSessionFactory() as db:
                now = _utcnow()
                result = await db.execute(
                    select(GameIssue).where(
                        GameIssue.status == "open",
                        GameIssue.close_time < now,
                    )
                )
                issues = result.scalars().all()
                for issue in issues:
                    issue.status = "closed"
                    logger.info(f"Closed issue #{issue.id} ({issue.issue_number})")
                await db.commit()
                return {"closed_count": len(issues)}

        result = asyncio.run(_run())
        return result
    except Exception as exc:
        logger.error(f"Close issues failed: {exc}")
        raise self.retry(exc=exc, countdown=60)
