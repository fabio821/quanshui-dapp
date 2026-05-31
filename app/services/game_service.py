"""Game betting business logic — place bets, settle issues, query."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, desc, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.asset import AssetLog, UserAssets
from app.models.game import GameBet, GameIssue
from app.models.user import User
from app.services.asset_service import AssetService


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class GameService:
    """Service layer for game betting operations.

    Supports three game types:
    - btc: BTC price direction prediction (up/down)
    - football: Football match result prediction
    - futures: Futures price direction prediction
    """

    # Fee structure
    PLATFORM_FEE_RATE = Decimal("0.03")  # 3% total fee
    USER_POOL_RATE = Decimal("0.91")     # 91% to winning users
    OPERATOR_RATE = Decimal("0.02")      # 2% to operator
    COMMUNITY_RATE = Decimal("0.02")     # 2% to community pool
    INVITER_RATE = Decimal("0.02")       # 2% to inviter
    TEAM_RATE = Decimal("0.03")          # 3% to team treasury

    VALID_GAME_TYPES = ("btc", "football", "futures")

    # ── Place Bet ───────────────────────────────────────────────────

    @staticmethod
    async def place_bet(
        db: AsyncSession,
        user_id: int,
        game_type: str,
        issue_id: int,
        option: str,
        amount: Decimal,
    ) -> Dict[str, Any]:
        """Place a bet on a game issue.

        Flow:
        1. Validate game type
        2. Validate issue exists and is open
        3. Validate option is valid for this issue
        4. Check user has sufficient game_balance
        5. Deduct game_balance and record bet (atomic)
        6. Update issue total_bet_amount

        Args:
            db: Database session.
            user_id: The betting user.
            game_type: btc/football/futures.
            issue_id: Target issue ID.
            option: Selected betting option.
            amount: Bet amount in game coins.

        Returns:
            Dict with bet result details.

        Raises:
            BadRequestException: Invalid game type, issue closed, insufficient balance.
            NotFoundException: Issue not found.
        """
        # Validate game type
        if game_type not in GameService.VALID_GAME_TYPES:
            raise BadRequestException(message=f"无效的游戏类型: {game_type}")

        # Validate issue
        result = await db.execute(
            select(GameIssue).where(GameIssue.id == issue_id)
        )
        issue = result.scalar_one_or_none()
        if issue is None:
            raise NotFoundException(message="期号不存在")

        if issue.status != "open":
            raise BadRequestException(message="该期已截止投注")

        if issue.game_type != game_type:
            raise BadRequestException(message="期号游戏类型不匹配")

        # Validate option
        if issue.options:
            import json
            valid_options = json.loads(issue.options)
            if option not in valid_options:
                raise BadRequestException(
                    message=f"无效的投注选项: {option}，有效选项: {', '.join(valid_options)}"
                )

        # Check close time
        now = _utcnow()
        if issue.close_time and now > issue.close_time:
            issue.status = "closed"
            await db.flush()
            raise BadRequestException(message="该期已截止投注")

        # Calculate odds (simple: equal odds for all options)
        odds = GameService._calculate_odds(issue, option)

        # Execute bet atomically
        async with db.begin():
            # Deduct game coins via AssetService
            await AssetService._sub_asset(
                db, user_id, "game", amount,
                operation_type="game_bet",
                reference_id=str(issue_id),
                note=f"{game_type}投注 {option} {amount}游戏币 赔率{odds}",
            )

            # Create bet record
            bet = GameBet(
                user_id=user_id,
                game_type=game_type,
                issue_id=issue_id,
                option=option,
                bet_amount=amount,
                odds=odds,
                status="pending",
            )
            db.add(bet)
            await db.flush()

            # Update issue total
            issue.total_bet_amount = (issue.total_bet_amount or Decimal("0")) + amount

        # Get updated assets
        assets = await AssetService.get_assets(db, user_id)

        return {
            "bet_id": bet.id,
            "game_type": game_type,
            "issue_number": issue.issue_number,
            "option": option,
            "bet_amount": float(amount),
            "odds": float(odds),
            "balance_after": float(assets.game_balance),
            "message": "投注成功",
        }

    # ── Settle Issue ────────────────────────────────────────────────

    @staticmethod
    async def settle_issue(
        db: AsyncSession,
        game_type: str,
        issue_id: int,
        result: str,
    ) -> Dict[str, Any]:
        """Settle a game issue — determine winners and distribute pool.

        Distribution (after 3% platform fee):
        - 91% → Winning users (proportional to bet amount)
        - 2% → Operator
        - 2% → Community pool
        - 2% → Inviter rewards
        - 3% → Team treasury

        Args:
            db: Database session.
            game_type: Game type for validation.
            issue_id: The issue to settle.
            result: The winning option (e.g., "up", "down", or team name).

        Returns:
            Dict with settlement summary.

        Raises:
            NotFoundException: Issue not found.
            BadRequestException: Issue already settled or invalid state.
        """
        # Fetch issue
        issue_result = await db.execute(
            select(GameIssue).where(
                and_(
                    GameIssue.id == issue_id,
                    GameIssue.game_type == game_type,
                )
            )
        )
        issue = issue_result.scalar_one_or_none()
        if issue is None:
            raise NotFoundException(message="期号不存在")

        if issue.status == "settled":
            raise BadRequestException(message="该期已结算")

        if issue.status not in ("closed", "open"):
            raise BadRequestException(message=f"该期无法结算，当前状态: {issue.status}")

        # Fetch all pending bets for this issue
        bets_result = await db.execute(
            select(GameBet).where(
                and_(
                    GameBet.issue_id == issue_id,
                    GameBet.status == "pending",
                )
            )
        )
        all_bets = bets_result.scalars().all()

        if not all_bets:
            # No bets — just mark as settled
            issue.status = "settled"
            issue.result = result
            issue.settle_time = _utcnow()
            await db.flush()
            return {
                "issue_id": issue_id,
                "result": result,
                "total_bets": 0,
                "winning_bets": 0,
                "total_pool": 0,
                "total_payout": 0,
            }

        # Separate winning and losing bets
        winning_bets = [b for b in all_bets if b.option == result]
        losing_bets = [b for b in all_bets if b.option != result]

        # Calculate total pool
        total_bet_amount = sum(b.bet_amount for b in all_bets)
        platform_fee = (total_bet_amount * GameService.PLATFORM_FEE_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        pool_after_fee = total_bet_amount - platform_fee

        # Distribution amounts
        user_pool = (pool_after_fee * GameService.USER_POOL_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        operator_amount = (pool_after_fee * GameService.OPERATOR_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        community_amount = (pool_after_fee * GameService.COMMUNITY_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        inviter_amount = (pool_after_fee * GameService.INVITER_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )
        team_amount = pool_after_fee - user_pool - operator_amount - community_amount - inviter_amount

        # Distribute to winning users proportionally
        total_winning_amount = sum(b.bet_amount for b in winning_bets)
        total_payout = Decimal("0")

        async with db.begin():
            for bet in winning_bets:
                if total_winning_amount > 0:
                    # Proportional share of user pool
                    share = (bet.bet_amount / total_winning_amount) * user_pool
                    payout = share.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
                else:
                    payout = Decimal("0")

                bet.status = "won"
                bet.payout = payout

                # Add game coins as payout (bet amount + winnings)
                await AssetService._add_asset(
                    db, bet.user_id, "game", payout,
                    operation_type="game_payout",
                    reference_id=str(issue_id),
                    note=f"{game_type}获胜 +{payout}游戏币(含本金)",
                )
                total_payout += payout

            # Mark losing bets
            for bet in losing_bets:
                bet.status = "lost"

            # Update issue
            issue.status = "settled"
            issue.result = result
            issue.settle_time = _utcnow()

        return {
            "issue_id": issue_id,
            "result": result,
            "total_bets": len(all_bets),
            "winning_bets": len(winning_bets),
            "total_pool": float(total_bet_amount),
            "platform_fee": float(platform_fee),
            "total_payout": float(total_payout),
            "operator_amount": float(operator_amount),
            "community_amount": float(community_amount),
            "inviter_amount": float(inviter_amount),
            "team_amount": float(team_amount),
        }

    # ── Queries ─────────────────────────────────────────────────────

    @staticmethod
    async def get_issues(
        db: AsyncSession,
        game_type: str,
        status: Optional[str] = None,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get game issues for a specific game type.

        Args:
            db: Database session.
            game_type: btc/football/futures.
            status: Optional filter: open/closed/settled/cancelled.
            page: Page number.
            size: Items per page.

        Returns:
            Dict with paginated issues.
        """
        if game_type not in GameService.VALID_GAME_TYPES:
            raise BadRequestException(message=f"无效的游戏类型: {game_type}")

        query = select(GameIssue).where(GameIssue.game_type == game_type)
        count_query = select(func.count(GameIssue.id)).where(
            GameIssue.game_type == game_type
        )

        if status:
            query = query.where(GameIssue.status == status)
            count_query = count_query.where(GameIssue.status == status)

        query = query.order_by(desc(GameIssue.create_time))
        query = query.offset((page - 1) * size).limit(size)

        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        result = await db.execute(query)
        issues = result.scalars().all()

        return {
            "items": [
                {
                    "id": issue.id,
                    "game_type": issue.game_type,
                    "issue_number": issue.issue_number,
                    "issue_name": issue.issue_name,
                    "status": issue.status,
                    "result": issue.result,
                    "options": issue.options,
                    "total_bet_amount": float(issue.total_bet_amount or 0),
                    "open_time": (
                        issue.open_time.isoformat() if issue.open_time else None
                    ),
                    "close_time": (
                        issue.close_time.isoformat() if issue.close_time else None
                    ),
                    "settle_time": (
                        issue.settle_time.isoformat() if issue.settle_time else None
                    ),
                    "create_time": (
                        issue.create_time.isoformat() if issue.create_time else None
                    ),
                }
                for issue in issues
            ],
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }

    @staticmethod
    async def get_user_orders(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get betting orders for a user.

        Args:
            db: Database session.
            user_id: The target user.
            page: Page number.
            size: Items per page.

        Returns:
            Dict with paginated bet orders.
        """
        query = (
            select(GameBet)
            .where(GameBet.user_id == user_id)
            .order_by(desc(GameBet.create_time))
            .offset((page - 1) * size)
            .limit(size)
        )
        count_query = select(func.count(GameBet.id)).where(
            GameBet.user_id == user_id
        )

        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        result = await db.execute(query)
        bets = result.scalars().all()

        return {
            "items": [
                {
                    "id": bet.id,
                    "user_id": bet.user_id,
                    "game_type": bet.game_type,
                    "issue_id": bet.issue_id,
                    "option": bet.option,
                    "bet_amount": float(bet.bet_amount),
                    "odds": float(bet.odds),
                    "status": bet.status,
                    "payout": float(bet.payout) if bet.payout else None,
                    "create_time": (
                        bet.create_time.isoformat() if bet.create_time else None
                    ),
                    "update_time": (
                        bet.update_time.isoformat() if bet.update_time else None
                    ),
                }
                for bet in bets
            ],
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }

    @staticmethod
    async def get_user_order_by_id(
        db: AsyncSession,
        user_id: int,
        bet_id: int,
    ) -> Dict[str, Any]:
        """Get a single bet order by ID for a user.

        Args:
            db: Database session.
            user_id: The target user.
            bet_id: The bet record ID.

        Returns:
            Dict with bet order details.

        Raises:
            NotFoundException: Bet not found or doesn't belong to user.
        """
        result = await db.execute(
            select(GameBet).where(
                and_(
                    GameBet.id == bet_id,
                    GameBet.user_id == user_id,
                )
            )
        )
        bet = result.scalar_one_or_none()
        if bet is None:
            raise NotFoundException(message="投注记录不存在")

        return {
            "id": bet.id,
            "user_id": bet.user_id,
            "game_type": bet.game_type,
            "issue_id": bet.issue_id,
            "option": bet.option,
            "bet_amount": float(bet.bet_amount),
            "odds": float(bet.odds),
            "status": bet.status,
            "payout": float(bet.payout) if bet.payout else None,
            "create_time": (
                bet.create_time.isoformat() if bet.create_time else None
            ),
            "update_time": (
                bet.update_time.isoformat() if bet.update_time else None
            ),
        }

    # ── Private Helpers ─────────────────────────────────────────────

    @staticmethod
    def _calculate_odds(issue: GameIssue, option: str) -> Decimal:
        """Calculate odds for a given option.

        Simple implementation: equal odds for all options based on
        number of available options. Actual implementation may use
        dynamic odds based on bet distribution.
        """
        if not issue.options:
            return Decimal("1.5")

        import json
        try:
            options = json.loads(issue.options)
            num_options = len(options)
            if num_options <= 1:
                return Decimal("1.1")
            # Simple equal odds: higher return for more options
            base_odds = Decimal(str(1.0 + 0.5 / num_options))
            return base_odds.quantize(Decimal("0.0001"))
        except (json.JSONDecodeError, TypeError):
            return Decimal("1.5")
