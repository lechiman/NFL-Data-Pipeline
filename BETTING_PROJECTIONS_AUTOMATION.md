# Betting & Projections Data - Automation Guide

**Last Updated:** October 23, 2025

---

## ✅ Status: FULLY AUTOMATED

Both betting statistics and ML-based projections are now automated and up to date.

---

## 📊 What's Automated

### 1. **Betting Statistics** (Automated Weekly)

**What it does:**

- Calculates hit rates for all betting props (passing, rushing, receiving)
- Computes consistency scores and boom/bust rates
- Updates averages for all statistical categories
- Tracks TD rates and combo props

**Schedule:** Every Tuesday at 8:00 AM UTC (part of main ETL)

**Current Status:**

- ✅ **471 player-season records** computed for 2025
- ✅ Updated automatically after each week's data load
- ✅ Includes all major prop bets (yards, receptions, TDs)

**Prop Types Covered:**

- **Passing:** Yards (150+, 200+, 250+, 300+), TDs, Completions, INTs
- **Rushing:** Yards (25+, 50+, 75+, 100+)
- **Receiving:** Yards (25+, 50+, 75+, 100+), Receptions
- **Touchdowns:** Anytime TD, 2+ TDs, Total TDs
- **Fantasy:** PPR points thresholds (10+, 15+, 20+)
- **Combos:** Rush+Rec yards, Pass+Rush yards

**Data Fields:**

- Hit rates (% of games threshold was reached)
- Season averages
- Consistency score (inverse of coefficient of variation)
- Boom rate (games with 20+ fantasy points)
- Bust rate (games with <5 fantasy points)

### 2. **ML Projections** (On-Demand via API)

**What it does:**

- Generates real-time player projections using trained ML models
- Uses XGBoost and Ridge regression models
- Provides confidence intervals
- Includes matchup context and recent form

**How it works:**

- Projections are **generated on-demand** when API is called
- No pre-computation needed (always fresh!)
- Uses trained models stored in `worker/ml/models/`

**Current Models:**

- ✅ WR receiving yards (XGBoost, Ridge, Ensemble)
- ✅ RB rushing yards (XGBoost, Ridge, Ensemble)
- ✅ TE receiving yards (XGBoost, Ridge, Ensemble)

**API Endpoints:**

```bash
# Get projections for a specific week
GET /api/v1/projections?week=8&season=2025&position=WR&model_type=xgboost

# Explain a specific projection
GET /api/v1/projections/explain/{player_id}/{game_id}?model_type=xgboost

# Get model performance metrics
GET /api/v1/projections/performance
```

**Features Used:**

- Rolling stats (3-game, 5-game averages)
- Opponent defense rankings (DVP)
- Team pace and pass rate
- Usage metrics (target share, route participation)
- Trend analysis (slope, volatility)
- Game environment (home/away, weather, Vegas lines)

---

## 🔄 Automation Flow

### Every Tuesday (8:00 AM UTC):

```
1. Weekly ETL Update
   ↓
   Fetch latest game data, player stats
   ↓
2. NextGen Stats Enrichment (3:00 AM)
   ↓
   Add air yards, yards after catch
   ↓
3. Betting Stats Computation [NEW!]
   ↓
   Calculate all prop hit rates and averages
   ↓
4. Data Ready!
   ↓
   Betting page shows updated stats
   Projections API uses latest data
```

### When Users Request Projections:

```
API Request → Load ML Model → Build Features → Generate Prediction → Return with Context
```

---

## 📈 Betting Page Features

The betting page (`/betting`) now shows:

- **Hit Rates:** % of games player hit each prop threshold
- **Averages:** Season-to-date averages for all stats
- **Consistency:** How reliable is this player week-to-week
- **Boom/Bust:** Ceiling and floor percentages
- **Trend Analysis:** Recent form indicators

**Example Metrics:**

