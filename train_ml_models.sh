#!/bin/bash
# Script to train ML models for projections

set -e

echo "======================================"
echo "Training ML Models for Projections"
echo "======================================"
echo ""

# Navigate to worker directory
cd "$(dirname "$0")/worker"

# Install ML dependencies if needed
if ! python3 -c "import lightgbm" 2>/dev/null; then
    echo "📦 Installing ML dependencies..."
    pip3 install -q lightgbm scikit-learn xgboost matplotlib
    echo "✓ Dependencies installed"
    echo ""
fi

# Train models
echo "🤖 Training models..."
echo ""

python3 ml/train_advanced_models.py \
    --season 2025 \
    --min-week 6 \
    --max-week 17 \
    --output-dir models \
    "$@"

echo ""
echo "======================================"
echo "✓ Training Complete!"
echo "======================================"
echo ""
echo "Models saved to: worker/ml/models/"
echo ""
echo "Next steps:"
echo "  1. Run backtests: ./backtest_models.sh"
echo "  2. View projections: http://localhost:3000/projections"
echo ""

