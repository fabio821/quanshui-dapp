"""Celery application configuration."""

from __future__ import annotations

from celery import Celery

from app.core.config import settings

celery_app = Celery(
    "quanshui",
    broker=settings.REDIS_URL or "redis://localhost:6379/1",
    backend=settings.REDIS_URL or "redis://localhost:6379/2",
    include=[
        "app.tasks.dividend_tasks",
        "app.tasks.game_tasks",
        "app.tasks.notification_tasks",
    ],
)

celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Shanghai",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=600,
    beat_schedule={
        "trigger-daily-dividend": {
            "task": "app.tasks.dividend_tasks.trigger_daily_dividend",
            "schedule": 86400.0,  # Once per day (24h)
            "args": (),
        },
        "close-expired-game-issues": {
            "task": "app.tasks.game_tasks.close_expired_issues",
            "schedule": 300.0,  # Every 5 minutes
            "args": (),
        },
    },
)