- "Tyreek Hill goes OVER 75.5 yards in 71% of games"
- "Anytime TD hit rate: 45%"
- "Average receiving yards: 89.3"
- "Consistency score: 82/100"

---

## 🎯 Projections Page Features

The projections page (`/projections`) provides:

- **ML-Based Predictions:** XGBoost/Ridge model predictions
- **Confidence Intervals:** 80% confidence range
- **Matchup Context:**
  - Opponent defense ranking
  - Recent defensive performance
  - Home/away splits
- **Recent Form:**
  - Last 3 games performance
  - Trending up/down indicators
- **Usage Filters:**
  - Snap share thresholds
  - Target/route participation minimums
  - Removes low-usage players

**Model Performance:**

- MAE (Mean Absolute Error): ~15-20 yards
- R² Score: ~0.35-0.45
- Trained on 2022-2024 data
- Weekly backtesting results available

---

## 🛠️ Manual Updates (If Needed)

### Update Betting Stats Only:

```bash
cd worker
python jobs/compute_betting_stats.py
```

### Test Projections API:

```bash
# Start API server first
cd api
uvicorn main:app --reload

# Then test
curl "http://localhost:8000/api/v1/projections?week=8&season=2025&position=WR"
```

### Check Betting Stats Data:

```bash
sqlite3 api/sports_analytics.db "
SELECT
    p.name,
    pbs.games_played,
    pbs.avg_rec_yards,
    pbs.rec_yards_over_50,
    pbs.anytime_td_rate,
    pbs.consistency_score
FROM player_betting_stats pbs
JOIN players p ON pbs.player_id = p.player_id
WHERE pbs.season = 2025
ORDER BY pbs.avg_rec_yards DESC
LIMIT 20;
"
```

---

## 📊 Database Tables

### Betting Stats Table: `player_betting_stats`

**Columns:**

- `player_id`, `season` (primary key)
- `games_played`
- Passing props: `pass_yards_over_X`, `pass_td_X_plus`, `pass_cmp_X_plus`, `ints_X_plus`
- Rushing props: `rush_yards_over_X`
- Receiving props: `rec_yards_over_X`, `receptions_over_X`
- TD props: `anytime_td_rate`, `two_plus_td_rate`, `total_td_rate`
- Combo props: `rush_rec_yards_combined`, `pass_rush_yards_combined`
- Fantasy props: `fantasy_over_X_rate`
- Averages: `avg_rec_yards`, `avg_receptions`, `avg_rush_yards`, etc.
- Metrics: `consistency_score`, `boom_rate`, `bust_rate`
- Timestamps: `created_at`, `updated_at`

### Models Directory: `worker/ml/models/`

**Model Files (per position):**

- `{POSITION}_yards_xgboost_model.pkl`
- `{POSITION}_yards_xgboost_scaler.pkl`
- `{POSITION}_yards_xgboost_metadata.json`
- Similar files for Ridge and Ensemble models

**Positions:** WR, RB, TE (QB coming soon)

---

## 🔍 Monitoring & Verification

### Check Betting Stats Are Current:

```bash
sqlite3 api/sports_analytics.db "
SELECT
    'Total Records: ' || COUNT(*) as stat
FROM player_betting_stats
WHERE season = 2025
UNION ALL
SELECT 'Last Updated: ' || MAX(updated_at)
FROM player_betting_stats;
"
```

### Expected Output:

```
Total Records: 471
Last Updated: 2025-10-23 21:05:33
```

### Verify Models Exist:

```bash
ls -lh worker/ml/models/*_xgboost_model.pkl
```

### Check Model Performance:

```bash
# Via API (when server is running)
curl http://localhost:8000/api/v1/projections/performance | jq
```

---

## 📝 Integration with Tuesday Cron

The Tuesday ETL now includes betting stats:

