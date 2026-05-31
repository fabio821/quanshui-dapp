"""Pydantic models for authentication API request/response schemas."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# --- Request Schemas ---


class RegisterCodeReq(BaseModel):
    """Request schema for sending a registration verification code."""

    target: str = Field(
        ..., description="手机号或邮箱",
        min_length=5, max_length=100,
    )
    channel: str = Field(
        default="sms", description="发送渠道: sms/email",
    )

    @field_validator("target")
    @classmethod
    def validate_target(cls, v: str) -> str:
        v = v.strip()
        if "@" in v:
            # Basic email validation
            if "." not in v.split("@")[1]:
                raise ValueError("Invalid email format")
        else:
            # Chinese mobile: 11 digits starting with 1
            if not v.isdigit() or len(v) < 5 or len(v) > 20:
                raise ValueError("Invalid mobile number format")
        return v


class RegisterReq(BaseModel):
    """Request schema for user registration."""

    target: str = Field(
        ..., description="手机号或邮箱",
        min_length=5, max_length=100,
    )
    code: str = Field(
        ..., description="验证码",
        min_length=4, max_length=10,
    )
    password: str = Field(
        ..., description="密码",
        min_length=6, max_length=50,
    )
    username: Optional[str] = Field(
        default=None, description="用户名（可选）",
        min_length=2, max_length=50,
    )

    @field_validator("target")
    @classmethod
    def validate_target(cls, v: str) -> str:
        return v.strip()

    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        if len(v) > 50:
            raise ValueError("Password must not exceed 50 characters")
        return v


class LoginPasswordReq(BaseModel):
    """Request schema for password-based login."""

    account: str = Field(
        ..., description="账号（手机号/邮箱/用户名）",
        min_length=1, max_length=100,
    )
    password: str = Field(
        ..., description="密码",
        min_length=1, max_length=50,
    )


class LoginCodeReq(BaseModel):
    """Request schema for verification code login."""

    target: str = Field(
        ..., description="手机号或邮箱",
        min_length=5, max_length=100,
    )
    code: str = Field(
        ..., description="验证码",
        min_length=4, max_length=10,
    )

    @field_validator("target")
    @classmethod
    def validate_target(cls, v: str) -> str:
        return v.strip()


class RefreshTokenReq(BaseModel):
    """Request schema for refreshing an access token."""

    refresh_token: str = Field(..., description="刷新令牌")


class PasswordForgotCodeReq(BaseModel):
    """Request schema for sending a password-reset verification code."""

    target: str = Field(
        ..., description="手机号或邮箱",
        min_length=5, max_length=100,
    )
    channel: str = Field(
        default="sms", description="发送渠道: sms/email",
    )

    @field_validator("target")
    @classmethod
    def validate_target(cls, v: str) -> str:
        return v.strip()


class PasswordForgotReq(BaseModel):
    """Request schema for forgot password (legacy compatibility)."""

    target: str = Field(
        ..., description="手机号或邮箱",
        min_length=5, max_length=100,
    )
    code: str = Field(
        ..., description="验证码",
        min_length=4, max_length=10,
    )
    new_password: str = Field(
        ..., description="新密码",
        min_length=6, max_length=50,
    )

    @field_validator("target")
    @classmethod
    def validate_target(cls, v: str) -> str:
        return v.strip()

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        if len(v) > 50:
            raise ValueError("Password must not exceed 50 characters")
        return v


class PasswordResetReq(BaseModel):
    """Request schema for resetting password with verification code."""

    target: str = Field(
        ..., description="手机号或邮箱",
        min_length=5, max_length=100,
    )
    code: str = Field(
        ..., description="验证码",
        min_length=4, max_length=10,
    )
    new_password: str = Field(
        ..., description="新密码",
        min_length=6, max_length=50,
    )

    @field_validator("target")
    @classmethod
    def validate_target(cls, v: str) -> str:
        return v.strip()

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        if len(v) > 50:
            raise ValueError("Password must not exceed 50 characters")
        return v


class PasswordChangeReq(BaseModel):
    """Request schema for changing password (authenticated user)."""

    old_password: str = Field(
        ..., description="旧密码",
        min_length=1, max_length=50,
    )
    new_password: str = Field(
        ..., description="新密码",
        min_length=6, max_length=50,
    )

    @field_validator("new_password")
    @classmethod
    def validate_new_password(cls, v: str) -> str:
        if len(v) < 6:
            raise ValueError("Password must be at least 6 characters")
        if len(v) > 50:
            raise ValueError("Password must not exceed 50 characters")
        return v


class LogoutReq(BaseModel):
    """Request schema for logout."""

    refresh_token: Optional[str] = Field(
        default=None, description="刷新令牌（可选，提供后将同时使refresh token失效）"
    )


# --- Response Schemas ---


class TokenResp(BaseModel):
    """Response schema for token-based authentication."""

    access_token: str = Field(..., description="JWT访问令牌")
    refresh_token: str = Field(..., description="JWT刷新令牌")
    token_type: str = Field(default="bearer", description="令牌类型")
    expires_in: int = Field(..., description="过期时间（秒）")


class UserInfoResp(BaseModel):
    """Response schema for user information."""

    id: int
    username: Optional[str] = None
    mobile: Optional[str] = None
    email: Optional[str] = None
    avatar: Optional[str] = None
    level: int = 1
    status: int = 1
    register_source: int = 1
    is_mobile_verified: bool = False
    is_email_verified: bool = False
    last_login_time: Optional[str] = None
    last_login_ip: Optional[str] = None
    create_time: Optional[str] = None


class VerificationCodeResp(BaseModel):
    """Response schema for verification code sending result."""

    success: bool = Field(..., description="是否发送成功")
    message: str = Field(default="验证码已发送", description="提示信息")
    expire_seconds: int = Field(default=600, description="过期时间（秒）")
    dev_code: Optional[str] = Field(
        default=None, description="开发环境验证码（仅开发模式返回）"
    )


class ApiResponse(BaseModel):
    """Generic API response wrapper."""

    code: int = Field(default=0, description="状态码: 0=成功, 其他=错误")
    message: str = Field(default="success", description="提示信息")
    data: Any = Field(default=None, description="响应数据")
