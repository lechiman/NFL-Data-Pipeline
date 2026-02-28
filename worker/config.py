"""Worker configuration."""

import os
from pathlib import Path


class Config:
    """ETL worker configuration."""

    # Database - Using MySQL
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "mysql+pymysql://sports_user:sports_password@localhost:3307/sports_analytics",
    )

    # Redis (for caching and rate limiting)
    REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # ETL Settings
    SEASONS_TO_PULL = [2022, 2023, 2024, 2025]
    BATCH_SIZE = 100
    MAX_RETRIES = 3
    RETRY_DELAY = 5  # seconds

    # Rate Limiting (polite scraping)
    REQUESTS_PER_MINUTE = 20
    REQUEST_DELAY = 3  # seconds between requests
    BACKOFF_MULTIPLIER = 2
    MAX_BACKOFF = 60  # seconds

    # Timeouts
    REQUEST_TIMEOUT = 30  # seconds

    # Caching
    CACHE_RECENT_WEEKS = 3  # Only cache-bust recent weeks
    CACHE_TTL = 86400  # 24 hours

    # Logging
    LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
    LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"

    # Data Validation
    MAX_NULL_PERCENTAGE = 0.5  # 50% max nulls allowed

    # Directories
    BASE_DIR = Path(__file__).parent
    CACHE_DIR = BASE_DIR / ".cache"
    LOGS_DIR = BASE_DIR / "logs"

    @classmethod
    def ensure_dirs(cls):
        """Create necessary directories."""
        cls.CACHE_DIR.mkdir(exist_ok=True)
        cls.LOGS_DIR.mkdir(exist_ok=True)


# Ensure directories exist
Config.ensure_dirs()
