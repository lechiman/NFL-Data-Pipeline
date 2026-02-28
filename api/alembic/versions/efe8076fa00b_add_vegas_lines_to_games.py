"""add_vegas_lines_to_games

Revision ID: efe8076fa00b
Revises:
Create Date: 2025-10-22 10:55:34.589263

"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "efe8076fa00b"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add Vegas lines columns to games table
    op.add_column("games", sa.Column("spread", sa.Float(), nullable=True))
    op.add_column("games", sa.Column("over_under", sa.Float(), nullable=True))
    op.add_column("games", sa.Column("home_implied_total", sa.Float(), nullable=True))
    op.add_column("games", sa.Column("away_implied_total", sa.Float(), nullable=True))
    op.add_column("games", sa.Column("home_moneyline", sa.Integer(), nullable=True))
    op.add_column("games", sa.Column("away_moneyline", sa.Integer(), nullable=True))


def downgrade() -> None:
    # Remove Vegas lines columns from games table
    op.drop_column("games", "away_moneyline")
    op.drop_column("games", "home_moneyline")
    op.drop_column("games", "away_implied_total")
    op.drop_column("games", "home_implied_total")
    op.drop_column("games", "over_under")
    op.drop_column("games", "spread")
