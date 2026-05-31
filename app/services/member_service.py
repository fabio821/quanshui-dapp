"""Member/Level business logic — checkin, exp, level, ranking."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException
from app.models.asset import AssetLog, UserAssets
from app.models.member import ExpLog, LevelBenefit, UserExp
from app.models.user import User
from app.services.asset_service import AssetService


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def _today() -> date:
    return date.today()


class MemberService:
    """Service layer for member/level operations."""

    CHECKIN_BASE_EXP = 5
    CHECKIN_BASE_DROP = 100
    STREAK_THRESHOLD = 3  # Streak bonus kicks in after 3 consecutive days
    STREAK_BONUS_EXP_MULTIPLIER = 1.5  # 50% bonus exp per streak day beyond threshold
    STREAK_BONUS_DROP_PER_DAY = 10  # Extra 10 DROP per streak day

    # Level thresholds (cumulative exp required)
    LEVEL_THRESHOLDS = [
        (1, 0, 99),
        (2, 100, 299),
        (3, 300, 699),
        (4, 700, 1499),
        (5, 1500, 2999),
        (6, 3000, 0),  # 0 = unlimited
    ]

    # ── Checkin ─────────────────────────────────────────────────────

    @staticmethod
    async def checkin(
        db: AsyncSession, user_id: int
    ) -> Dict[str, Any]:
        """Perform a daily checkin for the user.

        Rewards:
        - Base: 5 EXP + 100 DROP
        - Streak bonus (≥3 consecutive days): extra EXP + extra DROP per streak day
        - Auto-level-up if exp thresholds are reached

        Args:
            db: Database session.
            user_id: The target user.

        Returns:
            Dict with checkin result details.

        Raises:
            BadRequestException: If already checked in today.
        """
        user_exp = await MemberService._ensure_user_exp(db, user_id)

        # Check if already checked in today
        today = _today()
        if user_exp.last_checkin_date == today:
            raise BadRequestException(message="今日已签到")

        # Calculate streak
        yesterday = date.fromordinal(today.toordinal() - 1)
        if user_exp.last_checkin_date == yesterday:
            user_exp.checkin_streak += 1
        else:
            user_exp.checkin_streak = 1

        user_exp.total_checkins = (user_exp.total_checkins or 0) + 1
        user_exp.last_checkin_date = today

        # Calculate rewards
        base_exp = MemberService.CHECKIN_BASE_EXP
        base_drop = MemberService.CHECKIN_BASE_DROP

        streak_bonus_exp = 0
        streak_bonus_drop = 0

        if user_exp.checkin_streak >= MemberService.STREAK_THRESHOLD:
            streak_days = user_exp.checkin_streak - (MemberService.STREAK_THRESHOLD - 1)
            streak_bonus_exp = int(base_exp * (MemberService.STREAK_BONUS_EXP_MULTIPLIER - 1) * streak_days)
            streak_bonus_drop = MemberService.STREAK_BONUS_DROP_PER_DAY * streak_days

        total_exp = base_exp + streak_bonus_exp
        total_drop = base_drop + streak_bonus_drop

        # All operations are atomic
        async with db.begin():
            # Add EXP
            await MemberService._add_exp_raw(
                db, user_id, total_exp, source="checkin",
                note=f"签到{user_exp.checkin_streak}天 +{base_exp}EXP"
                      f"{f' (连签加成+{streak_bonus_exp}EXP)' if streak_bonus_exp else ''}",
            )

            # Add DROP (via AssetService)
            await AssetService._add_asset(
                db, user_id, "drop", Decimal(str(total_drop)),
                operation_type="checkin_reward",
                note=f"签到获得 {total_drop} DROP",
            )

            # Auto-level-up
            new_level = await MemberService._check_level_up(db, user_id)

        return {
            "streak": user_exp.checkin_streak,
            "bonus_exp": total_exp,
            "bonus_drop": total_drop,
            "streak_bonus": streak_bonus_exp + streak_bonus_drop,
            "total_checkins": user_exp.total_checkins,
            "new_level": new_level,
        }

    # ── Experience Management ────────────────────────────────────────

    @staticmethod
    async def add_exp(
        db: AsyncSession,
        user_id: int,
        amount: int,
        source: str,
        reference_id: Optional[str] = None,
        note: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Add experience points to a user.

        Automatically checks for level-up after adding exp.

        Args:
            db: Database session.
            user_id: The target user.
            amount: Positive exp amount.
            source: Exp source label.
            reference_id: Optional reference.
            note: Optional note.

        Returns:
            Dict with updated exp info.
        """
        async with db.begin():
            await MemberService._add_exp_raw(
                db, user_id, amount, source, reference_id, note,
            )
            new_level = await MemberService._check_level_up(db, user_id)

        user_exp = await MemberService._ensure_user_exp(db, user_id)
        return {
            "user_id": user_id,
            "level": user_exp.level,
            "current_exp": user_exp.current_exp,
            "total_exp": user_exp.total_exp,
            "new_level": new_level,
        }

    # ── Level Info ──────────────────────────────────────────────────

    @staticmethod
    async def get_level_info(
        db: AsyncSession, user_id: int
    ) -> Dict[str, Any]:
        """Get the user's level, exp, and benefits info."""
        user_exp = await MemberService._ensure_user_exp(db, user_id)

        # Get level benefit info
        result = await db.execute(
            select(LevelBenefit).where(LevelBenefit.level == user_exp.level)
        )
        level_def = result.scalar_one_or_none()

        # Get next level info
        result = await db.execute(
            select(LevelBenefit).where(
                LevelBenefit.level == user_exp.level + 1
            )
        )
        next_level = result.scalar_one_or_none()

        # Calculate progress
        if level_def:
            level_range = level_def.max_exp - level_def.min_exp if level_def.max_exp > 0 else 1
            progress = (
                (user_exp.current_exp - level_def.min_exp) / level_range * 100
                if level_range > 0 else 100.0
            )
        else:
            progress = 100.0

        return {
            "user_id": user_id,
            "level": user_exp.level,
            "level_name": level_def.level_name if level_def else None,
            "current_exp": user_exp.current_exp,
            "total_exp": user_exp.total_exp,
            "next_level_exp": next_level.min_exp if next_level else None,
            "progress_percent": round(min(progress, 100.0), 1),
            "benefits": json.loads(level_def.benefits) if level_def and level_def.benefits else [],
        }

    # ── Ranking ─────────────────────────────────────────────────────

    @staticmethod
    async def get_ranking(
        db: AsyncSession,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get the level ranking leaderboard.

        Users are ranked by level (desc), then total_exp (desc).

        Args:
            db: Database session.
            page: Page number.
            size: Items per page.

        Returns:
            Dict with paginated ranking entries.
        """
        # Count total
        count_query = select(func.count(UserExp.id))
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        # Query ranking
        query = (
            select(
                UserExp.user_id,
                UserExp.level,
                UserExp.total_exp,
                User.username,
                User.avatar,
            )
            .join(User, UserExp.user_id == User.id)
            .order_by(
                UserExp.level.desc(),
                UserExp.total_exp.desc(),
            )
            .offset((page - 1) * size)
            .limit(size)
        )

        result = await db.execute(query)
        rows = result.all()

        return {
            "items": [
                {
                    "user_id": row.user_id,
                    "username": row.username,
                    "avatar": row.avatar,
                    "level": row.level,
                    "total_exp": row.total_exp,
                }
                for row in rows
            ],
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }

    # ── Exp Logs ─────────────────────────────────────────────────────

    @staticmethod
    async def get_exp_logs(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get paginated exp change logs."""
        query = (
            select(ExpLog)
            .where(ExpLog.user_id == user_id)
            .order_by(desc(ExpLog.create_time))
            .offset((page - 1) * size)
            .limit(size)
        )
        count_query = select(func.count(ExpLog.id)).where(
            ExpLog.user_id == user_id
        )

        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        result = await db.execute(query)
        logs = result.scalars().all()

        return {
            "items": [
                {
                    "id": log.id,
                    "user_id": log.user_id,
                    "amount": log.amount,
                    "source": log.source,
                    "reference_id": log.reference_id,
                    "note": log.note,
                    "create_time": (
                        log.create_time.isoformat()
                        if log.create_time else None
                    ),
                }
                for log in logs
            ],
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }

    # ── Checkin History ─────────────────────────────────────────────

    @staticmethod
    async def get_checkin_history(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get checkin history from exp logs."""
        query = (
            select(ExpLog)
            .where(
                and_(
                    ExpLog.user_id == user_id,
                    ExpLog.source == "checkin",
                )
            )
            .order_by(desc(ExpLog.create_time))
            .offset((page - 1) * size)
            .limit(size)
        )
        count_query = select(func.count(ExpLog.id)).where(
            and_(
                ExpLog.user_id == user_id,
                ExpLog.source == "checkin",
            )
        )

        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        result = await db.execute(query)
        logs = result.scalars().all()

        return {
            "items": [
                {
                    "id": log.id,
                    "amount": log.amount,
                    "source": log.source,
                    "note": log.note,
                    "create_time": (
                        log.create_time.isoformat()
                        if log.create_time else None
                    ),
                }
                for log in logs
            ],
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }

    # ── Private Helpers ─────────────────────────────────────────────

    @staticmethod
    async def _ensure_user_exp(db: AsyncSession, user_id: int) -> UserExp:
        """Get or create a UserExp record."""
        result = await db.execute(
            select(UserExp).where(UserExp.user_id == user_id)
        )
        user_exp = result.scalar_one_or_none()
        if user_exp is not None:
            return user_exp

        user_exp = UserExp(user_id=user_id)
        db.add(user_exp)
        await db.flush()
        return user_exp

    @staticmethod
    async def _add_exp_raw(
        db: AsyncSession,
        user_id: int,
        amount: int,
        source: str,
        reference_id: Optional[str] = None,
        note: Optional[str] = None,
    ) -> UserExp:
        """Add exp to user (no transaction boundary — caller manages it)."""
        user_exp = await MemberService._ensure_user_exp(db, user_id)
        user_exp.current_exp += amount
        user_exp.total_exp += amount

        log = ExpLog(
            user_id=user_id,
            amount=amount,
            source=source,
            reference_id=reference_id,
            note=note,
        )
        db.add(log)
        return user_exp

    @staticmethod
    async def _check_level_up(db: AsyncSession, user_id: int) -> Optional[int]:
        """Check if the user qualifies for a level-up.

        Must be called within an active transaction.

        Returns:
            The new level number if leveled up, None otherwise.
        """
        user_exp = await MemberService._ensure_user_exp(db, user_id)
        old_level = user_exp.level

        # Find the highest level the user qualifies for
        levels = await db.execute(
            select(LevelBenefit).order_by(LevelBenefit.level.desc())
        )
        all_levels = levels.scalars().all()

        new_level = old_level
        for level_def in all_levels:
            if user_exp.total_exp >= level_def.min_exp:
                if level_def.max_exp == 0 or user_exp.total_exp <= level_def.max_exp:
                    new_level = level_def.level
                    break

        if new_level != old_level:
            user_exp.level = new_level
            # Reset current_exp relative to new level's min
            level_def = next(
                (l for l in all_levels if l.level == new_level), None
            )
            if level_def:
                user_exp.current_exp = user_exp.total_exp - level_def.min_exp
            return new_level

        return None
