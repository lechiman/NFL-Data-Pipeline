# 🗺️ Post-Deployment Roadmap: Vegas Lines & Weather Integration

**Last Updated:** October 22, 2025  
**Current Status:** ✅ **Vegas Lines & Weather DEPLOYED & VALIDATED**

---

## 📊 Current State

### ✅ **Completed (Phase 1 & 2)**

#### Phase 1: Vegas Lines Integration

- ✅ **ESPN Hidden API integration** - Spread, O/U, implied totals, moneylines
- ✅ **Database schema** - All columns migrated via Alembic
- ✅ **Feature engineering** - 5 Vegas features integrated into ML pipeline
- ✅ **Data coverage** - 99.6% Vegas lines for 2024 season
- ✅ **Automated enrichment** - Weekly ETL pipeline includes Vegas data
- ✅ **API endpoints** - `/v1/projections/game-environment` endpoint
- ✅ **Web UI** - GameEnvironmentBadge component displaying Vegas lines

#### Phase 2: Weather Data Integration

- ✅ **NOAA Weather.gov API** - Wind, temperature, precipitation
- ✅ **Stadium data** - All 32 NFL stadiums with coordinates and dome detection
- ✅ **Database schema** - Weather columns migrated
- ✅ **Feature engineering** - 4 weather features integrated
- ✅ **Data coverage** - 100% weather data (domes auto-detected)
- ✅ **Automated enrichment** - Integrated into weekly ETL
- ✅ **Web UI** - Weather badges with adverse condition warnings

#### Phase 3: A/B Testing & Validation

- ✅ **A/B testing framework** - `worker/ml/ab_test_vegas_features.py`
- ✅ **Comprehensive test** - 2,265 predictions tested (WR, RB, TE)
- ✅ **Validation results** - **+14.8% MAE improvement confirmed**
- ✅ **Documentation** - Full reports and summary generated
- ✅ **README update** - Validation results highlighted

### 📈 **Performance Gains (Validated)**

| Metric                    | Improvement               | Status                         |
| ------------------------- | ------------------------- | ------------------------------ |
| MAE (Mean Absolute Error) | **+14.8%**                | ✅ Predictions ~3 yards closer |
| RMSE                      | **+8.1%**                 | ✅ Reduced error variance      |
| R² (Model Quality)        | **+37.2%**                | ✅ Explains much more variance |
| TE Position               | **+23.1% MAE, +53.1% R²** | ✅ Best improvement            |
| 10-yard accuracy          | **+7-21pp**               | ✅ Real-world impact           |

---

## 🎯 **Next Steps Roadmap**

### **Immediate Actions (Week 1)** - 📅 **THIS WEEK**

#### 1. ✅ Monitor Production Performance

**Status:** 🟡 In Progress  
**Owner:** Data Team  
**Priority:** HIGH

**Tasks:**

- [ ] Track predictions on upcoming week (Week 11+)
- [ ] Compare predicted vs actual results
- [ ] Monitor data coverage endpoint daily
- [ ] Set up alerts for <80% Vegas coverage

**Commands:**

```bash
# Daily monitoring
curl "http://localhost:8000/v1/projections/monitoring/data-coverage"

# Weekly A/B test after games complete
./run_ab_test.sh 2024 11 11

# Verify data enrichment
python3 worker/jobs/verify_enrichment.py
```

**Success Criteria:**

- Data coverage stays >95%
- Predictions maintain +10% MAE improvement
- No enrichment failures in logs

---

#### 2. ⬜ Add User-Facing Documentation

**Status:** 🔴 Not Started  
**Owner:** Frontend Team  
**Priority:** MEDIUM  
**Effort:** 2 hours

**Tasks:**

- [ ] Add "Vegas-informed prediction" badge/tooltip in UI
- [ ] Create help modal explaining Vegas features (+14.8% accuracy)
- [ ] Show weather warnings for adverse conditions
- [ ] Add feature importance tooltips (top drivers)

**Implementation Ideas:**

```typescript
// web/app/projections/page.tsx
<Tooltip content="This projection uses Vegas lines and weather data,
                   improving accuracy by 14.8% on average">
  <Badge>🎲 Vegas-Enhanced</Badge>
</Tooltip>

// Show top prediction drivers
<FeatureDrivers>
  • High implied total (28.5 pts) → More volume expected
  • Favorable DVP matchup
  • Strong recent form
</FeatureDrivers>
```

