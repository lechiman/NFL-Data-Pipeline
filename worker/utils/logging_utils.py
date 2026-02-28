"""Logging utilities."""
import logging
import sys
from typing import Optional
from datetime import datetime
from worker.config import Config


def setup_logger(name: str, log_file: Optional[str] = None) -> logging.Logger:
    """Set up a logger with console and optional file output."""
    logger = logging.getLogger(name)
    logger.setLevel(getattr(logging, Config.LOG_LEVEL))
    
    # Avoid duplicate handlers
    if logger.handlers:
        return logger
    
    formatter = logging.Formatter(Config.LOG_FORMAT)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)
    
    # File handler (optional)
    if log_file:
        file_path = Config.LOGS_DIR / log_file
        file_handler = logging.FileHandler(file_path)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)
    
    return logger


def log_job_start(logger: logging.Logger, job_name: str, **kwargs):
    """Log job start with metadata."""
    logger.info(f"{'='*80}")
    logger.info(f"Starting job: {job_name}")
    logger.info(f"Timestamp: {datetime.utcnow().isoformat()}")
    for key, value in kwargs.items():
        logger.info(f"{key}: {value}")
    logger.info(f"{'='*80}")


def log_job_end(logger: logging.Logger, job_name: str, success: bool, **kwargs):
    """Log job end with metadata."""
    status = "SUCCESS" if success else "FAILED"
    logger.info(f"{'='*80}")
    logger.info(f"Job {status}: {job_name}")
    logger.info(f"Timestamp: {datetime.utcnow().isoformat()}")
    for key, value in kwargs.items():
        logger.info(f"{key}: {value}")
    logger.info(f"{'='*80}")

