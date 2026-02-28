"""Job to refresh materialized views."""
import sys
from pathlib import Path

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from sqlalchemy import text
from worker.utils.db_utils import get_db_session
from worker.utils.logging_utils import setup_logger, log_job_start, log_job_end


def main():
    """Refresh all materialized views."""
    logger = setup_logger("refresh_views_job", log_file="refresh_views.log")
    
    log_job_start(logger, "refresh_views")
    
    with get_db_session() as session:
        try:
            logger.info("Refreshing player_season_stats...")
            session.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY player_season_stats"))
            session.commit()
            
            logger.info("Refreshing top_performers_weekly...")
            session.execute(text("REFRESH MATERIALIZED VIEW CONCURRENTLY top_performers_weekly"))
            session.commit()
            
            logger.info("Running VACUUM ANALYZE...")
            session.execute(text("VACUUM ANALYZE features_player_game"))
            session.execute(text("VACUUM ANALYZE player_game_stats"))
            session.execute(text("VACUUM ANALYZE team_game_stats"))
            session.commit()
            
            log_job_end(logger, "refresh_views", True)
            
        except Exception as e:
            logger.error(f"Error refreshing views: {e}")
            log_job_end(logger, "refresh_views", False, error=str(e))


if __name__ == "__main__":
    main()

