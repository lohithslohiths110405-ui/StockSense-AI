"""Add watchlist uniqueness and nullable forecast target date.

Revision ID: 0002_watchlist_target
Revises: 0001_initial_schema
"""

from alembic import op
import sqlalchemy as sa


revision = "0002_watchlist_target"
down_revision = "0001_initial_schema"
branch_labels = None
depends_on = None


def upgrade() -> None:
    with op.batch_alter_table("watchlists") as batch_op:
        batch_op.create_unique_constraint(
            "uq_watchlists_user_ticker_market",
            ["user_id", "ticker", "market"],
        )
    with op.batch_alter_table("predictions") as batch_op:
        batch_op.add_column(sa.Column("target_date", sa.Date(), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table("predictions") as batch_op:
        batch_op.drop_column("target_date")
    with op.batch_alter_table("watchlists") as batch_op:
        batch_op.drop_constraint("uq_watchlists_user_ticker_market", type_="unique")
