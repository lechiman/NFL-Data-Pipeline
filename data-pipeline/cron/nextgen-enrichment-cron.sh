#!/bin/bash
# NextGen Stats Enrichment Cron Job
# Run weekly to update current season with latest NextGen data
# Recommended schedule: Every Tuesday at 3 AM (after games are processed)

set -e

echo "======================================"
echo "NextGen Stats Weekly Update"
echo "$(date)"
echo "======================================"

# Get project root
PROJECT_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_ROOT"

# Set Python path
export PYTHONPATH="$PROJECT_ROOT:$PROJECT_ROOT/api:$PYTHONPATH"

# Log file
LOG_FILE="$PROJECT_ROOT/worker/logs/nextgen_weekly_update.log"
mkdir -p "$(dirname "$LOG_FILE")"

# Run enrichment for current season (2025)
echo "[$(date)] Starting NextGen enrichment for 2025 season..." | tee -a "$LOG_FILE"
python3 enrich_nextgen_standalone.py --season 2025 2>&1 | tee -a "$LOG_FILE"

# Optional: Also update 2024 if needed
# python3 enrich_nextgen_standalone.py --season 2024 2>&1 | tee -a "$LOG_FILE"

echo "[$(date)] NextGen enrichment complete!" | tee -a "$LOG_FILE"
echo "======================================"

