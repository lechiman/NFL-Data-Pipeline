"""
Fetch only missing player stats (2023, 2024).
Skips all redundant data that's already in the database.
"""
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from worker.utils.logging_utils import setup_logger
from worker.pipeline.etl_pipeline import ETLPipeline
from worker.providers.espn_provider import ESPNProvider
from worker.config import Config

logger = setup_logger("fetch_missing_player_stats")


def main():
    """Fetch only missing player stats for 2023 and 2024."""
    logger.info("=" * 80)
    logger.info("FETCHING MISSING PLAYER STATS (2023, 2024 ONLY)")
    logger.info("=" * 80)
    
    # Initialize provider and pipeline
    provider = ESPNProvider(requests_per_minute=60)
    pipeline = ETLPipeline(provider)
    
    logger.info(f"Using provider: {provider.provider_name}")
    
    # Only fetch player stats for seasons that are missing
    missing_seasons = [2023, 2024]
    
    for season in missing_seasons:
        logger.info("")
        logger.info("=" * 80)
        logger.info(f"Processing player stats for season {season}")
        logger.info("=" * 80)
        
        try:
            # Only run player stats ETL for each position
            for position in ["QB", "RB", "WR", "TE"]:
                logger.info(f"\nFetching {position} stats for {season}...")
                result = pipeline.run_player_stats_etl(season, position=position)
                
                if result["status"] == "success":
                    logger.info(f"✓ {position}: {result['rows_affected']} records")
                else:
                    logger.error(f"✗ {position} failed: {result.get('error')}")
                    
        except Exception as e:
            logger.error(f"Failed to fetch player stats for {season}: {e}")
            continue
    
    logger.info("")
    logger.info("=" * 80)
    logger.info("PLAYER STATS FETCH COMPLETE")
    logger.info("=" * 80)


if __name__ == "__main__":
    main()













