"""add_weather_data_to_games

Revision ID: 7a1f519a018d
Revises: efe8076fa00b
Create Date: 2025-10-22 11:16:23.143323

"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "7a1f519a018d"
down_revision = "efe8076fa00b"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Add weather data columns to games table
    op.add_column("games", sa.Column("wind_speed", sa.Integer(), nullable=True))
    op.add_column("games", sa.Column("wind_direction", sa.String(length=10), nullable=True))
    op.add_column("games", sa.Column("temperature", sa.Integer(), nullable=True))
    op.add_column("games", sa.Column("precipitation", sa.String(length=50), nullable=True))
    op.add_column("games", sa.Column("humidity", sa.Integer(), nullable=True))
    op.add_column("games", sa.Column("is_dome", sa.Boolean(), nullable=True, server_default="0"))
    op.add_column("games", sa.Column("weather_description", sa.String(length=200), nullable=True))


def downgrade() -> None:
    # Remove weather data columns from games table
    op.drop_column("games", "weather_description")
    op.drop_column("games", "is_dome")
    op.drop_column("games", "humidity")
    op.drop_column("games", "precipitation")
    op.drop_column("games", "temperature")
    op.drop_column("games", "wind_direction")
    op.drop_column("games", "wind_speed")
