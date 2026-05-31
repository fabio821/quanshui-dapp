"""Create user_assets and asset_logs tables.

Revision ID: 002
Revises: 001
Create Date: 2026-05-28
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Create user_assets and asset_logs tables."""
    # --- User Assets table ---
    op.create_table(
        "user_assets",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column(
            "drop_balance", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="水滴余额",
        ),
        sa.Column(
            "quan_balance", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="泉晶余额",
        ),
        sa.Column(
            "balance", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="余额(元)",
        ),
        sa.Column(
            "game_balance", sa.DECIMAL(16, 2), nullable=False,
            server_default="0.00", comment="游戏币",
        ),
        sa.Column(
            "gold", sa.Integer(), nullable=False,
            server_default="0", comment="金币",
        ),
        sa.Column(
            "create_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="创建时间",
        ),
        sa.Column(
            "update_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="更新时间",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("user_id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="用户资产表",
    )
    op.create_index("idx_assets_user_id", "user_assets", ["user_id"])

    # --- Asset Logs table ---
    op.create_table(
        "asset_logs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False, comment="用户ID"),
        sa.Column(
            "asset_type", sa.String(30), nullable=False,
            comment="资产类型: drop/quan/balance/game/gold",
        ),
        sa.Column(
            "change_amount", sa.DECIMAL(16, 2), nullable=False,
            comment="变动数量(正=增加,负=减少)",
        ),
        sa.Column(
            "balance_before", sa.DECIMAL(16, 2), nullable=False,
            comment="变动前余额",
        ),
        sa.Column(
            "balance_after", sa.DECIMAL(16, 2), nullable=False,
            comment="变动后余额",
        ),
        sa.Column(
            "operation_type", sa.String(50), nullable=False,
            comment="操作类型",
        ),
        sa.Column(
            "reference_id", sa.String(100), nullable=True,
            comment="关联业务ID",
        ),
        sa.Column("note", sa.Text(), nullable=True, comment="备注"),
        sa.Column(
            "create_time", sa.DateTime(), server_default=sa.func.now(),
            nullable=False, comment="创建时间",
        ),
        sa.PrimaryKeyConstraint("id"),
        mysql_engine="InnoDB",
        mysql_charset="utf8mb4",
        mysql_collate="utf8mb4_unicode_ci",
        comment="资产变动日志表",
    )
    op.create_index("idx_asset_logs_user_id", "asset_logs", ["user_id"])
    op.create_index(
        "idx_asset_logs_op_type", "asset_logs", ["operation_type"],
    )
    op.create_index(
        "idx_asset_logs_user_op", "asset_logs", ["user_id", "operation_type"],
    )


def downgrade() -> None:
    """Drop asset tables."""
    op.drop_table("asset_logs")
    op.drop_table("user_assets")
