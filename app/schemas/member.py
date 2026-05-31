"""Pydantic models for member/level API request/response schemas."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field


# --- Request Schemas ---


class CheckinResp(BaseModel):
    """Response after a successful checkin."""

    streak: int = Field(..., description="连续签到天数")
    bonus_exp: int = Field(..., description="获得经验值")
    bonus_drop: int = Field(..., description="获得水滴(模拟豆)")
    streak_bonus: int = Field(..., description="连续签到额外加成")
    total_checkins: int = Field(..., description="累计签到次数")


class LevelInfoResp(BaseModel):
    """Response for user level information."""

    user_id: int
    level: int
    level_name: Optional[str] = None
    current_exp: int
    total_exp: int
    next_level_exp: Optional[int] = None
    progress_percent: float = 0.0
    benefits: Optional[List[Dict[str, Any]]] = None


class ExpLogResp(BaseModel):
    """Single exp log entry."""

    id: int
    user_id: int
    amount: int
    source: str
    reference_id: Optional[str] = None
    note: Optional[str] = None
    create_time: Optional[str] = None


class RankingEntryResp(BaseModel):
    """A single entry in the level ranking."""

    user_id: int
    username: Optional[str] = None
    avatar: Optional[str] = None
    level: int
    total_exp: int


class PaginatedRankingResp(BaseModel):
    """Paginated ranking response."""

    items: List[RankingEntryResp]
    total: int
    page: int
    size: int
    total_pages: int


class CheckinHistoryResp(BaseModel):
    """Checkin history entry."""

    id: int
    checkin_date: str
    streak: int
    exp_gained: int
    drop_gained: int
    create_time: Optional[str] = None
