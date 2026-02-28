#!/bin/bash

# Tuesday 3 AM ET ETL cron job script
# This script is designed to run every Tuesday at 3 AM Eastern Time
# It updates 2025 NFL season stats automatically

set -e

echo "================================"
echo "Starting Tuesday ETL Cron Job"
echo "Date: $(date)"
echo "Timezone: $(date +%Z)"
echo "================================"

# Navigate to worker directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$SCRIPT_DIR/../.."
cd "$SCRIPT_DIR/.."

# Set Python path
export PYTHONPATH="$PROJECT_ROOT:$PROJECT_ROOT/api:$PYTHONPATH"

# Activate virtual environment if it exists
if [ -d "venv" ]; then
    source venv/bin/activate
elif [ -d "../venv" ]; then
    source ../venv/bin/activate
fi

# Run weekly update for 2025 season
echo "Running weekly ETL update for 2025 NFL season..."
python jobs/run_weekly_update.py

# Compute features after loading new data
echo "Computing derived features..."
python jobs/compute_features_job.py || echo "Warning: Feature computation had issues"

# Compute betting statistics
echo "Computing betting statistics..."
python jobs/compute_betting_stats.py || echo "Warning: Betting stats computation had issues"

# Note: Projections are generated on-demand via API using ML models

# Verify data integrity
echo "Verifying data..."
python jobs/verify_data.py

echo "================================"
echo "Tuesday ETL Cron Job Completed"
echo "Date: $(date)"
echo "================================"

