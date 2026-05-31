"""Tests for the authentication module — register, login, token, password flows."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any, AsyncGenerator, Dict
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine

from app.core.database import Base, get_db
from app.core.dependencies import get_current_user
from app.core.security import create_access_token, hash_password
from app.main import app
from app.models.user import User, UserSession, VerificationCode

# --- Test Database Setup ---

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

test_engine = create_async_engine(TEST_DATABASE_URL, echo=False)
TestSessionLocal = async_sessionmaker(
    bind=test_engine,
    class_=AsyncSession,
    expire_on_commit=False,
)


@pytest.fixture(autouse=True)
async def setup_database():
    """Create tables before each test and drop them after."""
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)


async def override_get_db() -> AsyncGenerator[AsyncSession, None]:
    """Override the get_db dependency to use the test database."""
    async with TestSessionLocal() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture
async def client() -> AsyncGenerator[AsyncClient, None]:
    """Create an async test client."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac


@pytest.fixture
async def test_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide a test database session."""
    async with TestSessionLocal() as session:
        yield session


@pytest.fixture
async def test_user(test_db: AsyncSession) -> User:
    """Create a test user with known credentials."""
    user = User(
        username="testuser",
        mobile="13800138000",
        email="test@example.com",
        password_hash=hash_password("TestPass123"),
        status=1,
        register_source=1,
        is_mobile_verified=True,
    )
    test_db.add(user)
    await test_db.commit()
    await test_db.refresh(user)
    return user


@pytest.fixture
async def auth_headers(test_user: User) -> Dict[str, str]:
    """Create valid Authorization headers for the test user."""
    token = create_access_token(data={"sub": test_user.id})
    return {"Authorization": f"Bearer {token}"}


# --- Mock Redis ---


@pytest.fixture(autouse=True)
def mock_redis():
    """Mock Redis for all tests."""
    with patch("app.services.auth_service.redis_client") as mock:
        mock.get = AsyncMock(return_value=None)
        mock.setex = AsyncMock(return_value=None)
        mock.delete = AsyncMock(return_value=None)
        mock.client.ttl = AsyncMock(return_value=600)
        yield mock


# ===================== Tests =====================


class TestHealthCheck:
    """Test basic app health."""

    async def test_health_endpoint(self, client: AsyncClient):
        """GET /health should return healthy status."""
        response = await client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["service"] == "quanshui-backend"


class TestRegister:
    """Test registration flow."""

    async def test_register_success(self, client: AsyncClient, mock_redis, test_db: AsyncSession):
        """Successful registration should return tokens and user info."""
        # Mock Redis to return a valid verification code
        mock_redis.get = AsyncMock(return_value="123456")

        payload = {
            "target": "13900139000",
            "code": "123456",
            "password": "NewPass123",
            "username": "newuser",
        }
        response = await client.post("/api/auth/register", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert "access_token" in data["data"]
        assert "refresh_token" in data["data"]
        assert data["data"]["user"]["mobile"] == "13900139000"

    async def test_register_invalid_code(self, client: AsyncClient, mock_redis):
        """Invalid verification code should return 400."""
        mock_redis.get = AsyncMock(return_value="999999")  # Different code

        payload = {
            "target": "13900139001",
            "code": "123456",
            "password": "NewPass123",
        }
        response = await client.post("/api/auth/register", json=payload)
        assert response.status_code == 400
        data = response.json()
        assert data["code"] == 400

    async def test_register_duplicate_target(
        self, client: AsyncClient, test_db: AsyncSession, mock_redis
    ):
        """Registering an already-registered target should return 409."""
        # Create existing user
        user = User(
            mobile="13900139002",
            password_hash=hash_password("TestPass123"),
            register_source=1,
        )
        test_db.add(user)
        await test_db.commit()

        mock_redis.get = AsyncMock(return_value="123456")

        payload = {
            "target": "13900139002",
            "code": "123456",
            "password": "NewPass123",
        }
        response = await client.post("/api/auth/register", json=payload)
        assert response.status_code == 409
        data = response.json()
        assert data["code"] == 409


class TestLogin:
    """Test login flows."""

    async def test_login_password_success(
        self, client: AsyncClient, test_user: User
    ):
        """Valid password login should return tokens."""
        payload = {
            "account": "13800138000",
            "password": "TestPass123",
        }
        response = await client.post("/api/auth/login/password", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert "access_token" in data["data"]
        assert data["data"]["user"]["username"] == "testuser"

    async def test_login_password_wrong(self, client: AsyncClient):
        """Invalid password should return 400."""
        payload = {
            "account": "13800138000",
            "password": "WrongPass123",
        }
        response = await client.post("/api/auth/login/password", json=payload)
        assert response.status_code == 400
        data = response.json()
        assert data["code"] == 400

    async def test_login_password_nonexistent(self, client: AsyncClient):
        """Non-existent account should return 400."""
        payload = {
            "account": "99999999999",
            "password": "TestPass123",
        }
        response = await client.post("/api/auth/login/password", json=payload)
        assert response.status_code == 400

    async def test_login_code_success(
        self, client: AsyncClient, test_user: User, mock_redis
    ):
        """Valid verification code login should return tokens."""
        mock_redis.get = AsyncMock(return_value="654321")

        payload = {
            "target": "13800138000",
            "code": "654321",
        }
        response = await client.post("/api/auth/login/code", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert "access_token" in data["data"]

    async def test_login_code_invalid(self, client: AsyncClient, mock_redis):
        """Invalid verification code should return 400."""
        mock_redis.get = AsyncMock(return_value="111111")

        payload = {
            "target": "13800138000",
            "code": "222222",
        }
        response = await client.post("/api/auth/login/code", json=payload)
        assert response.status_code == 400

    async def test_login_code_auto_register(
        self, client: AsyncClient, mock_redis
    ):
        """Code login with unregistered target should auto-create account."""
        mock_redis.get = AsyncMock(return_value="555555")

        payload = {
            "target": "14000140000",
            "code": "555555",
        }
        response = await client.post("/api/auth/login/code", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert data["data"]["user"]["mobile"] == "14000140000"

    async def test_brute_force_lock(
        self, client: AsyncClient, test_user: User
    ):
        """Multiple failed logins should lock the account."""
        for _ in range(5):
            payload = {
                "account": "13800138000",
                "password": "WrongPass",
            }
            await client.post("/api/auth/login/password", json=payload)

        # 6th attempt should be locked
        payload = {
            "account": "13800138000",
            "password": "TestPass123",  # Correct password
        }
        response = await client.post("/api/auth/login/password", json=payload)
        assert response.status_code == 429
        data = response.json()
        assert data["code"] == 429


class TestTokenRefresh:
    """Test token refresh flow."""

    async def test_refresh_success(
        self, client: AsyncClient, test_user: User, test_db: AsyncSession
    ):
        """Valid refresh token should return new tokens."""
        # Create a session with a refresh token
        refresh_token = create_access_token(
            data={"sub": test_user.id},
            expires_delta=timedelta(days=7),
        )

        session = UserSession(
            user_id=test_user.id,
            session_token=refresh_token,
            expire_time=datetime.now(timezone.utc) + timedelta(days=7),
            is_active=True,
        )
        test_db.add(session)
        await test_db.commit()

        # Login first to get a real refresh token
        payload = {"account": "13800138000", "password": "TestPass123"}
        login_resp = await client.post("/api/auth/login/password", json=payload)
        login_data = login_resp.json()
        refresh_token_str = login_data["data"]["refresh_token"]

        # Refresh token
        refresh_resp = await client.post(
            "/api/auth/login/refresh",
            json={"refresh_token": refresh_token_str},
        )
        assert refresh_resp.status_code == 200
        data = refresh_resp.json()
        assert data["code"] == 0
        assert "access_token" in data["data"]


class TestPasswordManagement:
    """Test password management flows."""

    async def test_reset_password_success(
        self, client: AsyncClient, test_user: User, mock_redis
    ):
        """Valid code + new password should reset the password."""
        mock_redis.get = AsyncMock(return_value="777777")

        payload = {
            "target": "13800138000",
            "code": "777777",
            "new_password": "NewResetPass123",
        }
        response = await client.post("/api/auth/password/reset", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0

    async def test_change_password_success(
        self, client: AsyncClient, test_user: User, auth_headers: Dict[str, str]
    ):
        """Authenticated user with correct old password should change password."""
        payload = {
            "old_password": "TestPass123",
            "new_password": "ChangedPass456",
        }
        response = await client.post(
            "/api/auth/password/change",
            json=payload,
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0

    async def test_change_password_wrong_old(
        self, client: AsyncClient, auth_headers: Dict[str, str]
    ):
        """Wrong old password should return 400."""
        payload = {
            "old_password": "WrongOldPass",
            "new_password": "ChangedPass456",
        }
        response = await client.post(
            "/api/auth/password/change",
            json=payload,
            headers=auth_headers,
        )
        assert response.status_code == 400


class TestUserInfo:
    """Test user info endpoint."""

    async def test_get_me_success(
        self, client: AsyncClient, auth_headers: Dict[str, str]
    ):
        """Authenticated user should get their profile."""
        response = await client.get("/api/auth/me", headers=auth_headers)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0
        assert data["data"]["username"] == "testuser"
        assert data["data"]["mobile"] == "13800138000"

    async def test_get_me_unauthorized(self, client: AsyncClient):
        """Request without token should return 401."""
        response = await client.get("/api/auth/me")
        assert response.status_code == 401
        data = response.json()
        assert data["code"] == 401


class TestLogout:
    """Test logout endpoint."""

    async def test_logout_success(
        self, client: AsyncClient, auth_headers: Dict[str, str]
    ):
        """Authenticated user should be able to logout."""
        response = await client.post(
            "/api/auth/logout",
            json={},
            headers=auth_headers,
        )
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0

    async def test_logout_with_refresh_token(
        self, client: AsyncClient, test_user: User, test_db: AsyncSession
    ):
        """Logout with refresh token should invalidate the session."""
        # Login first
        payload = {"account": "13800138000", "password": "TestPass123"}
        login_resp = await client.post("/api/auth/login/password", json=payload)
        login_data = login_resp.json()
        access_token = login_data["data"]["access_token"]
        refresh_token = login_data["data"]["refresh_token"]

        headers = {"Authorization": f"Bearer {access_token}"}

        response = await client.post(
            "/api/auth/logout",
            json={"refresh_token": refresh_token},
            headers=headers,
        )
        assert response.status_code == 200
        assert response.json()["code"] == 0


class TestVerificationCode:
    """Test verification code endpoints."""

    async def test_send_register_code(
        self, client: AsyncClient, mock_redis
    ):
        """Sending a registration code should succeed."""
        # Mock Redis to simulate no existing code (for rate limit check)
        mock_redis.get = AsyncMock(return_value=None)

        payload = {
            "target": "13900139000",
            "channel": "sms",
        }
        response = await client.post("/api/auth/register/code", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0

    async def test_send_forgot_password_code(
        self, client: AsyncClient, test_user: User, mock_redis
    ):
        """Sending a forgot-password code should succeed for registered users."""
        mock_redis.get = AsyncMock(return_value=None)

        payload = {
            "target": "13800138000",
        }
        response = await client.post("/api/auth/password/forgot/code", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["code"] == 0

    async def test_send_forgot_password_code_unregistered(
        self, client: AsyncClient, mock_redis
    ):
        """Sending forgot-password code for unregistered target should return 404."""
        mock_redis.get = AsyncMock(return_value=None)

        payload = {
            "target": "19900000000",
        }
        response = await client.post("/api/auth/password/forgot/code", json=payload)
        assert response.status_code == 404
        data = response.json()
        assert data["code"] == 404