**Files to Update:**

- `web/app/projections/page.tsx`
- `web/components/game-environment-badge.tsx`
- Create: `web/components/prediction-explainer.tsx`

---

#### 3. ⬜ Backtest on Historical Seasons

**Status:** 🔴 Not Started  
**Owner:** ML Team  
**Priority:** MEDIUM  
**Effort:** 1 hour

**Tasks:**

- [ ] Run A/B test on 2023 full season
- [ ] Run A/B test on 2022 full season
- [ ] Compare year-over-year consistency
- [ ] Document multi-season results

**Commands:**

```bash
# Test 2023 season
./run_ab_test.sh 2023 1 17

# Test 2022 season
./run_ab_test.sh 2022 1 17

# Compare results
cat worker/ml/ab_test_results/ab_test_2023_*.md
cat worker/ml/ab_test_results/ab_test_2022_*.md
```

**Expected Results:**

- 2023: +12-16% MAE improvement (similar to 2024)
- 2022: +10-15% MAE improvement
- Consistent improvement across seasons validates approach

---

### **Short-term Improvements (Weeks 2-4)** - 📅 **NEXT MONTH**

#### 4. ⬜ Optimize TE Model (Priority #1)

**Status:** 🔴 Not Started  
**Owner:** ML Team  
**Priority:** HIGH  
**Effort:** 8 hours

**Why:** TEs showed **BEST improvement** (+23.1% MAE, +53.1% R²)

**Tasks:**

- [ ] Analyze TE-specific feature importance
- [ ] Test TE-specific feature interactions
- [ ] Separate blocking vs receiving TE profiles
- [ ] Train position-specific ensemble for TEs
- [ ] A/B test TE optimizations

**Feature Ideas:**

```python
# worker/ml/feature_engineering.py - TE-specific features

# Game script sensitivity
features['te_game_script'] = implied_total * tight_coverage_rate

# Red zone opportunities (TEs excel here)
features['te_redzone_target_rate'] = redzone_targets / total_redzone_plays

# Blocking vs receiving profile
features['te_receiving_snap_pct'] = receiving_snaps / total_snaps

# Opponent TE defense
features['opponent_te_dvp_specific'] = dvp_vs_tight_ends
```

**Success Criteria:**

- TE MAE improves to +25%
- TE R² reaches 0.50+
- No degradation in WR/RB performance

---

#### 5. ⬜ Test Feature Interactions

**Status:** 🔴 Not Started  
**Owner:** ML Team  
**Priority:** MEDIUM  
**Effort:** 4 hours

**Tasks:**

- [ ] Test Vegas × Usage interactions
- [ ] Test Weather × Position interactions
- [ ] Test Pace × Implied Total interactions
- [ ] Add top 5 interactions to feature set
- [ ] Retrain models with new features

**Interaction Examples:**

```python
# worker/ml/feature_engineering.py - Add interaction features

# Vegas + Usage (high-volume games favor target share)
features['vegas_usage_signal'] = implied_total * avg_target_share

# Pace + Game Total (fast-paced high-scoring games)
features['pace_scoring_environment'] = team_pace * over_under

# Weather + Passing (wind affects passing more)
features['weather_passing_impact'] = wind_speed * (1 - is_dome) * is_pass_position

# Spread + Usage (blowouts change usage patterns)
features['garbage_time_risk'] = abs(spread) * is_wr  # WRs get more targets when trailing

# Opponent strength + Implied total
features['game_quality'] = opponent_dvp_rank * implied_plays
```

**Testing:**

```bash
# After adding features, retrain
cd worker/ml
python3 train_advanced_models.py --positions WR RB TE

# Test improvement
./run_ab_test.sh 2024 1 10
```

---

#### 6. ⬜ Tighten Confidence Intervals

**Status:** 🔴 Not Started  
**Owner:** ML Team  
**Priority:** LOW  
**Effort:** 2 hours

**Why:** With improved accuracy, we can provide tighter confidence bounds

**Tasks:**

