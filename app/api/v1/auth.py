"""Authentication API routes — 11 endpoints for user auth operations.

All endpoints return the unified response format: {code, message, data}.
"""

from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends, Header, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import success_response
from app.models.user import User
from app.schemas.auth import (
    LoginCodeReq,
    LoginPasswordReq,
    LogoutReq,
    PasswordChangeReq,
    PasswordForgotCodeReq,
    PasswordForgotReq,
    PasswordResetReq,
    RefreshTokenReq,
    RegisterCodeReq,
    RegisterReq,
)
from app.services.auth_service import AuthService

router = APIRouter()


@router.post("/register/code", summary="发送注册验证码")
async def send_register_code(
    req: RegisterCodeReq,
    db: AsyncSession = Depends(get_db),
):
    """Send a verification code for user registration.

    - In development mode, the code is returned in the response as `dev_code`.
    - In production, the code is sent via SMS or email.
    - Rate limited: one code per 60 seconds per target.
    """
    result = await AuthService.send_verification_code(
        db=db,
        target=req.target,
        code_type="register",
        channel=req.channel,
    )
    return success_response(data=result, message="验证码已发送")


@router.post("/register", summary="用户注册")
async def register(
    req: RegisterReq,
    db: AsyncSession = Depends(get_db),
):
    """Register a new user with verification code and password.

    - The verification code must have been obtained via /register/code.
    - If username is not provided, one is auto-generated.
    - Returns access_token, refresh_token, and user info on success.
    """
    result = await AuthService.register(
        db=db,
        target=req.target,
        code=req.code,
        password=req.password,
        username=req.username,
    )
    return success_response(data=result, message="注册成功")


@router.post("/login/password", summary="密码登录")
async def login_by_password(
    req: LoginPasswordReq,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate using username/mobile/email + password.

    - Supports logging in with username, mobile, or email.
    - Includes brute-force protection: locks account after 5 failed attempts.
    - Returns access_token, refresh_token, and user info.
    """
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    result = await AuthService.login_by_password(
        db=db,
        account=req.account,
        password=req.password,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return success_response(data=result, message="登录成功")


@router.post("/login/code", summary="验证码登录")
async def login_by_code(
    req: LoginCodeReq,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Authenticate using mobile/email + verification code.

    - If the account does not exist, it is automatically created.
    - Returns access_token, refresh_token, and user info.
    """
    ip_address = request.client.host if request.client else None
    user_agent = request.headers.get("user-agent")

    result = await AuthService.login_by_code(
        db=db,
        target=req.target,
        code=req.code,
        ip_address=ip_address,
        user_agent=user_agent,
    )
    return success_response(data=result, message="登录成功")


@router.post("/login/refresh", summary="刷新访问令牌")
async def refresh_token(
    req: RefreshTokenReq,
    db: AsyncSession = Depends(get_db),
):
    """Refresh the access token using a valid refresh token.

    - The refresh token must be valid and not expired.
    - Old session is deactivated and a new one is created.
    - Returns new access_token and refresh_token.
    """
    result = await AuthService.refresh_token(
        db=db,
        refresh_token_str=req.refresh_token,
    )
    return success_response(data=result, message="令牌已刷新")


@router.post("/password/forgot/code", summary="发送重置密码验证码")
async def send_password_forgot_code(
    req: PasswordForgotCodeReq,
    db: AsyncSession = Depends(get_db),
):
    """Send a verification code for password reset.

    The target must be a registered mobile or email.
    """
    result = await AuthService.send_password_reset_code(
        db=db,
        target=req.target,
        channel=req.channel,
    )
    return success_response(data=result, message="验证码已发送")


@router.post("/password/forgot", summary="找回密码（旧接口兼容）")
async def forgot_password(
    req: PasswordForgotReq,
    db: AsyncSession = Depends(get_db),
):
    """Reset password using verification code (legacy compatibility endpoint).

    This is maintained for backward compatibility with older clients.
    New clients should use /password/reset instead.
    """
    result = await AuthService.forgot_password(
        db=db,
        target=req.target,
        code=req.code,
        new_password=req.new_password,
    )
    return success_response(data=result, message="密码重置成功")


@router.post("/password/reset", summary="重置密码")
async def reset_password(
    req: PasswordResetReq,
    db: AsyncSession = Depends(get_db),
):
    """Reset password using verification code.

    - Requires a verification code sent via /password/forgot/code.
    - The new password must be at least 6 characters.
    """
    result = await AuthService.reset_password(
        db=db,
        target=req.target,
        code=req.code,
        new_password=req.new_password,
    )
    return success_response(data=result, message="密码重置成功")


@router.post("/password/change", summary="修改密码（需登录）")
async def change_password(
    req: PasswordChangeReq,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Change the password for the currently authenticated user.

    - Requires the old password for verification.
    - The new password must be at least 6 characters.
    """
    result = await AuthService.change_password(
        db=db,
        user=current_user,
        old_password=req.old_password,
        new_password=req.new_password,
    )
    return success_response(data=result, message="密码修改成功")


@router.get("/me", summary="获取当前用户信息")
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the profile information of the currently authenticated user.

    Requires a valid access token in the Authorization header.
    """
    user_info = await AuthService.get_user_info(db=db, user=current_user)
    return success_response(data=user_info)


@router.post("/logout", summary="登出")
async def logout(
    req: Optional[LogoutReq] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Logout the current user and invalidate their session.

    - If a refresh_token is provided, only that session is invalidated.
    - Otherwise, all sessions for this user are invalidated.
    """
    refresh_token_str = req.refresh_token if req else None
    result = await AuthService.logout(
        db=db,
        user=current_user,
        refresh_token_str=refresh_token_str,
    )
    return success_response(data=result, message="登出成功")
