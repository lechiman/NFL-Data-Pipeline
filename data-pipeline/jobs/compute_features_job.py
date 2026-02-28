"""Job to compute and populate features."""
import sys
from pathlib import Path

# Add paths
sys.path.append(str(Path(__file__).parent.parent))
sys.path.append(str(Path(__file__).parent.parent.parent / "api"))

from worker.config import Config
from worker.features.compute_features import bulk_compute_features
from worker.utils.db_utils import get_db_session
from worker.utils.ingestion_logger import IngestionLogger
from worker.utils.logging_utils import setup_logger, log_job_start, log_job_end


def main():
    """Compute features for all configured seasons."""
    logger = setup_logger("compute_features_job", log_file="features.log")
    
    log_job_start(logger, "compute_features", seasons=Config.SEASONS_TO_PULL)
    
    total_computed = 0
    
    with get_db_session() as session:
        ingestion_logger = IngestionLogger(session, "features_computation")
        ingestion_logger.start("Computing features for all seasons")
        
        try:
            for season in Config.SEASONS_TO_PULL:
                logger.info(f"Computing features for season {season}")
                
                # Compute for all weeks (1-18)
                for week in range(1, 19):
                    try:
                        computed = bulk_compute_features(season, week, session)
                        total_computed += computed
                        logger.info(f"Season {season}, Week {week}: {computed} features computed")
                    except Exception as e:
                        logger.error(f"Error computing features for season {season}, week {week}: {e}")
            
            ingestion_logger.success(total_computed, f"Computed {total_computed} feature records")
            log_job_end(logger, "compute_features", True, total_computed=total_computed)
            
        except Exception as e:
            logger.error(f"Error in feature computation: {e}")
            ingestion_logger.failure(str(e))
            log_job_end(logger, "compute_features", False, error=str(e))


if __name__ == "__main__":
    main()