- [ ] Update confidence interval calculation
- [ ] Use new RMSE values from A/B test
- [ ] Provide position-specific intervals
- [ ] Show narrower ranges in UI

**Implementation:**

```python
# api/app/services/enhanced_projection_service.py

# OLD (conservative):
residual_std = model_data["metadata"].get("train_rmse", prediction * 0.3)
lower_bound = max(0, prediction - 1.28 * residual_std)  # 80% CI
upper_bound = prediction + 1.28 * residual_std

# NEW (using validated RMSE):
# WR: RMSE = 28.45 (from A/B test)
# RB: RMSE = 27.41
# TE: RMSE = 19.38

position_rmse = {
    "WR": 28.45,
    "RB": 27.41,
    "TE": 19.38,
    "QB": 35.0  # Estimate
}

residual_std = position_rmse.get(position, prediction * 0.3)
lower_bound = max(0, prediction - 1.28 * residual_std)  # Tighter!
upper_bound = prediction + 1.28 * residual_std
```

---

### **Medium-term Enhancements (Months 2-3)** - 📅 **NEXT QUARTER**

#### 7. ⬜ Line Movement Tracking

**Status:** 🔴 Not Started  
**Owner:** Data Team  
**Priority:** HIGH  
**Effort:** 12 hours

**Why:** Line movements indicate sharp money, injuries, or public betting

**Implementation Plan:**

**Phase 1: Data Collection (Week 1)**

```python
# worker/providers/line_movement_provider.py
class LineMovementProvider:
    """Track Vegas line changes over time."""

    def track_line_movement(self, game_id: int):
        """
        Poll ESPN API for line changes.
        Store: timestamp, spread, over_under, moneyline
        """
        pass
```

**Database Schema:**

```sql
CREATE TABLE line_movements (
    id SERIAL PRIMARY KEY,
    game_id INTEGER REFERENCES games(game_id),
    timestamp TIMESTAMP NOT NULL,
    spread FLOAT,
    over_under FLOAT,
    home_moneyline INTEGER,
    away_moneyline INTEGER,
    source VARCHAR(50) DEFAULT 'ESPN',
    created_at TIMESTAMP DEFAULT NOW()
);

-- Track line movement magnitude
CREATE INDEX idx_line_movements_game ON line_movements(game_id, timestamp);
```

**Phase 2: Feature Engineering (Week 2)**

```python
# Add to feature_engineering.py
def calculate_line_movement_features(game_id: int) -> Dict[str, float]:
    """
    Calculate line movement signals.

    Features:
    - spread_movement: Points moved (positive = home getting stronger)
    - total_movement: O/U change (positive = higher scoring expected)
    - movement_velocity: Rate of change (sharp vs public money)
    - reverse_line_movement: Line moves opposite to public betting
    """
    movements = get_line_movements(game_id)

    if len(movements) < 2:
        return default_features()

    initial_spread = movements[0].spread
    current_spread = movements[-1].spread

    return {
        'spread_movement': current_spread - initial_spread,
        'total_movement': movements[-1].over_under - movements[0].over_under,
        'movement_velocity': calculate_velocity(movements),
        'sharp_money_indicator': detect_sharp_action(movements)
    }
```

**Phase 3: Cron Job (Week 3)**

```bash
# cron/line_movement_tracker.sh
# Run every 4 hours starting Tuesday morning

0 8,12,16,20 * * 2-6 /path/to/worker/jobs/track_line_movements.py
```

**Expected Impact:**

- +2-3% additional MAE improvement
- Early injury detection via line moves
- Sharp money correlation with outcomes

---

#### 8. 🏥 **Injury Data Integration** (Next High-Value Feature)

**Status:** 🔴 Not Started  
**Owner:** Data Team  
**Priority:** HIGH  
**Effort:** 16 hours

**Why:** Expected similar impact to Vegas lines (+10-15% improvement)

**Data Source Decision Matrix:**

| Source               | Cost      | Coverage  | Update Speed   | Recommendation    |
| -------------------- | --------- | --------- | -------------- | ----------------- |
| **ESPN Hidden API**  | 🆓 Free   | Good      | Fast (hourly)  | ✅ **START HERE** |
| **NFL.com Scraping** | 🆓 Free   | Official  | Medium (daily) | Backup            |
| **SportRadar**       | 💰 $99/mo | Excellent | Real-time      | Future upgrade    |

