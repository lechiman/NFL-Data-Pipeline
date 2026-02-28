"""Verify data integrity and counts."""
import sys
from pathlib import Path

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from worker.utils.db_utils import get_db_session, count_table_rows
from worker.utils.logging_utils import setup_logger
from worker.config import Config


def verify_data():
    """Verify data integrity and print counts."""
    logger = setup_logger("verify_data")
    
    logger.info("="*80)
    logger.info("DATA VERIFICATION")
    logger.info("="*80)
    
    with get_db_session() as session:
        # Count rows in each table
        tables = [
            "teams",
            "players",
            "games",
            "team_game_stats",
            "player_game_stats",
            "ingestion_log",
        ]
        
        counts = {}
        for table in tables:
            try:
                count = count_table_rows(table, session)
                counts[table] = count
                logger.info(f"{table:.<30} {count:>10} rows")
            except Exception as e:
                logger.error(f"Error counting {table}: {e}")
                counts[table] = -1
        
        logger.info("="*80)
        
        # Validate expected minimums
        if counts.get("teams", 0) < 8:
            logger.warning("⚠️  Expected at least 8 teams")
        else:
            logger.info("✓ Teams count looks good")
        
        if counts.get("players", 0) < 10:
            logger.warning("⚠️  Expected at least 10 players")
        else:
            logger.info("✓ Players count looks good")
        
        if counts.get("games", 0) < len(Config.SEASONS_TO_PULL) * 250:
            logger.warning("⚠️  Games count seems low")
        else:
            logger.info("✓ Games count looks good")
        
        if counts.get("player_game_stats", 0) < 100:
            logger.warning("⚠️  Player stats count seems low")
        else:
            logger.info("✓ Player stats count looks good")
        
        logger.info("="*80)
        
        # Check ingestion logs
        from sqlalchemy import text
        result = session.execute(
            text("""
                SELECT source, status, COUNT(*) as count
                FROM ingestion_log
                GROUP BY source, status
                ORDER BY source, status
            """)
        )
        
        logger.info("\nIngestion Log Summary:")
        logger.info("-" * 80)
        for row in result:
            logger.info(f"  {row.source:.<40} {row.status:.<10} {row.count:>5} runs")
        
        logger.info("="*80)


if __name__ == "__main__":
    verify_data()

