"""Run complete ETL for specified seasons."""
import sys
from pathlib import Path

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from worker.config import Config
from worker.providers.espn_provider import ESPNProvider
from worker.pipeline.etl_pipeline import ETLPipeline
from worker.utils.logging_utils import setup_logger


def main():
    """Run full ETL for configured seasons."""
    logger = setup_logger("run_full_etl", log_file="full_etl.log")
    
    logger.info("="*80)
    logger.info("STARTING FULL ETL JOB WITH REAL ESPN DATA")
    logger.info(f"Seasons: {Config.SEASONS_TO_PULL}")
    logger.info("="*80)
    
    # Initialize ESPN provider with real NFL data!
    provider = ESPNProvider(requests_per_minute=60)
    logger.info(f"Using provider: {provider.provider_name}")
    pipeline = ETLPipeline(provider)
    
    all_results = {}
    
    for season in Config.SEASONS_TO_PULL:
        logger.info(f"\n{'='*80}")
        logger.info(f"Processing season {season}")
        logger.info(f"{'='*80}\n")
        
        result = pipeline.run_full_season_etl(season)
        all_results[season] = result
        
        if not result["success"]:
            logger.error(f"ETL failed for season {season} at {result.get('failed_at')}")
            # Continue to next season instead of stopping
        else:
            logger.info(f"Season {season} completed successfully")
    
    # Summary
    logger.info("\n" + "="*80)
    logger.info("ETL JOB COMPLETED - SUMMARY")
    logger.info("="*80)
    
    for season, result in all_results.items():
        status = "✓ SUCCESS" if result["success"] else "✗ FAILED"
        logger.info(f"Season {season}: {status}")
        
        if result["success"] and "results" in result:
            for job_type, job_result in result["results"].items():
                if isinstance(job_result, dict) and "items_loaded" in job_result:
                    logger.info(f"  - {job_type}: {job_result['items_loaded']} items")
    
    logger.info("="*80)


if __name__ == "__main__":
    main()

