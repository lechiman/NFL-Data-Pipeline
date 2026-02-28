#!/usr/bin/env python3
"""
Migrate data from SQLite to MySQL.

This script exports data from the existing SQLite database and imports it into MySQL.

Usage:
    python scripts/migrate_sqlite_to_mysql.py
"""

import os
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

import logging

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Configure logging
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

# Database URLs — set via environment variables
SQLITE_URL = os.environ.get("SQLITE_URL")
if not SQLITE_URL:
    raise ValueError("SQLITE_URL environment variable is required (e.g. sqlite:///path/to/sports_analytics.db)")

MYSQL_URL = os.environ.get("MYSQL_URL") or os.environ.get("DATABASE_URL")
if not MYSQL_URL:
    raise ValueError("MYSQL_URL (or DATABASE_URL) environment variable is required")

# Tables to migrate (in order to respect foreign keys)
TABLES_ORDER = [
    "teams",
    "players",
    "games",
    "player_game_stats",
    "team_game_stats",
    "player_betting_stats",
    "player_season_stats",
    "player_latest_stats",
    "features_player_game",
    "ingestion_log",
]


def migrate_table(sqlite_conn, mysql_conn, table_name):
    """Migrate a single table from SQLite to MySQL."""
    logger.info(f"Migrating table: {table_name}")

    # Get column names
    result = sqlite_conn.execute(text(f"PRAGMA table_info({table_name})"))
    columns = [row[1] for row in result.fetchall()]

    if not columns:
        logger.warning(f"Table {table_name} has no columns, skipping")
        return

    # Count rows in SQLite
    result = sqlite_conn.execute(text(f"SELECT COUNT(*) FROM {table_name}"))
    total_rows = result.fetchone()[0]

    if total_rows == 0:
        logger.info(f"  {table_name}: No data to migrate")
        return

    logger.info(f"  {table_name}: Migrating {total_rows} rows...")

    # Disable foreign key checks temporarily
    mysql_conn.execute(text("SET FOREIGN_KEY_CHECKS = 0"))

    # Fetch all data from SQLite
    sqlite_data = sqlite_conn.execute(text(f"SELECT * FROM {table_name}")).fetchall()

    if not sqlite_data:
        logger.info(f"  {table_name}: No data to migrate")
        return

    # Prepare insert statement
    placeholders = ", ".join([":" + col for col in columns])
    insert_sql = (
        f"INSERT INTO {table_name} ({', '.join(columns)}) VALUES ({placeholders})"
    )

    # Insert data in batches
    batch_size = 1000
    for i in range(0, len(sqlite_data), batch_size):
        batch = sqlite_data[i : i + batch_size]

        # Convert rows to dictionaries
        rows_dict = [dict(zip(columns, row)) for row in batch]

        try:
            mysql_conn.execute(text(insert_sql), rows_dict)
            mysql_conn.commit()
            logger.info(
                f"  {table_name}: Inserted batch {i // batch_size + 1} ({len(batch)} rows)"
            )
        except Exception as e:
            logger.error(f"  {table_name}: Error inserting batch: {e}")
            mysql_conn.rollback()
            raise

    # Re-enable foreign key checks
    mysql_conn.execute(text("SET FOREIGN_KEY_CHECKS = 1"))
    mysql_conn.commit()

    logger.info(f"  {table_name}: ✅ Migration complete ({total_rows} rows)")


def main():
    """Main migration function."""
    logger.info("=" * 60)
    logger.info("SQLite to MySQL Migration")
    logger.info("=" * 60)

    # Create engines
    logger.info("Connecting to databases...")
    sqlite_engine = create_engine(SQLITE_URL)
    mysql_engine = create_engine(MYSQL_URL, pool_pre_ping=True)

    # Test connections
    try:
        with sqlite_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("✅ Connected to SQLite")
    except Exception as e:
        logger.error(f"❌ Failed to connect to SQLite: {e}")
        return 1

    try:
        with mysql_engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        logger.info("✅ Connected to MySQL")
    except Exception as e:
        logger.error(f"❌ Failed to connect to MySQL: {e}")
        logger.error("Make sure MySQL is running: docker compose up -d mysql")
        return 1

    # Start migration
    logger.info("\nStarting migration...")

    with sqlite_engine.connect() as sqlite_conn, mysql_engine.connect() as mysql_conn:
        for table in TABLES_ORDER:
            try:
                migrate_table(sqlite_conn, mysql_conn, table)
            except Exception as e:
                logger.error(f"Failed to migrate {table}: {e}")
                return 1

    logger.info("\n" + "=" * 60)
    logger.info("✅ Migration completed successfully!")
    logger.info("=" * 60)

    # Verify migration
    logger.info("\nVerifying migration...")
    with mysql_engine.connect() as mysql_conn:
        for table in TABLES_ORDER:
            result = mysql_conn.execute(text(f"SELECT COUNT(*) FROM {table}"))
            count = result.fetchone()[0]
            logger.info(f"  {table}: {count} rows")

    logger.info("\n✅ All done! You can now use MySQL as your database.")
    logger.info("\nNext steps:")
    logger.info("  1. Restart your API: docker compose restart api")
    logger.info("  2. Run migrations if needed: cd api && alembic upgrade head")
    logger.info("  3. Test the API: curl http://localhost:8000/health")

    return 0


if __name__ == "__main__":
    sys.exit(main())
