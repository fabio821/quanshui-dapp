"""Asset management business logic — 5-layer CRUD, mint, redeem, logs."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Dict, List, Optional, Tuple

from sqlalchemy import and_, desc, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.asset import AssetLog, UserAssets


def _utcnow() -> datetime:
    """Return naive UTC datetime for DB storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


class AssetService:
    """Service layer for user asset operations.

    Core asset types (5 layers):
    - drop (水滴)
    - quan (泉晶)
    - balance (余额)
    - game_balance (游戏币)
    - gold (金币)
    """

    ASSET_TYPE_DROP = "drop"
    ASSET_TYPE_QUAN = "quan"
    ASSET_TYPE_BALANCE = "balance"
    ASSET_TYPE_GAME = "game"
    ASSET_TYPE_GOLD = "gold"

    # ── Initialization ──────────────────────────────────────────────

    @staticmethod
    async def ensure_assets(db: AsyncSession, user_id: int) -> UserAssets:
        """Get or create a UserAssets record for the given user.

        Returns the existing record if it exists, or creates a new one
        with zero balances.
        """
        result = await db.execute(
            select(UserAssets).where(UserAssets.user_id == user_id)
        )
        assets = result.scalar_one_or_none()
        if assets is not None:
            return assets

        assets = UserAssets(user_id=user_id)
        db.add(assets)
        await db.commit()
        await db.refresh(assets)
        return assets

    # ── Asset Queries ───────────────────────────────────────────────

    @staticmethod
    async def get_assets(db: AsyncSession, user_id: int) -> UserAssets:
        """Get the full asset snapshot for a user."""
        assets = await AssetService.ensure_assets(db, user_id)
        return assets

    @staticmethod
    async def get_balance(
        db: AsyncSession, user_id: int, asset_type: str
    ) -> Decimal:
        """Get the balance of a specific asset type for a user."""
        assets = await AssetService.ensure_assets(db, user_id)
        return getattr(assets, f"{asset_type}_balance", Decimal("0"))

    # ── Asset Mutation (internal) ───────────────────────────────────

    @staticmethod
    async def _add_asset(
        db: AsyncSession,
        user_id: int,
        asset_type: str,
        amount: Decimal,
        operation_type: str,
        reference_id: Optional[str] = None,
        note: Optional[str] = None,
    ) -> UserAssets:
        """Add to a user's asset balance (positive amount).

        Updates the balance field, creates an AssetLog, and returns
        the updated UserAssets record. All operations are atomic
        within a transaction.

        Args:
            db: Database session (caller should manage transaction).
            user_id: The target user.
            asset_type: One of the 5 asset types.
            amount: Positive amount to add.
            operation_type: Label for the log.
            reference_id: Optional reference ID for the log.
            note: Optional note for the log.

        Returns:
            The updated UserAssets record.
        """
        column = f"{asset_type}_balance"
        assets = await AssetService.ensure_assets(db, user_id)

        old_balance = getattr(assets, column)
        new_balance = old_balance + amount
        setattr(assets, column, new_balance)

        log = AssetLog(
            user_id=user_id,
            asset_type=asset_type,
            change_amount=amount,
            balance_before=old_balance,
            balance_after=new_balance,
            operation_type=operation_type,
            reference_id=reference_id,
            note=note,
        )
        db.add(log)
        return assets

    @staticmethod
    async def _sub_asset(
        db: AsyncSession,
        user_id: int,
        asset_type: str,
        amount: Decimal,
        operation_type: str,
        reference_id: Optional[str] = None,
        note: Optional[str] = None,
    ) -> UserAssets:
        """Subtract from a user's asset balance (positive amount to subtract).

        Checks for sufficient balance before subtracting.

        Args:
            db: Database session.
            user_id: The target user.
            asset_type: One of the 5 asset types.
            amount: Positive amount to subtract.
            operation_type: Label for the log.
            reference_id: Optional reference ID.
            note: Optional note.

        Returns:
            The updated UserAssets record.

        Raises:
            BadRequestException: If insufficient balance.
        """
        column = f"{asset_type}_balance"
        assets = await AssetService.ensure_assets(db, user_id)

        old_balance = getattr(assets, column)
        if old_balance < amount:
            asset_names = {
                "drop": "水滴", "quan": "泉晶", "balance": "余额",
                "game": "游戏币", "gold": "金币",
            }
            raise BadRequestException(
                message=f"{asset_names.get(asset_type, asset_type)}余额不足"
            )

        new_balance = old_balance - amount
        setattr(assets, column, new_balance)

        log = AssetLog(
            user_id=user_id,
            asset_type=asset_type,
            change_amount=-amount,
            balance_before=old_balance,
            balance_after=new_balance,
            operation_type=operation_type,
            reference_id=reference_id,
            note=note,
        )
        db.add(log)
        return assets

    # ── Mint Operations ─────────────────────────────────────────────

    @staticmethod
    async def mint_quan(
        db: AsyncSession, user_id: int, drop_amount: Decimal
    ) -> Dict[str, Any]:
        """Mint QUAN from DROP.

        Conversion rate: 100 DROP → 1 QUAN.
        drop_amount must be a multiple of 100.

        Args:
            db: Database session.
            user_id: The target user.
            drop_amount: Amount of DROP to consume (must be multiple of 100).

        Returns:
            Dict with updated asset snapshot.
        """
        if drop_amount % 100 != 0:
            raise BadRequestException(message="DROP 数量必须是 100 的倍数")

        quan_amount = drop_amount / 100

        async with db.begin():
            await AssetService._sub_asset(
                db, user_id, "drop", drop_amount,
                operation_type="mint_quan",
                note=f"消耗 {drop_amount} DROP 铸造 {quan_amount} QUAN",
            )
            await AssetService._add_asset(
                db, user_id, "quan", quan_amount,
                operation_type="mint_quan",
                note=f"铸造 {quan_amount} QUAN",
            )

        await db.refresh(
            await AssetService.ensure_assets(db, user_id)
        )
        return (await AssetService.get_assets(db, user_id)).to_dict()

    @staticmethod
    async def mint_balance(
        db: AsyncSession, user_id: int, drop_amount: Decimal
    ) -> Dict[str, Any]:
        """Mint BALANCE from DROP.

        Conversion rate: 100 DROP → 1元 BALANCE.
        drop_amount must be a multiple of 100.

        Args:
            db: Database session.
            user_id: The target user.
            drop_amount: Amount of DROP to consume.

        Returns:
            Dict with updated asset snapshot.
        """
        if drop_amount % 100 != 0:
            raise BadRequestException(message="DROP 数量必须是 100 的倍数")

        balance_amount = drop_amount / 100

        async with db.begin():
            await AssetService._sub_asset(
                db, user_id, "drop", drop_amount,
                operation_type="mint_balance",
                note=f"消耗 {drop_amount} DROP 铸造 {balance_amount} 元余额",
            )
            await AssetService._add_asset(
                db, user_id, "balance", balance_amount,
                operation_type="mint_balance",
                note=f"余额增加 {balance_amount} 元",
            )

        return (await AssetService.get_assets(db, user_id)).to_dict()

    @staticmethod
    async def redeem_quan_to_balance(
        db: AsyncSession, user_id: int, quan_amount: Decimal
    ) -> Dict[str, Any]:
        """Redeem QUAN to BALANCE.

        Conversion rate: 1 QUAN → 1元 BALANCE.

        Args:
            db: Database session.
            user_id: The target user.
            quan_amount: Amount of QUAN to redeem.

        Returns:
            Dict with updated asset snapshot.
        """
        async with db.begin():
            await AssetService._sub_asset(
                db, user_id, "quan", quan_amount,
                operation_type="redeem_quan",
                note=f"兑换 {quan_amount} QUAN 为余额",
            )
            await AssetService._add_asset(
                db, user_id, "balance", quan_amount,
                operation_type="redeem_quan",
                note=f"余额增加 {quan_amount} 元",
            )

        return (await AssetService.get_assets(db, user_id)).to_dict()

    # ── Admin / Direct Operations ───────────────────────────────────

    @staticmethod
    async def admin_add(
        db: AsyncSession,
        user_id: int,
        asset_type: str,
        amount: Decimal,
        note: str,
    ) -> UserAssets:
        """Admin: directly add to a user's asset balance."""
        async with db.begin():
            result = await AssetService._add_asset(
                db, user_id, asset_type, amount,
                operation_type="admin",
                note=note,
            )
        return result

    @staticmethod
    async def admin_sub(
        db: AsyncSession,
        user_id: int,
        asset_type: str,
        amount: Decimal,
        note: str,
    ) -> UserAssets:
        """Admin: directly subtract from a user's asset balance."""
        async with db.begin():
            result = await AssetService._sub_asset(
                db, user_id, asset_type, amount,
                operation_type="admin",
                note=note,
            )
        return result

    # ── Asset Logs ──────────────────────────────────────────────────

    @staticmethod
    async def get_asset_logs(
        db: AsyncSession,
        user_id: int,
        operation_type: Optional[str] = None,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get paginated asset logs for a user.

        Args:
            db: Database session.
            user_id: The target user.
            operation_type: Optional filter by operation type.
            page: Page number (1-indexed).
            size: Items per page.

        Returns:
            Dict with items, total, page, size, total_pages.
        """
        # Build query
        query = select(AssetLog).where(AssetLog.user_id == user_id)
        count_query = select(func.count(AssetLog.id)).where(
            AssetLog.user_id == user_id
        )

        if operation_type:
            query = query.where(AssetLog.operation_type == operation_type)
            count_query = count_query.where(
                AssetLog.operation_type == operation_type
            )

        # Order by newest first
        query = query.order_by(desc(AssetLog.create_time))

        # Paginate
        offset = (page - 1) * size
        query = query.offset(offset).limit(size)

        # Execute
        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        items_result = await db.execute(query)
        logs = items_result.scalars().all()

        return {
            "items": [
                {
                    "id": log.id,
                    "user_id": log.user_id,
                    "asset_type": log.asset_type,
                    "change_amount": float(log.change_amount),
                    "balance_before": float(log.balance_before),
                    "balance_after": float(log.balance_after),
                    "operation_type": log.operation_type,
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

    # ── Game Coin Operations (used by Game service) ─────────────────

    @staticmethod
    async def freeze_game_coin(
        db: AsyncSession, user_id: int, amount: Decimal
    ) -> UserAssets:
        """Freeze game coins for betting (subtract from game_balance).

        Called by the Game service when placing a bet.

        Args:
            db: Database session.
            user_id: The target user.
            amount: Amount of game coins to freeze.

        Returns:
            Updated UserAssets record.
        """
        return await AssetService._sub_asset(
            db, user_id, "game", amount,
            operation_type="game_bet",
            note=f"投注冻结 {amount} 游戏币",
        )

    @staticmethod
    async def unfreeze_game_coin(
        db: AsyncSession, user_id: int, amount: Decimal
    ) -> UserAssets:
        """Return frozen game coins (on bet loss or refund).

        Args:
            db: Database session.
            user_id: The target user.
            amount: Amount to return.

        Returns:
            Updated UserAssets record.
        """
        return await AssetService._add_asset(
            db, user_id, "game", amount,
            operation_type="game_refund",
            note=f"投注返还 {amount} 游戏币",
        )

    @staticmethod
    async def payout_game_coin(
        db: AsyncSession, user_id: int, amount: Decimal
    ) -> UserAssets:
        """Payout winnings in game coins.

        Args:
            db: Database session.
            user_id: The target user.
            amount: Amount of game coins to add as winnings.

        Returns:
            Updated UserAssets record.
        """
        return await AssetService._add_asset(
            db, user_id, "game", amount,
            operation_type="game_payout",
            note=f"游戏获胜获得 {amount} 游戏币",
        )
