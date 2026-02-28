# Projections Quick Start Guide

## 🎯 Overview

The projections system now uses advanced ML models with 50+ features to predict player performance. This guide will help you get started quickly.

---

## 🚀 Quick Start (3 Steps)

### Step 1: Train Models

```bash
./train_ml_models.sh
```

This will:

- Build training dataset from 2025 season (weeks 6-17)
- Train 4 model types per position (Ridge, XGBoost, LightGBM, Ensemble)
- Train for all 4 positions (QB, RB, WR, TE)
- Save 16 total models to `worker/ml/models/`
- Takes 5-15 minutes depending on data size

### Step 2: View Projections

Visit: **http://localhost:3000/projections**

- Select week (e.g., Week 10)
- Select season (2025)
- Filter by position (optional)
- Choose model type (XGBoost recommended)
- Click "Get Projections"

### Step 3: Check Model Performance

Visit: **http://localhost:3000/projections/models**

See training metrics, cross-validation scores, and backtest results for all models.

---

## 📊 Understanding the Output

### Projection Fields

- **Projected Yards**: Main prediction (receiving for WR/TE, rushing for RB, passing for QB)
- **Confidence Interval**: 80% confidence range (e.g., 45-75 yards)
- **Recent Form**: Last 3 games performance
- **Model Type**: Which model made the prediction
- **Prediction Quality**:
  - `ml_model`: Real ML prediction ✅
  - `mock`: Fallback to simple average ⚠️

### Model Performance Metrics

- **MAE** (Mean Absolute Error): Average error in yards (lower is better)

  - Excellent: < 12 yards
  - Good: 12-18 yards
  - Fair: 18-25 yards
  - Poor: > 25 yards

- **R²** (R-Squared): How much variance is explained (higher is better)

  - Excellent: > 0.50
  - Good: 0.40-0.50
  - Fair: 0.30-0.40
  - Poor: < 0.30

- **CV MAE/RMSE**: Cross-validation metrics (better estimate of real performance)

---

## 🎓 Advanced Usage

### Training with Hyperparameter Tuning

```bash
./train_ml_models.sh --tune
```

- Slower (30-60 minutes)
- Finds optimal model parameters
- Can improve MAE by 5-15%
- Recommended for production use

### Custom Training Period

```bash
./train_ml_models.sh --season 2024 --min-week 8 --max-week 17
```

### Backtesting Models

```bash
./backtest_models.sh
```

Tests models on 2024 Week 10-17 data to see how they would have performed.

Results saved to `worker/ml/backtest_results/`:

- JSON files with metrics
- PNG plots (predicted vs actual, residuals, calibration)

---

## 📈 Model Selection Guide

### Choose Your Model Type

| Model        | Speed       | Accuracy         | Use Case                      |
| ------------ | ----------- | ---------------- | ----------------------------- |
| **Ridge**    | ⚡⚡⚡ Fast | ⭐⭐ Good        | Quick baseline, interpretable |
| **XGBoost**  | ⚡⚡ Medium | ⭐⭐⭐ Excellent | **Recommended default**       |
| **LightGBM** | ⚡⚡⚡ Fast | ⭐⭐⭐ Excellent | Large datasets, often best    |
| **Ensemble** | ⚡ Slow     | ⭐⭐⭐⭐ Best    | High stakes, maximum accuracy |

**Recommendation**: Start with **XGBoost**. Try **Ensemble** for important decisions.

---

## 💡 Tips & Best Practices

### 1. **Confidence Intervals Matter**

- Wide interval (e.g., 30-90 yards) = High uncertainty
- Narrow interval (e.g., 55-70 yards) = More confident prediction
- Use wider intervals for decision-making (be conservative)

### 2. **Context is Key**

- Check recent form stats
- Consider opponent DVP (defense vs position)
- Look at team pace and implied plays
- Don't ignore injury reports!

### 3. **Model Quality Indicator**

- Green `ml_model` badge = Real ML prediction
- Yellow `mock` badge = Fallback to average (less reliable)
- If seeing mostly `mock`, retrain models

### 4. **Position-Specific Considerations**

**WR/TE:**

- Target volume is king (check avg_targets_l3)
- Opponent pass defense matters
- Snap share and route participation critical