**Implementation Plan:**

**Phase 1: ESPN Injury API (Week 1)**

```python
# worker/providers/injury_provider.py
class InjuryProvider:
    """Fetch injury reports from ESPN."""

    base_url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl"

    def get_team_injuries(self, team_id: int, week: int) -> List[Dict]:
        """
        Get current injury report for team.

        Returns:
            [{
                'player_id': 123,
                'player_name': 'Player Name',
                'status': 'Questionable',  # Out/Doubtful/Questionable
                'injury_type': 'Hamstring',
                'updated_at': '2024-10-20T10:00:00'
            }]
        """
        url = f"{self.base_url}/teams/{team_id}/injuries"
        response = self._fetch(url)
        return self._parse_injuries(response)
```

**Database Schema:**

```sql
CREATE TABLE player_injuries (
    id SERIAL PRIMARY KEY,
    player_id INTEGER REFERENCES players(player_id),
    game_id INTEGER REFERENCES games(game_id),
    week INTEGER NOT NULL,
    season INTEGER NOT NULL,
    status VARCHAR(20) NOT NULL,  -- Out/Doubtful/Questionable/Probable
    injury_type VARCHAR(100),
    practice_wed VARCHAR(20),  -- DNP/Limited/Full
    practice_thu VARCHAR(20),
    practice_fri VARCHAR(20),
    game_status VARCHAR(20),  -- Active/Inactive
    updated_at TIMESTAMP NOT NULL,
    created_at TIMESTAMP DEFAULT NOW()
);

CREATE INDEX idx_injuries_player_week ON player_injuries(player_id, week, season);
CREATE INDEX idx_injuries_game ON player_injuries(game_id);
```

**Phase 2: Feature Engineering (Week 2)**

```python
# Add to feature_engineering.py
def build_injury_features(player_id: int, game_id: int) -> Dict[str, float]:
    """
    Calculate injury-related features.

    Player-level:
    - is_injured: 0/1 (any designation)
    - injury_severity: 0-3 (None/Questionable/Doubtful/Out)
    - practice_participation: 0-1 (DNP=0, Limited=0.5, Full=1)

    Team-level:
    - teammate_injuries: Count of key player injuries
    - ol_injuries: Offensive line injuries (critical for QB/RB)
    - target_competition_injured: Competing receivers out

    Opportunity adjustments:
    - expected_target_boost: +X targets if WR1 is out
    - expected_touch_boost: +X carries if RB1 is out
    """
    injury = get_player_injury(player_id, game_id)
    team_injuries = get_team_injuries(player_id, game_id)

    return {
        'is_injured': 1 if injury else 0,
        'injury_severity': map_status_to_severity(injury.status if injury else None),
        'practice_score': calculate_practice_score(injury),
        'teammate_key_injuries': count_key_injuries(team_injuries),
        'ol_injury_count': count_ol_injuries(team_injuries),
        'target_share_boost': estimate_target_boost(player_id, team_injuries),
    }
```

**Phase 3: ETL Integration (Week 3)**

```python
# worker/jobs/fetch_injury_reports.py
def fetch_weekly_injuries(season: int, week: int):
    """
    Fetch injury reports for all teams in a given week.

    Run schedule:
    - Wednesday 6 PM ET (after first practice report)
    - Friday 6 PM ET (after final practice report)
    - Saturday 4 PM ET (final updates)
    - Sunday 11 AM ET (inactives announced)
    """
    provider = InjuryProvider()

    for team in all_teams:
        injuries = provider.get_team_injuries(team.team_id, week)
        store_injuries(injuries)

    logger.info(f"Fetched injuries for week {week}: {len(injuries)} total")
```

**Phase 4: Model Retraining & Testing (Week 4)**

```bash
# Retrain models with injury features
python3 worker/ml/train_advanced_models.py

# Test improvement
./run_ab_test.sh 2024 1 10

# Expected: +5-8% additional MAE improvement
```

**Success Criteria:**

- Injury data coverage >90% of games
- +5-8% additional MAE improvement
- Automatic opportunity adjustments (e.g., backup RB when RB1 is out)

---

#### 9. ⬜ Advanced Weather Features

