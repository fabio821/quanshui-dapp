"""Member/Level API routes — 5 endpoints for checkin, level, ranking."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.exceptions import success_response
from app.models.user import User
from app.services.member_service import MemberService

router = APIRouter()


@router.post("/user/checkin", summary="每日签到")
async def checkin(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Perform a daily checkin.

    Rewards:
    - +5 EXP (base) + streak bonus for consecutive days
    - +100 DROP (模拟豆) base + streak bonus
    - Auto level-up if thresholds reached

    Raises 400 if the user has already checked in today.
    """
    result = await MemberService.checkin(
        db=db, user_id=current_user.id,
    )
    return success_response(data=result, message="签到成功")


@router.get("/user/level", summary="获取等级信息")
async def get_level_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the current user's level, experience, and unlocked benefits."""
    result = await MemberService.get_level_info(
        db=db, user_id=current_user.id,
    )
    return success_response(data=result)


@router.get("/user/exp/logs", summary="经验变动记录")
async def get_exp_logs(
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get paginated experience change logs."""
    result = await MemberService.get_exp_logs(
        db=db, user_id=current_user.id, page=page, size=size,
    )
    return success_response(data=result)


@router.get("/user/ranking/level", summary="等级排行榜")
async def get_level_ranking(
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    db: AsyncSession = Depends(get_db),
):
    """Get the level ranking leaderboard.

    Sorted by level (desc) then total_exp (desc).
    """
    result = await MemberService.get_ranking(
        db=db, page=page, size=size,
    )
    return success_response(data=result)


@router.get("/user/checkin/history", summary="签到历史")
async def get_checkin_history(
    page: int = Query(default=1, ge=1, description="页码"),
    size: int = Query(default=10, ge=1, le=100, description="每页数量"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the checkin history for the current user."""
    result = await MemberService.get_checkin_history(
        db=db, user_id=current_user.id, page=page, size=size,
    )
    return success_response(data=result)