**RB:**

- Carry volume most important
- Game script implications (favored teams run more)
- Red zone touch share for TDs

**QB:**

- Team pace and pass rate
- Opponent pass defense
- Home/away splits significant

### 5. **When to Retrain**

- Every 4-6 weeks during season
- After major trades/injuries
- If predictions seem off
- When new data available

---

## 🔧 Troubleshooting

### "No models found" Error

**Solution:**

```bash
./train_ml_models.sh
```

Wait for training to complete.

### All Predictions Show "mock" Quality

**Possible Causes:**

1. Models not trained yet
2. Feature engineering failed
3. Database column mismatches

**Solution:**

```bash
# Check if models exist
ls worker/ml/models/

# If empty, train models
./train_ml_models.sh

# Check API logs for errors
tail -f api_server.log
```

### Predictions Seem Inaccurate

1. Check model performance metrics
2. Run backtests to see historical accuracy
3. Retrain with more recent data
4. Try different model types (ensemble usually best)

### Installation Issues

**Missing LightGBM:**

```bash
pip install lightgbm
```

**Missing XGBoost:**

```bash
pip install xgboost
```

**All ML Dependencies:**

```bash
pip install -r worker/ml/requirements-ml.txt
```

---

## 📚 API Usage

### Get Projections

```bash
curl "http://localhost:8000/v1/projections?week=10&season=2025&position=WR&model_type=xgboost"
```

### Get Model Performance

```bash
curl "http://localhost:8000/v1/projections/models"
```

### Response Format

```json
{
  "projections": [
    {
      "player_id": 12345,
      "player_name": "Justin Jefferson",
      "position": "WR",
      "team_abbr": "MIN",
      "opponent_abbr": "GB",
      "is_home": true,
      "projected_yards": 87.3,
      "confidence_interval_lower": 65.2,
      "confidence_interval_upper": 109.4,
      "model_type": "xgboost",
      "prediction_quality": "ml_model",
      "recent_form": {
        "avg_fantasy_l3": 18.5,
        "avg_targets_l3": 9.3,
        "avg_rec_yards_l3": 92.0
      }
    }
  ],
  "week": 10,
  "season": 2025,
  "total": 1
}
```

---

## 🎯 Feature Reference

### Available Model Types

1. `ridge` - Ridge Regression
2. `xgboost` - XGBoost (default, recommended)
3. `lightgbm` - LightGBM
4. `ensemble` - Weighted ensemble

### Advanced Features Used (50+)

- ✅ Rolling averages (3-game, 5-game)
- ✅ EWMA (recency-weighted)
- ✅ Variance & consistency metrics
- ✅ Momentum indicators
- ✅ Home/away splits
- ✅ Matchup history
- ✅ Rest days
- ✅ Team context
- ✅ Ceiling/floor metrics
- ✅ Opponent DVP
- ✅ Snap share trends
- ✅ Target/touch momentum

---

## 🚨 Important Reminders

1. **Educational Use Only** - Not for betting or financial decisions
2. **Past Performance** - Historical accuracy doesn't guarantee future results
3. **Uncertainty** - All projections have significant margin of error
4. **Context Matters** - Don't ignore injuries, weather, coaching changes
5. **Continuous Improvement** - Models improve with more data

---

## 📞 Need Help?

1. Check `ML_MODELS_ENHANCEMENTS.md` for detailed technical information
2. Review logs: `api_server.log`, `worker/ml/logs/`
3. Verify database has recent data
4. Ensure all dependencies installed

---

## 🎉 What's New

### Version 2.0 (October 2025)

✅ **50+ advanced features** including EWMA, momentum, ceiling/floor  
✅ **4 model types**: Ridge, XGBoost, LightGBM, Ensemble  
✅ **Hyperparameter tuning** for optimal performance  
✅ **Better confidence intervals** based on residual distributions  
✅ **Real ML integration** - no more simple mocks  
✅ **Prediction quality indicators** - know when using real models  
✅ **Cross-validation metrics** - better performance estimates  
✅ **Easy training scripts** - one command to train all models  
✅ **Comprehensive backtesting** - validate on holdout data  
✅ **Enhanced UI** - better model comparison and visualization

---

**Happy Projecting! 🚀📊**
