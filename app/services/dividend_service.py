"""Dividend service — trigger, claim, history with Merkle Tree verification."""

from __future__ import annotations

import json
from datetime import date, datetime, timezone
from decimal import Decimal, ROUND_HALF_DOWN
from typing import Any, Dict, List, Optional

from sqlalchemy import and_, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.exceptions import BadRequestException, NotFoundException
from app.models.asset import UserAssets
from app.models.dividend import DividendSnapshot, UserDividendSnapshot
from app.services.asset_service import AssetService
from app.utils.merkle_tree import build_tree, get_proof, hash_leaf, verify_proof


class DividendService:
    """Service for daily QUAN dividend distribution using Merkle Tree."""

    # Simulated daily pool: 0.1% of total QUAN supply
    DAILY_DIVIDEND_RATE = Decimal("0.001")

    # ── Trigger ─────────────────────────────────────────────────────

    @staticmethod
    async def trigger_daily_dividend(
        db: AsyncSession,
    ) -> Dict[str, Any]:
        """Trigger the daily dividend snapshot.

        Flow:
        1. Find all users with QUAN balance > 0
        2. Calculate total QUAN
        3. Calculate dividend pool = total_quan * DAILY_DIVIDEND_RATE
        4. Allocate dividends proportionally per user
        5. Build Merkle Tree from user allocations
        6. Store snapshot + user allocations

        Returns:
            Dict with snapshot details.
        """
        today = date.today()

        # Check if already triggered today
        result = await db.execute(
            select(DividendSnapshot).where(
                DividendSnapshot.snapshot_date == today
            )
        )
        existing = result.scalar_one_or_none()
        if existing:
            raise BadRequestException(message="今日分红已触发")

        # Get all users with QUAN balance
        result = await db.execute(
            select(UserAssets).where(UserAssets.quan_balance > 0)
        )
        holders = result.scalars().all()

        if not holders:
            raise BadRequestException(message="没有QUAN持有用户")

        total_quan = sum(h.quan_balance for h in holders)
        dividend_pool = (total_quan * DividendService.DAILY_DIVIDEND_RATE).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_DOWN
        )

        # Allocate dividends proportionally
        user_allocations: List[Dict[str, Any]] = []
        for holder in holders:
            ratio = holder.quan_balance / total_quan
            amount = (dividend_pool * ratio).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_DOWN
            )
            if amount > 0:
                user_allocations.append({
                    "user_id": holder.user_id,
                    "quan_held": holder.quan_balance,
                    "dividend_amount": amount,
                })

        if not user_allocations:
            raise BadRequestException(message="分红金额过小，无法分配")

        # Build Merkle Tree
        leaf_hashes = []
        alloc_map = {}
        for i, alloc in enumerate(user_allocations):
            leaf_data = f"{alloc['user_id']}:{alloc['dividend_amount']}"
            leaf = hash_leaf(leaf_data)
            leaf_hashes.append(leaf)
            alloc_map[alloc["user_id"]] = {
                **alloc,
                "leaf_hash": leaf,
                "index": i,
            }

        tree, merkle_root = build_tree(leaf_hashes)
        if not merkle_root:
            raise BadRequestException(message="Merkle Tree构建失败")

        # Create snapshot
        snapshot = DividendSnapshot(
            snapshot_date=today,
            total_quan_pool=dividend_pool,
            total_holders=len(user_allocations),
            merkle_root=merkle_root,
            status="pending",
        )
        db.add(snapshot)
        await db.flush()

        # Create user allocations with proofs
        for uid, alloc in alloc_map.items():
            proof = get_proof(tree, alloc["index"])
            user_snapshot = UserDividendSnapshot(
                snapshot_id=snapshot.id,
                user_id=uid,
                quan_held=alloc["quan_held"],
                dividend_amount=alloc["dividend_amount"],
                merkle_proof=json.dumps(proof),
                leaf_hash=alloc["leaf_hash"],
                claimed=False,
            )
            db.add(user_snapshot)

        await db.flush()
        await db.refresh(snapshot)

        return {
            "id": snapshot.id,
            "snapshot_date": snapshot.snapshot_date.isoformat(),
            "total_quan_pool": float(snapshot.total_quan_pool),
            "total_holders": snapshot.total_holders,
            "merkle_root": snapshot.merkle_root,
            "status": snapshot.status,
        }

    # ── Claim ───────────────────────────────────────────────────────

    @staticmethod
    async def claim_dividend(
        db: AsyncSession,
        user_id: int,
        snapshot_id: int,
    ) -> Dict[str, Any]:
        """Claim dividend for a specific snapshot.

        Verifies the Merkle proof before releasing QUAN.

        Args:
            db: Database session.
            user_id: The claiming user.
            snapshot_id: The target snapshot.

        Returns:
            Dict with claim result.
        """
        # Get snapshot
        result = await db.execute(
            select(DividendSnapshot).where(
                DividendSnapshot.id == snapshot_id
            )
        )
        snapshot = result.scalar_one_or_none()
        if snapshot is None:
            raise NotFoundException(message="分红快照不存在")

        # Get user allocation
        result = await db.execute(
            select(UserDividendSnapshot).where(
                and_(
                    UserDividendSnapshot.snapshot_id == snapshot_id,
                    UserDividendSnapshot.user_id == user_id,
                )
            )
        )
        user_snapshot = result.scalar_one_or_none()
        if user_snapshot is None:
            raise NotFoundException(message="你在此次分红中无分配")

        if user_snapshot.claimed:
            raise BadRequestException(message="已领取该次分红")

        # Verify Merkle proof
        leaf_data = f"{user_id}:{user_snapshot.dividend_amount}"
        computed_leaf = hash_leaf(leaf_data)

        if computed_leaf != user_snapshot.leaf_hash:
            raise BadRequestException(message="叶子哈希不匹配")

        proof = json.loads(user_snapshot.merkle_proof or "[]")
        if not verify_proof(computed_leaf, proof, snapshot.merkle_root or ""):
            raise BadRequestException(message="Merkle证明验证失败")

        # Distribute QUAN
        amount = user_snapshot.dividend_amount
        async with db.begin():
            await AssetService._add_asset(
                db, user_id, "quan", amount,
                operation_type="dividend",
                reference_id=str(snapshot_id),
                note=f"分红 {amount} QUAN ({snapshot.snapshot_date})",
            )
            user_snapshot.claimed = True
            user_snapshot.claim_time = datetime.now(timezone.utc).replace(tzinfo=None)

        return {
            "snapshot_id": snapshot_id,
            "snapshot_date": snapshot.snapshot_date.isoformat(),
            "dividend_amount": float(amount),
            "claimed": True,
        }

    # ── Queries ─────────────────────────────────────────────────────

    @staticmethod
    async def get_claimable(
        db: AsyncSession, user_id: int
    ) -> Dict[str, Any]:
        """Get all unclaimed dividend allocations for a user."""
        result = await db.execute(
            select(UserDividendSnapshot)
            .join(
                DividendSnapshot,
                UserDividendSnapshot.snapshot_id == DividendSnapshot.id,
            )
            .where(
                and_(
                    UserDividendSnapshot.user_id == user_id,
                    UserDividendSnapshot.claimed == False,
                )
            )
            .order_by(DividendSnapshot.snapshot_date.desc())
        )
        items = result.scalars().all()

        claimable = []
        for item in items:
            snap_result = await db.execute(
                select(DividendSnapshot).where(
                    DividendSnapshot.id == item.snapshot_id
                )
            )
            snap = snap_result.scalar_one_or_none()
            if snap:
                claimable.append({
                    "snapshot_id": item.snapshot_id,
                    "snapshot_date": snap.snapshot_date.isoformat(),
                    "dividend_amount": float(item.dividend_amount),
                    "quan_held": float(item.quan_held),
                    "claimed": item.claimed,
                    "leaf_hash": item.leaf_hash,
                    "merkle_proof": (
                        json.loads(item.merkle_proof) if item.merkle_proof else None
                    ),
                })

        return {"items": claimable, "total": len(claimable)}

    @staticmethod
    async def get_history(
        db: AsyncSession,
        user_id: int,
        page: int = 1,
        size: int = 10,
    ) -> Dict[str, Any]:
        """Get paginated dividend history for a user."""
        query = (
            select(UserDividendSnapshot)
            .where(UserDividendSnapshot.user_id == user_id)
            .order_by(desc(UserDividendSnapshot.create_time))
            .offset((page - 1) * size)
            .limit(size)
        )
        count_query = select(func.count(UserDividendSnapshot.id)).where(
            UserDividendSnapshot.user_id == user_id
        )

        total_result = await db.execute(count_query)
        total = total_result.scalar() or 0

        result = await db.execute(query)
        items = result.scalars().all()

        history = []
        for item in items:
            snap_result = await db.execute(
                select(DividendSnapshot).where(
                    DividendSnapshot.id == item.snapshot_id
                )
            )
            snap = snap_result.scalar_one_or_none()
            history.append({
                "id": item.id,
                "snapshot_id": item.snapshot_id,
                "snapshot_date": snap.snapshot_date.isoformat() if snap else None,
                "quan_held": float(item.quan_held),
                "dividend_amount": float(item.dividend_amount),
                "claimed": item.claimed,
                "claim_time": (
                    item.claim_time.isoformat() if item.claim_time else None
                ),
            })

        return {
            "items": history,
            "total": total,
            "page": page,
            "size": size,
            "total_pages": max(1, (total + size - 1) // size),
        }
