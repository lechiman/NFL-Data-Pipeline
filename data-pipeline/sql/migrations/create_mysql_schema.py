#!/usr/bin/env python3
"""Create MySQL database schema."""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "api"))

from sqlalchemy import create_engine
from app.db.session import Base
# Import all models to register them with SQLAlchemy
import app.models.team
import app.models.player
import app.models.game
import app.models.player_game_stats
import app.models.team_game_stats
import app.models.features
import app.models.projections
import app.models.projection_accuracy
import app.models.ingestion_log

# Database URL — set via environment variable
DATABASE_URL = os.environ.get("DATABASE_URL")
if not DATABASE_URL:
    raise ValueError("DATABASE_URL environment variable is required (e.g. mysql+pymysql://user:pass@host:port/dbname)")

print("Creating MySQL schema...")
print(f"Database: {DATABASE_URL.split('@')[-1] if '@' in DATABASE_URL else DATABASE_URL}")

# Create engine
engine = create_engine(DATABASE_URL)

# Create all tables
Base.metadata.create_all(engine)

print("✅ Schema created successfully!")
print("\nTables created:")
for table in Base.metadata.sorted_tables:
    print(f"  - {table.name}")

