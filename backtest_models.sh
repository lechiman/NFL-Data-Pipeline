#!/bin/bash
# Script to backtest trained ML models

set -e

echo "======================================"
echo "Backtesting ML Models"
echo "======================================"
echo ""

# Navigate to worker directory
cd "$(dirname "$0")/worker"

# Check if models exist
if [ ! -d "ml/models" ] || [ -z "$(ls -A ml/models)" ]; then
    echo "❌ No models found. Train models first with: ./train_ml_models.sh"
    exit 1
fi

# Run backtests
echo "📊 Running backtests..."
echo ""

python3 ml/backtest.py \
    --test-season 2024 \
    --min-week 10 \
    --max-week 17 \
    --model-dir models \
    --output-dir backtest_results \
    "$@"

echo ""
echo "======================================"
echo "✓ Backtest Complete!"
echo "======================================"
echo ""
echo "Results saved to: worker/ml/backtest_results/"
echo ""
echo "View model performance at: http://localhost:3000/projections/models"
echo ""

