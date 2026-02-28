#!/bin/bash

# Run A/B Test for Vegas Lines & Weather Features
# Compares predictions with and without Vegas/weather features

set -e

echo "════════════════════════════════════════════════════════════════"
echo "          A/B TEST: Vegas Lines & Weather Features"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Default values
SEASON=${1:-2024}
START_WEEK=${2:-1}
END_WEEK=${3:-10}

echo "Configuration:"
echo "  Season: $SEASON"
echo "  Weeks: $START_WEEK to $END_WEEK"
echo ""
echo "This will compare predictions with and without Vegas/weather features."
echo "Press Ctrl+C to cancel, or wait 3 seconds to continue..."
sleep 3

echo ""
echo "Running A/B test..."
echo "────────────────────────────────────────────────────────────────"

# Run the A/B test (set PYTHONPATH for imports)
PYTHONPATH="$(pwd):$(pwd)/api:$(pwd)/worker" python3 worker/ml/ab_test_vegas_features.py \
    --season $SEASON \
    --start-week $START_WEEK \
    --end-week $END_WEEK \
    --positions WR RB TE

echo ""
echo "════════════════════════════════════════════════════════════════"
echo "                    A/B TEST COMPLETE!"
echo "════════════════════════════════════════════════════════════════"
echo ""
echo "Results saved to:"
echo "  📄 worker/ml/ab_test_results/ab_test_${SEASON}_w${START_WEEK}-${END_WEEK}.md"
echo "  📊 worker/ml/ab_test_results/ab_test_${SEASON}_w${START_WEEK}-${END_WEEK}.json"
echo ""
echo "View the report:"
echo "  cat worker/ml/ab_test_results/ab_test_${SEASON}_w${START_WEEK}-${END_WEEK}.md"
echo ""
echo "════════════════════════════════════════════════════════════════"

