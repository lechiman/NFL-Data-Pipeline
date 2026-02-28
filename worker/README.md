# Worker - ETL Pipeline

This directory contains the ETL (Extract, Transform, Load) pipeline for the Sports Analytics platform.

## Architecture

```
worker/
├── config.py              # Configuration and settings
├── extract/               # Data extraction layer
│   └── extractor.py      # Extraction orchestrator
├── transform/             # Data transformation layer
│   └── normalizers.py    # Schema normalization functions
├── load/                  # Data loading layer
│   └── loader.py         # Idempotent loading with upserts
├── validate/              # Data validation layer
│   └── validators.py     # Quality checks
├── providers/             # Pluggable data sources
│   ├── base.py           # Provider interface
│   └── mock_provider.py  # Mock data for testing
├── pipeline/              # ETL orchestration
│   └── etl_pipeline.py   # Main pipeline coordinator
├── jobs/                  # Runnable ETL jobs
│   ├── run_full_etl.py   # Full season ETL
│   ├── run_weekly_update.py  # Weekly updates
│   └── verify_data.py    # Data verification
├── utils/                 # Utilities
│   ├── db_utils.py       # Database helpers
│   ├── logging_utils.py  # Logging setup
│   ├── rate_limiter.py   # Rate limiting
│   └── ingestion_logger.py  # ETL job tracking
└── cron/                  # Scheduling scripts
    └── etl-cron.sh       # Cron job script
```

## Features

### ✅ Pluggable Provider Interface

Easy to swap between data sources:

- Mock provider (for testing)
- Pro Football Reference (future)
- SportRadar API (future)
- ESPN API (future)

### ✅ Idempotent Operations

All loads use upserts - running the same job twice produces identical results.

### ✅ Rate Limiting & Compliance

- Configurable requests per minute
- Exponential backoff on errors
- Polite delays between requests
- Distributed rate limiting via Redis

### ✅ Data Validation

- Row count checks
- Null percentage validation
- Duplicate detection
- Foreign key validation

### ✅ Comprehensive Logging

- All operations logged to files
- ETL runs tracked in `ingestion_log` table
- Success/failure status tracking
- Item counts and error messages

### ✅ Scheduling Options

- GitHub Actions (nightly)
- Cron jobs (Fly.io, Railway)
- Manual execution

## Configuration

Edit `config.py` to adjust:

```python
# Seasons to pull
SEASONS_TO_PULL = [2022, 2023, 2024]

# Rate limiting
REQUESTS_PER_MINUTE = 20
REQUEST_DELAY = 3  # seconds

# Validation
MAX_NULL_PERCENTAGE = 0.5  # 50% max nulls

# Cache busting
CACHE_RECENT_WEEKS = 3  # Only refresh recent weeks
```

## Usage

### Full Season ETL

Pull complete seasons (2022-2024):

```bash
cd worker
python jobs/run_full_etl.py
```

This will:

1. Extract teams for each season
2. Extract players for each season
3. Extract schedule for each season
4. Extract team game stats
5. Extract player game stats (by position)
6. Validate all data
7. Load into database with upserts
8. Log to `ingestion_log` table

### Weekly Update

Update only recent weeks (for nightly runs):

```bash
cd worker
python jobs/run_weekly_update.py
```

This will:

1. Determine current NFL week
2. Update last 3 weeks (configurable)
3. Refresh schedule, team stats, player stats
4. Idempotent - safe to run multiple times

### Verify Data

Check data integrity:

```bash
cd worker
python jobs/verify_data.py
```

Prints:

- Row counts for all tables
- Validation warnings
- Ingestion log summary

## Scheduling

### Option 1: GitHub Actions

Already configured in `.github/workflows/etl-nightly.yml`

Runs automatically:

- Every night at 3 AM UTC
- During NFL season (September-February)
- Can be manually triggered

### Option 2: Cron Job

On your server:

```bash
# Edit crontab
crontab -e

# Add line (runs at 3 AM daily):
0 3 * * * /path/to/worker/cron/etl-cron.sh >> /path/to/logs/etl-cron.log 2>&1
```

### Option 3: Fly.io/Railway

Add to your deployment config:

**Fly.io** (`fly.toml`):

```toml
[processes]
  worker = "sh cron/etl-cron.sh"

[services.concurrency]
  type = "requests"
  hard_limit = 1
```

**Railway**: Use cron jobs or scheduled tasks feature.

## Adding a New Provider

To add a real data source (e.g., Pro Football Reference):

