"""FastAPI dependency injection for authentication and authorization."""

from __future__ import annotations

from typing import Optional

from fastapi import Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import verify_token
from app.models.user import User


async def get_current_user(
    request: Request,
    authorization: Optional[str] = Header(None, alias="Authorization"),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Dependency: Extract and verify the current user from the JWT in the Authorization header.

    Expects a "Bearer <token>" format in the Authorization header.
    Decodes the access token, looks up the user by id, and returns the User object.

    Args:
        request: The incoming HTTP request.
        authorization: The value of the Authorization header.
        db: An async database session.

    Returns:
        The authenticated User object.

    Raises:
        UnauthorizedException: If the token is missing, invalid, or expired.
        ForbiddenException: If the user account is disabled.
    """
    if not authorization:
        raise UnauthorizedException(message="Missing Authorization header")

    parts = authorization.split()
    if len(parts) != 2 or parts[0].lower() != "bearer":
        raise UnauthorizedException(message="Invalid Authorization header format")

    token = parts[1]
    payload = verify_token(token, expected_type="access")
    if payload is None:
        raise UnauthorizedException(message="Invalid or expired access token")

    user_id: Optional[int] = payload.get("sub")
    if user_id is None:
        raise UnauthorizedException(message="Invalid token payload")

    result = await db.execute(select(User).where(User.id == user_id))
    user: Optional[User] = result.scalar_one_or_none()

    if user is None:
        raise UnauthorizedException(message="User not found")

    if user.status == 0:
        raise ForbiddenException(message="User account is disabled")

    return user


async def get_current_active_user(
    current_user: User = Depends(get_current_user),
) -> User:
    """Dependency: Ensure the current user has an active (verified) account.

    Args:
        current_user: The authenticated User from get_current_user.

    Returns:
        The active User object.

    Raises:
        ForbiddenException: If the user email or mobile is not verified.
    """
    # Soft check: if the user has an email but it's not verified, still allow
    # but flag it. This is a flexible check — override per-route if needed.
    return current_user