**Status:** 🔴 Not Started  
**Owner:** Data Team  
**Priority:** MEDIUM  
**Effort:** 6 hours

**Current:** Basic weather (wind, temp, precipitation)  
**Enhancement:** Advanced metrics and historical patterns

**New Features:**

```python
# worker/providers/weather_provider.py - Enhancements

def get_advanced_weather(team_abbr: str, game_time: datetime):
    """
    Enhanced weather data.

    New features:
    - humidity: Affects ball grip
    - precipitation_probability: Forecast uncertainty
    - feels_like_temp: Wind chill/heat index
    - visibility: Fog/snow conditions
    - uv_index: Day game sun intensity
    """
    pass

def get_historical_venue_weather(venue: str, month: int):
    """
    Historical weather patterns by venue and month.

    Example: Lambeau Field in December averages 28°F, 12mph winds
    Use for training data enrichment
    """
    pass

# Feature engineering
def calculate_position_weather_impact(position: str, weather: Dict) -> float:
    """
    Position-specific weather adjustments.

    - QBs: High wind = -15% passing yards
    - WRs: High wind = -10% receiving yards, +5% drops
    - RBs: Rain/snow = +5% carries (more running)
    - TEs: Less affected (shorter routes)
    - Kickers: Wind >15mph = -10% FG%
    """
    position_weights = {
        'QB': {'wind': -0.15, 'rain': -0.05},
        'WR': {'wind': -0.10, 'rain': -0.08},
        'RB': {'rain': 0.05, 'cold': -0.03},
        'TE': {'wind': -0.05},  # Less affected
    }

    return calculate_weighted_impact(position_weights[position], weather)
```

**Database Additions:**

```sql
ALTER TABLE games ADD COLUMN humidity INTEGER;
ALTER TABLE games ADD COLUMN feels_like_temp INTEGER;
ALTER TABLE games ADD COLUMN precipitation_probability INTEGER;
ALTER TABLE games ADD COLUMN visibility INTEGER;  -- miles
ALTER TABLE games ADD COLUMN weather_severity_score FLOAT;  -- 0-10 composite
```

---

### **Long-term Research (Months 4-6)** - 📅 **FUTURE**

#### 10. ⬜ Deep Learning Exploration

**Status:** 🔴 Not Started  
**Owner:** ML Research Team  
**Priority:** LOW  
**Effort:** 40+ hours

**Why:** With 50+ features now, deep learning may capture complex interactions

**Approaches to Test:**

**A. Neural Network (Baseline)**

```python
# worker/ml/train_neural_network.py
import tensorflow as tf

def build_nn_model(input_dim: int):
    """
    Deep neural network for player projections.

    Architecture:
    - Input: 50+ features
    - Hidden 1: 128 neurons, ReLU, Dropout(0.3)
    - Hidden 2: 64 neurons, ReLU, Dropout(0.3)
    - Hidden 3: 32 neurons, ReLU
    - Output: 1 neuron (predicted yards)

    Advantages:
    - Can learn non-linear interactions automatically
    - No manual feature engineering needed
    - Scales well with more data
    """
    model = tf.keras.Sequential([
        tf.keras.layers.Dense(128, activation='relu', input_shape=(input_dim,)),
        tf.keras.layers.Dropout(0.3),
        tf.keras.layers.Dense(64, activation='relu'),
        tf.keras.layers.Dropout(0.3),
        tf.keras.layers.Dense(32, activation='relu'),
        tf.keras.layers.Dense(1)  # Output
    ])

    model.compile(optimizer='adam', loss='mse', metrics=['mae'])
    return model
```

**B. LSTM for Temporal Patterns**

```python
def build_lstm_model():
    """
    LSTM for modeling player performance trends.

    Input: Last N games as sequence
    - Game 1: [features]
    - Game 2: [features]
    - ...
    - Game N: [features]

    Output: Next game prediction

    Captures:
    - Hot/cold streaks
    - Momentum effects
    - Seasonal trends
    """
    pass
```

**C. Transformer (Advanced)**

```python
def build_transformer_model():
    """
    Attention-based model for player projections.

    Advantages:
    - Self-attention learns which features matter most
    - Can weight recent games differently
    - Excellent for sequence data

    Challenges:
    - Requires more training data
    - More complex to interpret
    """
    pass
```

