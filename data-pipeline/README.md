# Data Pipeline

Consolidated folder containing all data scraping, SQL storage, and automation code for the Sports Analytics platform.

## Folder Structure

```
data-pipeline/
├── providers/          # Data source scrapers & API integrations
├── etl/                # Extract-Transform-Load pipeline core
├── jobs/               # Runnable ETL jobs & enrichment tasks
├── sql/                # SQL scripts & database migrations
├── cron/               # Cron job scripts & setup utilities
├── monitoring/         # Pipeline health & status monitoring
└── README.md
```

## Providers — Data Sources

Scripts that scrape and fetch data from external sources.

| File | Source | Data |
|------|--------|------|
| `espn_provider.py` | ESPN API | Teams, players, schedule, game stats, betting odds |
| `pfr_provider.py` | Pro Football Reference | Historical team & player stats (web scraping) |
| `nextgen_nfldata_provider.py` | NextGen Stats (`nfl_data_py`) | Advanced receiving/rushing metrics, snap counts |
| `weather_provider.py` | Weather API | Game-day weather conditions |
| `base.py` | — | Base provider interface all providers implement |
| `mock_provider.py` | — | Mock provider for testing |

## ETL — Pipeline Core

The extract-transform-load engine that processes raw data into the database.

| File | Role |
|------|------|
| `pipeline.py` | Main ETL orchestration — coordinates extract, transform, load stages |
| `extractor.py` | Pulls raw data from providers |
| `normalizers.py` | Cleans and normalizes extracted data |
| `loader.py` | Writes transformed data into the database |

## Jobs — Runnable Tasks

Individual jobs that can be run manually or scheduled via cron.

| File | Purpose |
|------|---------|
| `run_full_etl.py` | Complete end-to-end ETL pipeline execution |
| `run_weekly_update.py` | Weekly incremental data update |
| `run_2025_initial_load.py` | One-time 2025 season data load |
| `enrich_with_nextgen.py` | Enrich player stats with NextGen advanced metrics |
| `enrich_nextgen_standalone.py` | Standalone NextGen enrichment (no pipeline dependency) |
| `enrich_games_with_environment.py` | Add weather/environment data to games |
| `fetch_missing_player_stats.py` | Backfill missing player stat records |
| `compute_features_job.py` | Compute ML features from raw stats |
| `compute_betting_stats.py` | Compute betting-related statistics |
| `refresh_views_job.py` | Refresh SQL materialized views |
| `verify_data.py` | Validate data integrity after ETL |
| `verify_enrichment.py` | Verify enrichment jobs completed correctly |

## SQL — Database Scripts

SQL files for views, and Python scripts for schema creation and migrations.

| File | Purpose |
|------|---------|
| `views.sql` | Database views (player_latest_stats, weekly_rankings, etc.) |
| `refresh_views.sql` | Script to refresh all views |
| `migrations/create_mysql_schema.py` | Create the MySQL database schema from scratch |
| `migrations/migrate_sqlite_to_mysql.py` | Migrate data from SQLite to MySQL |
| `migrations/7a1f519a018d_add_weather_data_to_games.py` | Alembic migration: weather columns |
| `migrations/efe8076fa00b_add_vegas_lines_to_games.py` | Alembic migration: Vegas lines columns |

## Cron — Automation

Cron job scripts and their setup utilities.

| File | Schedule | Purpose |
|------|----------|---------|
| `tuesday-etl-cron.sh` | Tuesdays 3 AM | Weekly ETL + features + betting stats + verification |
| `nextgen-enrichment-cron.sh` | Tuesdays 3 AM | Weekly NextGen Stats enrichment |
| `setup_tuesday_cron.sh` | — | Interactive setup for the Tuesday ETL cron job |
| `setup_nextgen_cron.sh` | — | Interactive setup for the NextGen enrichment cron job |

### Setting Up Automation

```bash
# Install the weekly ETL cron job
bash data-pipeline/cron/setup_tuesday_cron.sh

# Install the NextGen enrichment cron job
bash data-pipeline/cron/setup_nextgen_cron.sh

# Verify cron jobs are installed
crontab -l
```

## Monitoring — Pipeline Health

Scripts to check the status and health of the data pipeline.

| File | Purpose |
|------|---------|
| `monitor_automation.sh` | Overall automation status dashboard |
| `check_automation_status.sh` | Quick status check of cron jobs |
| `check_etl_progress.sh` | Monitor an in-progress ETL run |
| `watch_etl.sh` | Real-time ETL log tailing |

### Usage

```bash
# Check if automation is running
bash data-pipeline/monitoring/check_automation_status.sh

# Watch ETL progress in real time
bash data-pipeline/monitoring/watch_etl.sh
```

## Origin Files

This folder consolidates code from the following locations in the main project:

- `worker/providers/` — Data source providers
- `worker/pipeline/`, `worker/extract/`, `worker/transform/`, `worker/load/` — ETL core
- `worker/jobs/` — ETL jobs
- `api/sql/` — SQL scripts
- `api/alembic/versions/` — Database migrations
- `scripts/` — Schema setup scripts
- `worker/cron/` — Cron scripts
- Root-level `.sh` files — Setup and monitoring scripts
- `enrich_nextgen_standalone.py` — Standalone enrichment script
