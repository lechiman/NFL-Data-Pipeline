#!/bin/bash
# Script to enrich player stats with NextGen data

set -e

echo "======================================"
echo "NextGen Stats Enrichment"
echo "======================================"
echo ""

# Get project root
PROJECT_ROOT="$(cd "$(dirname "$0")" && pwd)"

# Navigate to worker directory
cd "$PROJECT_ROOT/worker"

# Set PYTHONPATH to include project root and api directory
export PYTHONPATH="$PROJECT_ROOT:$PROJECT_ROOT/api:$PYTHONPATH"

# Check if nfl-data-py is installed
if ! python3 -c "import nfl_data_py" 2>/dev/null; then
    echo "📦 Installing nfl-data-py..."
    pip3 install --user nfl-data-py
    echo "✓ nfl-data-py installed"
    echo ""
fi

# Run enrichment
echo "🔄 Enriching with NextGen Stats..."
echo ""

python3 jobs/enrich_with_nextgen.py "$@"

echo ""
echo "======================================"
echo "✓ Enrichment Complete!"
echo "======================================"