**Testing Plan:**

1. Baseline: Train NN on same data as XGBoost
2. A/B test: NN vs XGBoost on holdout set
3. If NN > XGBoost by +3% MAE, deploy ensemble
4. Monitor production performance

**Expected Results:**

- Neural Network: +2-5% improvement over XGBoost
- LSTM: +3-7% if temporal patterns strong
- Transformer: +5-10% (requires more data)

---

#### 11. ⬜ Venue-Specific Modeling

**Status:** 🔴 Not Started  
**Owner:** ML Team  
**Priority:** LOW  
**Effort:** 20 hours

**Why:** Stadium characteristics significantly impact performance

**Venue Categories:**

**Domes (8 stadiums):**

- No weather impact
- Louder (affects QB communication)
- Consistent conditions
- Examples: ATL, DET, IND, LV, LAR, NO, MIN, DAL

**Outdoor - Temperate (16 stadiums):**

- Moderate weather
- Occasional wind/rain
- Examples: PHI, KC, CAR, JAX

**Outdoor - Cold Weather (8 stadiums):**

- Significant winter weather
- Frozen fields
- High wind
- Examples: GB, CHI, BUF, CLE, DEN

**Feature Engineering:**

```python
# Venue-specific features
def build_venue_features(stadium_id: int, month: int):
    """
    Stadium-specific adjustments.

    Features:
    - venue_type: dome/outdoor_temp/outdoor_cold
    - altitude: DEN (5,280 ft) affects kicking
    - surface_type: grass/turf (affects RB performance)
    - crowd_noise: Decibel averages (affects road teams)
    - historical_scoring: Venue-specific O/U trends
    """
    return {
        'is_dome': stadium_id in DOME_STADIUMS,
        'altitude_adjustment': ALTITUDE_MAP[stadium_id],
        'is_turf': SURFACE_TYPE[stadium_id] == 'turf',
        'avg_venue_total': calculate_venue_avg_total(stadium_id),
        'venue_wind_average': calculate_venue_wind(stadium_id, month),
    }
```

**Stadium-Specific Models:**

- Train separate models for dome vs outdoor
- Adjust features based on venue type
- Weight weather features to zero for domes

---

#### 12. ⬜ Real-time Prediction Updates

**Status:** 🔴 Not Started  
**Owner:** Full Stack Team  
**Priority:** LOW  
**Effort:** 30+ hours

**Why:** Information changes rapidly before games (injuries, weather, lines)

**Implementation:**

**Phase 1: Data Streaming**

```python
# worker/streaming/real_time_updater.py
class RealTimeUpdater:
    """
    Stream updates to predictions as data changes.

    Monitors:
    - Vegas line movements (every 15 min)
    - Weather forecast updates (every hour)
    - Injury report changes (continuous)
    - Inactive list (90 min before game)
    """

    def watch_for_updates(self, game_id: int):
        """
        Poll APIs for changes, trigger recalculation if needed.
        """
        while time_until_game > 0:
            if detect_line_movement():
                recalculate_projections(game_id)
                notify_subscribers(game_id)

            sleep(300)  # Check every 5 minutes
```

**Phase 2: WebSocket API**

```python
# api/app/websockets/projection_updates.py
@router.websocket("/ws/projections/{game_id}")
async def projection_updates(websocket: WebSocket, game_id: int):
    """
    Stream projection updates to connected clients.

    Client receives:
    {
        'player_id': 123,
        'updated_projection': 85.3,
        'change_from_original': +3.2,
        'reason': 'Vegas line moved to 51.5',
        'timestamp': '2024-10-20T10:30:00'
    }
    """
    await websocket.accept()

    while True:
        updates = await get_projection_updates(game_id)
        await websocket.send_json(updates)
        await asyncio.sleep(60)
```

**Phase 3: Push Notifications**

