"""Run initial ETL for 2025 NFL season only."""
import sys
from pathlib import Path
from datetime import datetime

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from worker.config import Config
from worker.providers.espn_provider import ESPNProvider
from worker.pipeline.etl_pipeline import ETLPipeline
from worker.utils.logging_utils import setup_logger


def main():
    """Run full ETL for 2025 season."""
    logger = setup_logger("run_2025_initial_load", log_file="2025_initial_load.log")
    
    season = 2025
    
    logger.info("="*80)
    logger.info(f"STARTING INITIAL ETL FOR {season} NFL SEASON")
    logger.info("Using ESPN Hidden API for real NFL data")
    logger.info("="*80)
    
    # Initialize ESPN provider with real NFL data
    provider = ESPNProvider(requests_per_minute=60)
    logger.info(f"Using provider: {provider.provider_name}")
    pipeline = ETLPipeline(provider)
    
    # Run full season ETL for 2025
    logger.info(f"\n{'='*80}")
    logger.info(f"Processing {season} NFL Season")
    logger.info(f"{'='*80}\n")
    
    result = pipeline.run_full_season_etl(season)
    
    if not result["success"]:
        logger.error(f"ETL failed for season {season} at {result.get('failed_at')}")
        logger.error(f"Error: {result.get('error')}")
        sys.exit(1)
    else:
        logger.info(f"Season {season} completed successfully")
    
    # Summary
    logger.info("\n" + "="*80)
    logger.info(f"{season} NFL SEASON ETL COMPLETED - SUMMARY")
    logger.info("="*80)
    
    status = "✓ SUCCESS" if result["success"] else "✗ FAILED"
    logger.info(f"Season {season}: {status}")
    
    if result["success"] and "results" in result:
        for job_type, job_result in result["results"].items():
            if isinstance(job_result, dict) and "items_loaded" in job_result:
                logger.info(f"  - {job_type}: {job_result['items_loaded']} items")
    
    logger.info("="*80)
    logger.info(f"\n🏈 {season} NFL season data is now loaded into your database!")
    logger.info("Weekly updates will run automatically every Tuesday at 3 AM ET.")


if __name__ == "__main__":
    main()







