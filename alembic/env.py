"""Alembic environment configuration for async SQLAlchemy migrations."""

from __future__ import annotations

import asyncio
import os
import sys
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.ext.asyncio import async_engine_from_config

# Add project root to Python path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# Alembic Config object
config = context.config

# Set up logging
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Import all models so Alembic can detect them
from app.core.database import Base  # noqa: E402
from app.models.user import User, VerificationCode, UserSession  # noqa: E402, F401
from app.models.asset import UserAssets, AssetLog  # noqa: E402, F401
from app.models.member import UserExp, ExpLog, LevelBenefit  # noqa: E402, F401
from app.models.game import GameIssue, GameBet  # noqa: E402, F401
from app.models.payment import PaymentOrder  # noqa: E402, F401
from app.models.meituan import MeituanOrder  # noqa: E402, F401
from app.models.mall import Category, Product, CartItem, MallOrder, OrderItem  # noqa: E402, F401
from app.models.notification import Notification, NotificationTemplate  # noqa: E402, F401
from app.models.dividend import DividendSnapshot, UserDividendSnapshot  # noqa: E402, F401
from app.models.admin import AdminUser, AdminOperationLog, Banner, Announcement  # noqa: E402, F401

target_metadata = Base.metadata


def get_url() -> str:
    """Get database URL from environment or config."""
    from app.core.config import settings
    return settings.DATABASE_URL


def run_migrations_offline() -> None:
    """Run migrations in 'offline' mode.

    Configures the context with just a URL and not an Engine,
    though an Engine is acceptable here as well. By skipping
    the Engine creation we don't even need a DBAPI to be available.
    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection):
    """Run migrations with the given connection."""
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()


async def run_async_migrations() -> None:
    """Run migrations in 'online' mode with an async engine."""
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_url()

    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)

    await connectable.dispose()


def run_migrations_online() -> None:
    """Run migrations in 'online' mode."""
    asyncio.run(run_async_migrations())


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