```typescript
// web/hooks/use-projection-updates.ts
export function useProjectionUpdates(gameId: number) {
  const [projections, setProjections] = useState([]);

  useEffect(() => {
    const ws = new WebSocket(`ws://localhost:8000/ws/projections/${gameId}`);

    ws.onmessage = (event) => {
      const update = JSON.parse(event.data);
      setProjections((prev) => updateProjections(prev, update));

      // Show toast notification
      toast.info(`${update.player_name} projection updated: ${update.change}`);
    };

    return () => ws.close();
  }, [gameId]);

  return projections;
}
```

**User Experience:**

- Real-time badges showing "Updated 5 min ago"
- Change indicators (+3.2 from original)
- Explanation of why projection changed
- Mobile push notifications for watchlist players

---

## 📊 **Progress Tracking**

### Completed ✅

- [x] Vegas Lines Integration (Phase 1)
- [x] Weather Data Integration (Phase 2)
- [x] A/B Testing & Validation (Phase 3)
- [x] Production Deployment
- [x] Documentation & Reporting

### In Progress 🟡

- [ ] Production Performance Monitoring (Week 1)

### Planned 📅

**This Month:**

- [ ] User-facing documentation (Week 1)
- [ ] Historical backtesting (Week 1)
- [ ] TE model optimization (Weeks 2-3)
- [ ] Feature interactions testing (Week 3)
- [ ] Confidence interval updates (Week 4)

**Next Quarter:**

- [ ] Line movement tracking (Month 2)
- [ ] Injury data integration (Month 2-3)
- [ ] Advanced weather features (Month 3)

**Future:**

- [ ] Deep learning exploration (Month 4-6)
- [ ] Venue-specific modeling (Month 5-6)
- [ ] Real-time updates (Month 6+)

---

## 🎯 **Success Metrics**

### Current Baseline (Post-Vegas/Weather)

- MAE: 17.84 yards (Control: 20.78 yards)
- RMSE: 25.08 yards (Control: 27.20 yards)
- R²: 0.42 (Control: 0.32)

### Target Milestones

**Month 1 Targets:**

- MAE: <17.0 yards (TE optimization)
- R²: >0.44 (feature interactions)
- User satisfaction: >4.5/5 (better explanations)

**Quarter 1 Targets:**

- MAE: <16.0 yards (injury data)
- R²: >0.50 (line movement + injuries)
- Production uptime: >99.5%

**Year 1 Targets:**

- MAE: <15.0 yards (deep learning)
- R²: >0.55 (comprehensive feature set)
- User base: 10x growth

---

## 💡 **Quick Reference**

### Daily Commands

```bash
# Monitor data coverage
curl "http://localhost:8000/v1/projections/monitoring/data-coverage"

# Check enrichment status
python3 worker/jobs/verify_enrichment.py

# View latest A/B test
cat worker/ml/ab_test_results/ab_test_2024_w*.md
```

### Weekly Commands

```bash
# Run A/B test after week completes
./run_ab_test.sh 2024 [WEEK] [WEEK]

# Verify model performance
python3 worker/ml/analyze_feature_importance.py

# Check logs
tail -f worker/logs/*.log
```

### Monthly Commands

```bash
# Retrain models with latest data
./train_ml_models.sh

# Full backtest
./backtest_models.sh

# Generate reports
python3 worker/ml/ab_test_vegas_features.py --season 2024 --start-week 1 --end-week 17
```

---

## 📚 **Related Documentation**

- **A/B Test Results:** [AB_TEST_RESULTS_SUMMARY.md](AB_TEST_RESULTS_SUMMARY.md)
- **Deployment Guide:** [DEPLOYMENT_SUMMARY.md](DEPLOYMENT_SUMMARY.md)
- **Feature Analysis:** [worker/ml/FEATURE_IMPACT_SUMMARY.md](worker/ml/FEATURE_IMPACT_SUMMARY.md)
- **Data Sources:** [ADDITIONAL_DATA_SOURCES.md](ADDITIONAL_DATA_SOURCES.md)
- **Operations Guide:** [OPERATIONS.md](OPERATIONS.md)

---

## 🤝 **Contributing**

When implementing items from this roadmap:

1. **Update Status** - Change 🔴 → 🟡 → ✅
2. **Document Changes** - Update relevant docs
3. **Run Tests** - A/B test all improvements
4. **Update This File** - Keep roadmap current

---

**Last Updated:** October 22, 2025  
**Next Review:** Weekly (Mondays)  
**Owner:** ML & Data Teams

---

_This roadmap is a living document. Update it as priorities shift and new opportunities emerge._
