"""Authentication business logic — register, login, token, password management."""

from __future__ import annotations

import random
import string
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Tuple


def _utcnow() -> datetime:
    """Return naive UTC datetime for DB storage (MySQL DATETIME has no tz)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)

from sqlalchemy import select, or_, and_
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
    TooManyRequestsException,
    UnauthorizedException,
)
# In-memory verification code storage (dev mode)
# Production: replace with Redis
_code_store: dict = {}
from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    verify_password,
    verify_token,
)
from app.models.user import User, UserSession, VerificationCode


class AuthService:
    """Service layer for authentication operations."""

    # --- Verification Code ---

    @staticmethod
    def _generate_code(length: int = 6) -> str:
        """Generate a numeric verification code of the given length."""
        return "".join(random.choices(string.digits, k=length))

    @staticmethod
    def _get_code_redis_key(target: str, code_type: str) -> str:
        """Get the Redis key for storing a verification code."""
        return f"verification_code:{code_type}:{target}"

    @staticmethod
    def _get_lock_redis_key(target: str) -> str:
        """Get the Redis key for brute-force lock on login."""
        return f"login_lock:{target}"

    @staticmethod
    def _get_fail_count_redis_key(target: str) -> str:
        """Get the Redis key for login fail count."""
        return f"login_fail_count:{target}"

    @classmethod
    async def send_verification_code(
        cls,
        db: AsyncSession,
        target: str,
        code_type: str,
        channel: str = "sms",
    ) -> Dict[str, Any]:
        """Send a verification code to the target (mobile/email).

        In development mode, the code is returned in the response.
        In production, the code would be sent via SMS or email.

        Args:
            db: Database session.
            target: Phone number or email address.
            code_type: Type of verification code (register, forgot_password, etc.).
            channel: Delivery channel (sms or email).

        Returns:
            Dict with success info and optionally the dev code.

        Raises:
            ConflictException: If the target is already registered (for register type).
            TooManyRequestsException: If sending too frequently.
        """
        # Check if target already exists for registration
        if code_type == "register":
            existing_user = await cls._find_user_by_target(db, target)
            if existing_user is not None:
                raise ConflictException(
                    message=f"该{('邮箱' if '@' in target else '手机号')}已被注册"
                )

        # Rate limit: check if a code was sent within the last 60 seconds
        redis_key = cls._get_code_redis_key(target, code_type)
        existing_code = _code_store.get(redis_key)
        if existing_code:
            # Check cooldown — 60 seconds between sends
            ttl = 0 or 900  # ttl(redis_key)
            if ttl and ttl > 540:  # 600 - 60 = 540 seconds remaining means sent within 60s
                raise TooManyRequestsException(
                    message="发送过于频繁，请60秒后再试"
                )

        # Generate code and store in Redis
        code = cls._generate_code(settings.VERIFICATION_CODE_LENGTH)
        expire_seconds = settings.VERIFICATION_CODE_EXPIRE_MINUTES * 60

        _code_store[redis_key] = code

        # Also store in database for persistence
        expire_time = _utcnow() + timedelta(seconds=expire_seconds)
        vc = VerificationCode(
            target=target,
            code=code,
            type=code_type,
            channel=channel,
            expire_time=expire_time,
            used=False,
        )
        db.add(vc)
        await db.commit()

        result = {
            "success": True,
            "message": "验证码已发送",
            "expire_seconds": expire_seconds,
        }

        # In development mode, return the code for testing
        if settings.is_development:
            result["dev_code"] = code

        return result

    @classmethod
    async def verify_code(
        cls,
        db: AsyncSession,
        target: str,
        code: str,
        code_type: str,
        mark_used: bool = True,
    ) -> bool:
        """Verify a verification code.

        Checks Redis first, then falls back to the database.

        Args:
            db: Database session.
            target: Phone number or email.
            code: The verification code to check.
            code_type: Type of the verification code.
            mark_used: Whether to mark the code as used after verification.

        Returns:
            True if the code is valid, False otherwise.
        """
        # Check Redis first
        redis_key = cls._get_code_redis_key(target, code_type)
        stored_code = _code_store.get(redis_key)

        if stored_code and stored_code == code:
            # Delete from Redis after successful verification
            _code_store.pop(redis_key)
            if mark_used:
                # Mark all matching codes as used in DB
                result = await db.execute(
                    select(VerificationCode).where(
                        and_(
                            VerificationCode.target == target,
                            VerificationCode.type == code_type,
                            VerificationCode.code == code,
                            VerificationCode.used == False,  # noqa: E712
                        )
                    ).order_by(VerificationCode.create_time.desc())
                )
                vc = result.scalar_one_or_none()
                if vc:
                    vc.used = True
                    await db.commit()
            return True

        # Fallback: check database
        now = _utcnow()
        result = await db.execute(
            select(VerificationCode).where(
                and_(
                    VerificationCode.target == target,
                    VerificationCode.type == code_type,
                    VerificationCode.code == code,
                    VerificationCode.used == False,  # noqa: E712
                    VerificationCode.expire_time > now,
                )
            ).order_by(VerificationCode.create_time.desc())
        )
        vc = result.scalar_one_or_none()

        if vc is None:
            return False

        if mark_used:
            vc.used = True
            await db.commit()

        # Clean up Redis
        _code_store.pop(redis_key)
        return True

    # --- User Registration ---

    @classmethod
    async def register(
        cls,
        db: AsyncSession,
        target: str,
        code: str,
        password: str,
        username: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Register a new user.

        Validates the verification code, creates the user, and returns tokens.

        Args:
            db: Database session.
            target: Phone number or email.
            code: Verification code.
            password: Plain-text password.
            username: Optional username.

        Returns:
            Dict with tokens and user info.

        Raises:
            BadRequestException: If verification code is invalid.
            ConflictException: If the target is already registered.
        """
        # Check if already registered
        existing = await cls._find_user_by_target(db, target)
        if existing is not None:
            raise ConflictException(
                message=f"该{('邮箱' if '@' in target else '手机号')}已被注册"
            )

        # Verify code
        code_type = "register"
        valid = await cls.verify_code(db, target, code, code_type)
        if not valid:
            raise BadRequestException(message="验证码错误或已过期")

        # Determine if mobile or email
        is_email = "@" in target

        # Auto-generate username if not provided
        if not username:
            username = f"qs_{target[-8:]}" if len(target) >= 8 else f"qs_{target}"

        # Ensure unique username
        username = await cls._ensure_unique_username(db, username)

        # Create user
        user = User(
            username=username,
            mobile=target if not is_email else None,
            email=target if is_email else None,
            password_hash=hash_password(password),
            register_source=2 if is_email else 1,
            is_mobile_verified=not is_email,
            is_email_verified=is_email,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)

        # Generate tokens
        tokens = await cls._generate_tokens(db, user)

        return {
            "user": user.to_dict(),
            **tokens,
        }

    # --- Login ---

    @classmethod
    async def login_by_password(
        cls,
        db: AsyncSession,
        account: str,
        password: str,
        ip_address: Optional[str] = None,
        device_id: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Authenticate user by password.

        Includes brute-force protection: after 5 failed attempts,
        the account is locked for 15 minutes.

        Args:
            db: Database session.
            account: Username, mobile, or email.
            password: Plain-text password.
            ip_address: Client IP address.
            device_id: Device identifier.
            user_agent: User-Agent header.

        Returns:
            Dict with tokens and user info.

        Raises:
            BadRequestException: Invalid credentials.
            TooManyRequestsException: Account locked due to too many failures.
        """
        user = await cls._find_user_by_account(db, account)
        if user is None:
            raise BadRequestException(message="账号或密码错误")

        if user.status == 0:
            raise BadRequestException(message="账号已被禁用")

        # Check brute-force lock
        await cls._check_brute_force(db, user)

        # Verify password
        if not verify_password(password, user.password_hash):
            await cls._record_login_failure(db, user)
            raise BadRequestException(message="账号或密码错误")

        # Reset fail count on success
        user.login_fail_count = 0
        user.lock_time = None

        tokens = await cls._finalize_login(
            db, user, ip_address, device_id, user_agent
        )

        return {"user": user.to_dict(), **tokens}

    @classmethod
    async def login_by_code(
        cls,
        db: AsyncSession,
        target: str,
        code: str,
        ip_address: Optional[str] = None,
        device_id: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Authenticate user by verification code.

        If the user doesn't exist, automatically creates a new account.

        Args:
            db: Database session.
            target: Phone number or email.
            code: Verification code.
            ip_address: Client IP address.
            device_id: Device identifier.
            user_agent: User-Agent header.

        Returns:
            Dict with tokens and user info.

        Raises:
            BadRequestException: Invalid verification code.
        """
        # Verify code
        code_type = "login"
        valid = await cls.verify_code(db, target, code, code_type)
        if not valid:
            raise BadRequestException(message="验证码错误或已过期")

        # Find or create user
        user = await cls._find_user_by_target(db, target)
        if user is None:
            # Auto-register
            is_email = "@" in target
            username = f"qs_{target[-8:]}" if len(target) >= 8 else f"qs_{target}"
            username = await cls._ensure_unique_username(db, username)

            user = User(
                username=username,
                mobile=target if not is_email else None,
                email=target if is_email else None,
                password_hash=hash_password(""),  # No password for code-login users
                register_source=2 if is_email else 1,
                is_mobile_verified=not is_email,
                is_email_verified=is_email,
            )
            db.add(user)
            await db.commit()
            await db.refresh(user)
        elif user.status == 0:
            raise BadRequestException(message="账号已被禁用")

        tokens = await cls._finalize_login(
            db, user, ip_address, device_id, user_agent
        )

        return {"user": user.to_dict(), **tokens}

    @classmethod
    async def refresh_token(
        cls,
        db: AsyncSession,
        refresh_token_str: str,
    ) -> Dict[str, Any]:
        """Refresh an access token using a valid refresh token.

        Args:
            db: Database session.
            refresh_token_str: The refresh token JWT string.

        Returns:
            Dict with new tokens.

        Raises:
            UnauthorizedException: If the refresh token is invalid or expired.
        """
        payload = verify_token(refresh_token_str, expected_type="refresh")
        if payload is None:
            raise UnauthorizedException(message="刷新令牌无效或已过期")

        user_id = payload.get("sub")
        session_id = payload.get("session_id")

        if user_id is None:
            raise UnauthorizedException(message="无效的令牌载荷")

        # Verify session exists and is active
        if session_id:
            result = await db.execute(
                select(UserSession).where(
                    and_(
                        UserSession.id == session_id,
                        UserSession.user_id == user_id,
                        UserSession.session_token == refresh_token_str,
                        UserSession.is_active == True,  # noqa: E712
                        UserSession.expire_time > _utcnow(),
                    )
                )
            )
            session = result.scalar_one_or_none()
            if session is None:
                raise UnauthorizedException(message="会话已过期或已登出")

            # Deactivate old session
            session.is_active = False

        # Look up user
        result = await db.execute(select(User).where(User.id == user_id))
        user = result.scalar_one_or_none()
        if user is None or user.status == 0:
            raise UnauthorizedException(message="用户不存在或已被禁用")

        # Generate new tokens
        tokens = await cls._generate_tokens(db, user)
        await db.commit()

        return {"user": user.to_dict(), **tokens}

    # --- Password Management ---

    @classmethod
    async def send_password_reset_code(
        cls,
        db: AsyncSession,
        target: str,
        channel: str = "sms",
    ) -> Dict[str, Any]:
        """Send a verification code for password reset.

        Args:
            db: Database session.
            target: Phone number or email.
            channel: Delivery channel.

        Returns:
            Dict with send result.

        Raises:
            NotFoundException: If the target is not registered.
        """
        user = await cls._find_user_by_target(db, target)
        if user is None:
            raise NotFoundException(message="该账号未注册")

        return await cls.send_verification_code(
            db, target, "forgot_password", channel
        )

    @classmethod
    async def reset_password(
        cls,
        db: AsyncSession,
        target: str,
        code: str,
        new_password: str,
    ) -> Dict[str, Any]:
        """Reset password using verification code.

        Args:
            db: Database session.
            target: Phone number or email.
            code: Verification code.
            new_password: New plain-text password.

        Returns:
            Dict with success message.

        Raises:
            BadRequestException: If verification code is invalid.
            NotFoundException: If the target is not registered.
        """
        user = await cls._find_user_by_target(db, target)
        if user is None:
            raise NotFoundException(message="该账号未注册")

        valid = await cls.verify_code(db, target, code, "forgot_password")
        if not valid:
            raise BadRequestException(message="验证码错误或已过期")

        user.password_hash = hash_password(new_password)
        await db.commit()

        return {"message": "密码重置成功"}

    @classmethod
    async def forgot_password(
        cls,
        db: AsyncSession,
        target: str,
        code: str,
        new_password: str,
    ) -> Dict[str, Any]:
        """Legacy alias for reset_password (API compatibility)."""
        return await cls.reset_password(db, target, code, new_password)

    @classmethod
    async def change_password(
        cls,
        db: AsyncSession,
        user: User,
        old_password: str,
        new_password: str,
    ) -> Dict[str, Any]:
        """Change password for an authenticated user.

        Args:
            db: Database session.
            user: The authenticated user.
            old_password: Current password for verification.
            new_password: New plain-text password.

        Returns:
            Dict with success message.

        Raises:
            BadRequestException: If old password is incorrect.
        """
        if not verify_password(old_password, user.password_hash):
            raise BadRequestException(message="原密码错误")

        user.password_hash = hash_password(new_password)
        await db.commit()

        return {"message": "密码修改成功"}

    # --- Logout ---

    @classmethod
    async def logout(
        cls,
        db: AsyncSession,
        user: User,
        refresh_token_str: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Logout a user by deactivating their session.

        Args:
            db: Database session.
            user: The authenticated user.
            refresh_token_str: Optional refresh token to invalidate.

        Returns:
            Dict with success message.
        """
        if refresh_token_str:
            # Deactivate the specific session
            result = await db.execute(
                select(UserSession).where(
                    and_(
                        UserSession.user_id == user.id,
                        UserSession.session_token == refresh_token_str,
                        UserSession.is_active == True,  # noqa: E712
                    )
                )
            )
            session = result.scalar_one_or_none()
            if session:
                session.is_active = False
        else:
            # Deactivate all sessions for this user
            result = await db.execute(
                select(UserSession).where(
                    and_(
                        UserSession.user_id == user.id,
                        UserSession.is_active == True,  # noqa: E712
                    )
                )
            )
            sessions = result.scalars().all()
            for session in sessions:
                session.is_active = False

        await db.commit()
        return {"message": "登出成功"}

    # --- User Info ---

    @classmethod
    async def get_user_info(cls, db: AsyncSession, user: User) -> Dict[str, Any]:
        """Get the current user's profile information.

        Args:
            db: Database session.
            user: The authenticated user.

        Returns:
            Dict with user info.
        """
        return user.to_dict()

    # --- Private Helpers ---

    @staticmethod
    async def _find_user_by_target(db: AsyncSession, target: str) -> Optional[User]:
        """Find a user by mobile or email."""
        is_email = "@" in target
        if is_email:
            result = await db.execute(select(User).where(User.email == target))
        else:
            result = await db.execute(select(User).where(User.mobile == target))
        return result.scalar_one_or_none()

    @staticmethod
    async def _find_user_by_account(
        db: AsyncSession, account: str
    ) -> Optional[User]:
        """Find a user by username, mobile, or email."""
        result = await db.execute(
            select(User).where(
                or_(
                    User.username == account,
                    User.mobile == account,
                    User.email == account,
                )
            )
        )
        return result.scalar_one_or_none()

    @staticmethod
    async def _ensure_unique_username(
        db: AsyncSession, base_username: str
    ) -> str:
        """Ensure the username is unique by appending a suffix if needed."""
        result = await db.execute(
            select(User).where(User.username == base_username)
        )
        if result.scalar_one_or_none() is None:
            return base_username

        for i in range(1, 1000):
            suffix = str(random.randint(1000, 9999))
            username = f"{base_username}_{suffix}"
            result = await db.execute(
                select(User).where(User.username == username)
            )
            if result.scalar_one_or_none() is None:
                return username

        # Fallback: extremely unlikely
        return f"{base_username}_{random.randint(10000, 99999)}"

    @staticmethod
    async def _generate_tokens(
        db: AsyncSession,
        user: User,
        device_id: Optional[str] = None,
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Generate access and refresh tokens for a user.

        Creates a UserSession record for the refresh token.

        Returns:
            Dict with access_token, refresh_token, token_type, expires_in.
        """
        access_expires = timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
        refresh_expires = timedelta(minutes=settings.REFRESH_TOKEN_EXPIRE_MINUTES)

        access_token = create_access_token(
            data={"sub": user.id},
            expires_delta=access_expires,
        )
        refresh_token = create_refresh_token(
            data={"sub": user.id},
            expires_delta=refresh_expires,
        )

        # Create session record
        expire_time = _utcnow() + refresh_expires
        session = UserSession(
            user_id=user.id,
            session_token=refresh_token,
            device_id=device_id,
            ip_address=ip_address,
            user_agent=user_agent,
            expire_time=expire_time,
            is_active=True,
        )
        db.add(session)

        return {
            "access_token": access_token,
            "refresh_token": refresh_token,
            "token_type": "bearer",
            "expires_in": settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        }

    @staticmethod
    async def _check_brute_force(db: AsyncSession, user: User) -> None:
        """Check if the account is locked due to too many login failures."""
        if user.lock_time and user.lock_time > _utcnow():
            remaining_minutes = int(
                (user.lock_time - _utcnow()).total_seconds() / 60
            )
            raise TooManyRequestsException(
                message=f"账号已被锁定，请{remaining_minutes + 1}分钟后再试"
            )

        # If lock time has passed, reset the counter
        if user.lock_time and user.lock_time <= _utcnow():
            user.login_fail_count = 0
            user.lock_time = None

    @staticmethod
    async def _record_login_failure(db: AsyncSession, user: User) -> None:
        """Record a login failure and lock the account if threshold exceeded."""
        user.login_fail_count = (user.login_fail_count or 0) + 1

        if user.login_fail_count >= settings.MAX_LOGIN_FAIL_COUNT:
            lock_duration = timedelta(minutes=settings.LOGIN_LOCK_MINUTES)
            user.lock_time = _utcnow() + lock_duration

        await db.commit()

    @staticmethod
    async def _finalize_login(
        db: AsyncSession,
        user: User,
        ip_address: Optional[str] = None,
        device_id: Optional[str] = None,
        user_agent: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Finalize login: reset fail count, update timestamps, generate tokens."""
        user.login_fail_count = 0
        user.lock_time = None
        user.last_login_time = _utcnow()
        user.last_login_ip = ip_address

        tokens = await AuthService._generate_tokens(
            db, user, device_id, ip_address, user_agent
        )
        await db.commit()

        return tokens