```bash
# From worker/cron/tuesday-etl-cron.sh:

1. Run weekly update (games, player stats, odds, weather)
2. Compute features (rolling stats, trends) [Has schema issues]
3. Compute betting statistics ← NEW!
4. Verify data integrity
```

**Betting stats computation time:** ~2 seconds for all players

---

## 🎓 How Betting Stats Are Calculated

### Example: Receiving Yards Over 50

```python
games_over_50 = sum(1 for game in player_games if game.rec_yards >= 50)
hit_rate = (games_over_50 / total_games) * 100
```

### Example: Consistency Score

```python
avg_fantasy = sum(fantasy_points) / games_played
std_dev = calculate_std_dev(fantasy_points, avg_fantasy)
consistency = 100 - min((std_dev / avg_fantasy) * 100, 100)
```

Higher consistency = more predictable performance

---

## 🚀 Future Enhancements

Potential additions:

1. **More Positions:** Add QB projections
2. **More Prop Types:**
   - First TD scorer probability
   - Longest reception/rush
   - 2+ rec TDs (separate from rush TDs)
3. **Advanced Filters:**
   - Weather-based adjustments
   - Injury-adjusted projections
   - Vegas line correlations
4. **Model Updates:**
   - Retrain models weekly with new data
   - Add deep learning models
   - Ensemble optimization
5. **Alerts:**
   - High-value prop alerts
   - Model confidence warnings
   - Injury impact notifications

---

## 📖 API Usage Examples

### Get WR Projections for Week 8:

```bash
curl -X GET "http://localhost:8000/api/v1/projections?week=8&season=2025&position=WR&model_type=xgboost"
```

**Response:**

```json
{
  "projections": [
    {
      "player_name": "Tyreek Hill",
      "position": "WR",
      "team_abbr": "MIA",
      "opponent_abbr": "BUF",
      "is_home": true,
      "projected_yards": 87.3,
      "confidence_interval_lower": 62.1,
      "confidence_interval_upper": 112.5,
      "model_type": "xgboost",
      "recent_form": {...},
      "matchup_context": {...}
    }
  ],
  "week": 8,
  "season": 2025,
  "total": 50
}
```

### Get Betting Stats via API:

```bash
curl -X GET "http://localhost:8000/api/v1/players/{player_id}/betting-stats?season=2025"
```

---

## ⚠️ Important Notes

### Betting Stats:

- ✅ Fully automated (updates every Tuesday)
- ✅ No manual intervention needed
- ✅ Based on actual game results (not predictions)
- ✅ Updated after each week's data load

### Projections:

- ✅ Generated on-demand (always fresh!)
- ✅ Uses latest player/team data automatically
- ⚠️ Requires API server to be running
- ℹ️ Models trained on 2022-2024 data (retrain seasonally)

### Data Disclaimers:

- For educational and informational purposes only
- Not financial or betting advice
- Past performance doesn't guarantee future results
- Models have inherent uncertainty (confidence intervals provided)

---

## 🔗 Related Files

- **Betting Stats Job:** `worker/jobs/compute_betting_stats.py`
- **Projection Service:** `api/app/services/enhanced_projection_service.py`
- **API Routes:** `api/app/routers/v1/projections.py`
- **Cron Script:** `worker/cron/tuesday-etl-cron.sh`
- **Models Directory:** `worker/ml/models/`
- **Feature Engineering:** `worker/ml/feature_engineering.py`

---

## 📞 Quick Reference

### Check betting stats are current:

```bash
./check_automation_status.sh
```

### Manually update betting stats:

```bash
cd worker && python jobs/compute_betting_stats.py
```

### View betting stats logs:

```bash
tail -50 worker/logs/betting_stats.log
```

### Start API for projections:

```bash
cd api && uvicorn main:app --reload
```

---

**Status:** ✅ Betting stats automated | ✅ Projections API ready  
**Last Data Update:** October 23, 2025  
**Next Automated Update:** Tuesday, October 29, 2025 at 8:00 AM UTC