1. Create `worker/providers/pfr_provider.py`:

```python
from worker.providers.base import BaseProvider
import requests

class PFRProvider(BaseProvider):
    def get_teams(self, season: int):
        # Scrape/fetch from PFR
        response = requests.get(f"https://www.pro-football-reference.com/years/{season}/")
        # Parse HTML, return normalized data
        return teams

    # Implement other methods...

    @property
    def provider_name(self):
        return "Pro Football Reference"
```

2. Update jobs to use new provider:

```python
from worker.providers.pfr_provider import PFRProvider

provider = PFRProvider()
pipeline = ETLPipeline(provider)
```

## Rate Limiting Best Practices

When scraping public sites:

- ✅ Set reasonable rate limits (10-20 req/min)
- ✅ Include delays between requests (2-3 seconds)
- ✅ Implement exponential backoff on errors
- ✅ Check `robots.txt`
- ✅ Set proper User-Agent headers
- ✅ Cache responses when possible
- ✅ Use paid APIs for production when available

## Validation

All data goes through validation:

### Row Count Check

```python
validate_row_count(data, expected_min=1, expected_max=10000)
```

### Null Percentage Check

```python
validate_null_percentage(data, required_fields=["player_id", "name"])
```

### Duplicate Check

```python
validate_duplicates(data, unique_keys=["player_id", "game_id"])
```

### Foreign Key Check

```python
validate_foreign_keys(data, fk_field="team_id", valid_ids=team_ids)
```

## Idempotency

All load operations use MySQL's `ON DUPLICATE KEY UPDATE` for upserts:

```sql
INSERT INTO player_game_stats (game_id, player_id, ...)
VALUES (...)
ON CONFLICT (game_id, player_id)
DO UPDATE SET
    targets = EXCLUDED.targets,
    receptions = EXCLUDED.receptions,
    ...
```

This ensures:

- ✅ Running the same job twice = same result
- ✅ Updates existing records
- ✅ Inserts new records
- ✅ No duplicate key errors

## Monitoring

### Check Logs

```bash
# View all logs
ls -lh worker/logs/

# View latest ETL run
tail -f worker/logs/full_etl.log

# View weekly update logs
tail -f worker/logs/weekly_update.log
```

### Check Database

```bash
# Open database shell
make db-shell

# Check ingestion log
SELECT source, status, run_started_at, items
FROM ingestion_log
ORDER BY run_started_at DESC
LIMIT 10;

# Check recent player stats
SELECT COUNT(*), MAX(created_at)
FROM player_game_stats;
```

## Troubleshooting

### Issue: "No rows returned"

- Check provider is returning data
- Verify rate limiter isn't blocking too aggressively
- Check logs for extraction errors

### Issue: "Validation failed"

- Review validation error details
- Check raw data from provider
- Adjust validation thresholds if needed

### Issue: "Foreign key violation"

- Ensure dependencies run first (teams before players)
- Check that referenced records exist
- Validate IDs match between sources

### Issue: "Duplicate key error"

- Should not happen with upserts
- Check unique_columns are correct
- Verify data doesn't have true duplicates

## Performance

For large datasets:

### Batch Processing

```python
# Process in chunks
for i in range(0, len(data), Config.BATCH_SIZE):
    batch = data[i:i + Config.BATCH_SIZE]
    loader.load_player_game_stats(batch)
```

### Parallel Processing

```python
# Process positions in parallel
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=4) as executor:
    futures = [
        executor.submit(pipeline.run_player_stats_etl, season, None, pos)
        for pos in ["QB", "RB", "WR", "TE"]
    ]
```

### Database Optimization

```python
# Use COPY for bulk inserts (faster than INSERT)
from io import StringIO
import csv

# Write to CSV buffer
output = StringIO()
writer = csv.DictWriter(output, fieldnames=columns)
writer.writerows(data)

# COPY to database
cursor.copy_from(output, 'player_game_stats', columns=columns)
```

## Testing

Run with mock provider:

```bash
cd worker
python jobs/run_full_etl.py
```

Mock provider generates realistic fake data for testing without hitting external APIs.

## Next Steps

1. **Add Real Provider**: Implement PFR or paid API provider
2. **Optimize Performance**: Add parallel processing for large datasets
3. **Add More Validation**: Check data ranges, relationships
4. **Add Notifications**: Send alerts on failures (email, Slack)
5. **Add Metrics**: Track ETL performance and data quality over time

## License

MIT
