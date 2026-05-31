"""Create dividend snapshot tables.

Revision ID: 009
Revises: 008
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "009"
down_revision: Union[str, None] = "008"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create dividend tables."""

    # --- Dividend Snapshots ---
    op.create_table(
        "dividend_snapshots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("snapshot_date", sa.Date(), nullable=False, comment="快照日期"),
        sa.Column("total_quan_pool", sa.DECIMAL(16, 2), nullable=False,
                  server_default="0.00", comment="总QUAN分红池"),
        sa.Column("total_holders", sa.BigInteger(), nullable=False,
                  server_default="0", comment="持有QUAN的用户数"),
        sa.Column("merkle_root", sa.String(64), nullable=True,
                  comment="Merkle Root"),
        sa.Column("status", sa.String(20), nullable=False,
                  server_default="pending", comment="状态: pending/distributed"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="创建时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci", comment="分红快照表",
    )
    op.create_index("idx_div_snap_date", "dividend_snapshots", ["snapshot_date"], unique=True)

    # --- User Dividend Snapshots ---
    op.create_table(
        "user_dividend_snapshots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("snapshot_id", sa.BigInteger(), nullable=False, comment="快照ID"),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column("quan_held", sa.DECIMAL(16, 2), nullable=False,
                  server_default="0.00", comment="持有QUAN数量"),
        sa.Column("dividend_amount", sa.DECIMAL(16, 2), nullable=False,
                  server_default="0.00", comment="应得分红(QUAN)"),
        sa.Column("merkle_proof", sa.Text(), nullable=True,
                  comment="Merkle证明(JSON)"),
        sa.Column("leaf_hash", sa.String(64), nullable=True,
                  comment="叶子节点哈希"),
        sa.Column("claimed", sa.Boolean(), nullable=False,
                  server_default="0", comment="是否已领取"),
        sa.Column("claim_time", sa.DateTime(), nullable=True, comment="领取时间"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(),
                  nullable=False, comment="创建时间"),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB", mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci", comment="用户分红快照表",
    )
    op.create_index("idx_user_div_snap", "user_dividend_snapshots", ["snapshot_id"])
    op.create_index("idx_user_div_user", "user_dividend_snapshots", ["user_id"])
    op.create_index("idx_user_div_claim", "user_dividend_snapshots", ["user_id", "claimed"])


def downgrade() -> None:
    """Drop dividend tables."""
    op.drop_table("user_dividend_snapshots")
    op.drop_table("dividend_snapshots")
