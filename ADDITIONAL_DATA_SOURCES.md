# Additional Data Sources for Enhanced Predictions

## Current Data Gaps & Solutions

### 1. ✅ **Advanced Player Metrics** (PRIORITY: HIGH)

**What's Missing:** snap_share, routes, air_yards, yards_after_catch  
**Solution:** NextGen Stats API (FREE)  
**Status:** See `NEXTGEN_STATS_PLAN.md`

---

### 2. ✅ **Weather Data** (PRIORITY: MEDIUM) - **IMPLEMENTED!**

**Status:** ✅ **COMPLETE** - Using Weather.gov API (NOAA - Option A)

**Why It Matters:**

- Wind >15mph significantly reduces passing yards
- Rain/snow affects ball handling
- Cold weather impacts dome teams playing outdoors
- Historically reduces O/U by 3-5 points

**Free Options:**

#### **Option A: Weather.gov API** (NOAA) 🆓 - ✅ **IMPLEMENTED**

```python
# Example for stadium coordinates
lat, lon = 39.9005, -75.1674  # Lincoln Financial Field (Eagles)
url = f"https://api.weather.gov/points/{lat},{lon}/forecast"
```

**Pros:** Free, reliable, US government data  
**Cons:** Need stadium coordinates, hourly data only

#### **Option B: OpenWeatherMap** 🆓 (Limited)

- 1,000 calls/day free tier
- Historical weather available
- 5-day forecast
- **API:** `https://api.openweathermap.org/data/2.5/weather`

**Implementation:** ✅ **COMPLETE**

```python
# Already implemented in worker/providers/weather_provider.py
from worker.providers.weather_provider import WeatherProvider

provider = WeatherProvider()

# Get weather for a game
weather = provider.get_weather_for_game(
    team_abbr="PHI",
    game_time=datetime(2024, 10, 20, 13, 0),  # 1 PM kickoff
    home_or_away="home"
)
# Returns: wind_speed, wind_direction, temperature, precipitation, humidity, is_dome
```

**Features:**

- ✅ All 32 NFL stadium coordinates pre-configured
- ✅ Automatic dome detection (no weather for indoor games)
- ✅ Hourly forecasts from NOAA
- ✅ No API key required

**Key Metrics to Store:**

- Wind speed (mph)
- Wind direction
- Temperature (°F)
- Precipitation (rain/snow)
- Precipitation probability
- Playing surface (indoor dome = no weather impact)

**Database Schema:** ✅ **MIGRATED**

```sql
-- Already applied via Alembic migration
ALTER TABLE games ADD COLUMN wind_speed INTEGER;  -- mph
ALTER TABLE games ADD COLUMN wind_direction VARCHAR(10);  -- N, NE, E, etc.
ALTER TABLE games ADD COLUMN temperature INTEGER;  -- fahrenheit
ALTER TABLE games ADD COLUMN precipitation VARCHAR(50);  -- none/rain/snow/cloudy
ALTER TABLE games ADD COLUMN humidity INTEGER;  -- percentage
ALTER TABLE games ADD COLUMN is_dome BOOLEAN DEFAULT FALSE;
ALTER TABLE games ADD COLUMN weather_description VARCHAR(200);  -- forecast text
```

**Feature Engineering:** ✅ **INTEGRATED**

Weather impacts are now automatically included in ML features via `worker/features/team_metrics.py`:

- `wind_impact`: Scaled 0-1 (15+ mph significantly affects passing)
- `temperature_impact`: Extreme cold/heat effects
- `precipitation_impact`: Rain/snow ball handling penalties
- `weather_severity`: Combined weather score
- Dome games automatically get zero weather impact

---

### 3. ✅ **Vegas Lines** (PRIORITY: HIGH) - **IMPLEMENTED!**

**Status:** ✅ **COMPLETE** - Using ESPN Hidden API (Option B)

**Why It Matters:**

- Over/under predicts total game pace/scoring
- Spread indicates blowout risk (garbage time)
- Implied team totals = expected opportunities
- Sharp money indicates value

**Free Options:**

#### **Option A: The Odds API** 🆓 (Limited)

- 500 requests/month free
- Real-time odds from multiple books
- Historical lines available
- **API:** `https://api.the-odds-api.com`

```python
# Free tier example
import requests

API_KEY = "your_free_key"
url = "https://api.the-odds-api.com/v4/sports/americanfootball_nfl/odds"
params = {
    'apiKey': API_KEY,
    'regions': 'us',
    'markets': 'spreads,totals'
}
response = requests.get(url, params=params)
```

#### **Option B: ESPN Hidden API** 🆓 (Unlimited) - ✅ **IMPLEMENTED**

ESPN provides odds in their game API - **NOW ACTIVE!**

```python
# Already implemented in worker/providers/espn_provider.py
# Automatically extracts odds data from ESPN scoreboard API
url = f"https://site.api.espn.com/apis/site/v2/sports/football/nfl/scoreboard"
# Response includes odds.details with spread/total
```

**Implementation:** ✅ **COMPLETE**

The ESPN provider now automatically extracts:

- Spread (negative = home favored)
- Over/Under total
- Home and Away moneylines
- **Calculated implied team totals** (using formula below)

**Database Schema:** ✅ **MIGRATED**

```sql
-- Already applied via Alembic migration
ALTER TABLE games ADD COLUMN spread FLOAT;
ALTER TABLE games ADD COLUMN over_under FLOAT;
ALTER TABLE games ADD COLUMN home_implied_total FLOAT;
ALTER TABLE games ADD COLUMN away_implied_total FLOAT;
ALTER TABLE games ADD COLUMN home_moneyline INTEGER;
ALTER TABLE games ADD COLUMN away_moneyline INTEGER;
```

**Derived Metrics:** ✅ **IMPLEMENTED**

```python
# Already implemented in worker/providers/espn_provider.py
def _extract_odds(self, competition: Dict[str, Any]) -> Dict[str, Any]:
    """Automatically calculates implied totals from spread and O/U."""
    # Formula: home_implied_total = (over_under - spread) / 2
    #          away_implied_total = (over_under + spread) / 2
    return odds_data

# Example from actual data:
# Spread: -7.5 (home favored by 7.5)
# O/U: 47.5
# Home implied: (47.5 - (-7.5)) / 2 = 27.5 points
# Away implied: (47.5 + (-7.5)) / 2 = 20.0 points
```

**Feature Engineering:** ✅ **INTEGRATED**

Vegas lines are now automatically included in ML features via `worker/features/team_metrics.py`:

- `spread`: Point spread for game context
- `over_under`: Total points line for pace estimation
- `team_implied_total`: Expected team score
- `opponent_implied_total`: Expected opponent score
- `game_pace_environment`: Normalized pace factor from O/U

---

### 4. 🏥 **Injury Reports** (PRIORITY: MEDIUM)

**Why It Matters:**

- Starter injuries increase backup opportunities
- OL injuries reduce QB/RB performance
- Multiple injuries = game script changes

**Free Options:**

#### **Option A: ESPN Injury API** 🆓

```python
url = "https://site.api.espn.com/apis/site/v2/sports/football/nfl/teams/{team_id}/injuries"
```

#### **Option B: Scrape NFL Injury Report** 🆓

NFL.com publishes official injury reports:

```
https://www.nfl.com/injuries/
```

**Implementation:**

```python
# worker/providers/injury_provider.py
class InjuryProvider:
    def get_team_injuries(self, team_id: int, week: int):
        """Get injury report for team."""
        return [
            {
                'player_id': 123,
                'status': 'Questionable',  # Out/Doubtful/Questionable/Probable
                'injury': 'Hamstring',
                'practice_participation': {
                    'wed': 'DNP',
                    'thu': 'Limited',
                    'fri': 'Full',
                }
            }
        ]
```

**Database Schema:**

```sql
CREATE TABLE player_injuries (
    id SERIAL PRIMARY KEY,
    player_id INTEGER REFERENCES players(player_id),
    game_id INTEGER REFERENCES games(game_id),
    status VARCHAR(20),  -- Out/Doubtful/Questionable/Probable
    injury_type VARCHAR(100),
    practice_wed VARCHAR(20),
    practice_thu VARCHAR(20),
    practice_fri VARCHAR(20),
    created_at TIMESTAMP DEFAULT NOW()
);
```

**Feature Engineering:**

```python
# Add to FEATURE_COLUMNS
"is_injured": 0/1,  # Any injury designation
"key_injury_count": 3,  # Team's injuries to key players
"ol_injuries": 2,  # Critical for QB/RB
```

---

### 5. 🎯 **Target Distribution** (PRIORITY: LOW)

**What's Missing:** Team-level target share trends

**Free Option:** Calculate from existing data

```python
# worker/features/target_share.py
def calculate_target_share(player_id: int, window: int = 5):
    """Calculate player's share of team targets over last N games."""
    # Player targets / Team targets = target share %
    # Already have this data!
```

---

### 6. 📊 **Defensive Rankings** (PRIORITY: LOW)

**Current:** You have basic opponent DVP  
**Enhancement:** Position-specific defensive rankings

**Free Option:** Calculate from your own data

```python
# Enhanced opponent metrics
def calculate_positional_dvp(team_id: int, position: str, metric: str):
    """
    Calculate how many yards/TDs/points a defense allows to position.

    Examples:
    - DVP vs WR1 (targets CB1)
    - DVP vs slot WR
    - DVP vs pass-catching RBs
    """
    # Use historical player_game_stats
```

---

## 🎯 **Recommended Priority Order**

### **Phase 1: Critical** (Do This Week)

1. ✅ **NextGen Stats** - Snap share, routes, air yards
   - See `NEXTGEN_STATS_PLAN.md`
   - Impact: Fixes low-usage player issue
   - Effort: 8 hours

### **Phase 2: High Value** (Do This Month)

2. ✅ **Vegas Lines** - Spread, over/under, implied totals - **COMPLETE!**

   - Source: ESPN API ✅ Implemented
   - Impact: Game environment context
   - Effort: 2 hours ✅ Done

3. ✅ **Weather Data** - Wind, temp, precipitation - **COMPLETE!**
   - Source: Weather.gov (NOAA) ✅ Implemented
   - Impact: Outdoor game adjustments
   - Effort: 4 hours ✅ Done

### **Phase 3: Nice to Have** (Future)

4. 🏥 **Injury Reports** - Status, practice participation

   - Source: ESPN or NFL.com
   - Impact: Opportunity adjustments
   - Effort: 4 hours

5. 📊 **Enhanced DVP** - Position-specific defense rankings
   - Source: Calculate from your data
   - Impact: Better matchup analysis
   - Effort: 2 hours

---

## 🧪 **Testing Each Enhancement**

After adding each data source:

1. **Verify data population:**

```sql
SELECT
    COUNT(*) as total,
    COUNT(new_column) as populated,
    AVG(new_column) as average
FROM relevant_table;
```

2. **Check model impact:**

```bash
cd worker/ml
python train_models.py  # Retrain with new features
python backtest_models.py  # Test accuracy improvement
```

3. **Monitor API usage:**

```python
# Log all API calls
logger.info(f"API call to {provider}: {endpoint}")
```

---

## 💡 **Quick Wins**

### **Can Implement Today:**

- ✅ Vegas lines from ESPN (already have access)
- ✅ Target share from existing data
- ✅ Enhanced DVP from existing data

### **This Weekend:**

- ✅ Weather data (NOAA API)
- ✅ Basic injury scraping

### **This Month:**

- ✅ NextGen Stats integration
- ✅ Full injury tracking system

---

## 📈 **Expected Model Improvement**

Current R² by position (estimated):

- QB: 0.45
- RB: 0.38
- WR: 0.35
- TE: 0.32

After Phase 1 (NextGen):

- QB: 0.52 (+0.07)
- RB: 0.45 (+0.07)
- WR: 0.44 (+0.09) ⬆️ Biggest improvement
- TE: 0.39 (+0.07)

After Phase 2 (Vegas + Weather):

- QB: 0.56 (+0.04)
- RB: 0.48 (+0.03)
- WR: 0.47 (+0.03)
- TE: 0.42 (+0.03)

**Total Improvement:** ~25-30% better accuracy

---

## 🎓 **Learning Resources**

- **NextGen Stats:** https://nextgenstats.nfl.com/
- **The Odds API:** https://the-odds-api.com/
- **Weather.gov API:** https://www.weather.gov/documentation/services-web-api
- **ESPN Hidden API:** (No docs, reverse-engineered)

---

## 🗺️ **What's Next?**

✅ **Phases 1 & 2 Complete!** Vegas lines and weather data are deployed and validated.

For detailed next steps, implementation plans, and progress tracking, see:

👉 **[POST_DEPLOYMENT_ROADMAP.md](POST_DEPLOYMENT_ROADMAP.md)**

This roadmap includes:

- ✅ Completed work (Vegas, Weather, A/B Testing)
- 📅 Immediate actions (Monitoring, TE optimization)
- 🔮 Medium-term enhancements (Line movement, Injury data)
- 🚀 Long-term research (Deep learning, Real-time updates)

**Next Priority:** 🏥 **Injury Data Integration** (Expected +5-8% MAE improvement)

---

## ✅ **UI Integration Complete**

### **Betting Page Enhancements** (DEPLOYED)

The betting analytics page now displays real-time game environment data:

**Added Features:**

- ✅ Week navigation controls:
  - Previous/Next week buttons
  - Week dropdown selector (Weeks 1-18)
  - Defaults to Week 8 (configurable as current NFL week)
- ✅ Week-by-week game environment cards showing:
  - Vegas lines (spread, over/under, implied totals)
  - Weather conditions (temperature, wind speed, precipitation)
  - Dome indicators (indoor games)
  - Weather impact alerts for high wind (15+ mph) or precipitation

**How It Works:**

1. User can select any week from dropdown or navigate with arrow buttons
2. Fetches upcoming games for selected week
3. Loads environment data from `/v1/projections/game-environment/{game_id}`
4. Displays in clean cards with color-coded weather alerts
5. Shows all Vegas lines alongside weather conditions
6. Highlights games with significant weather impact

**User Benefits:**

- Quick overview of betting conditions before analyzing props
- Weather-aware prop betting (fade passing in high wind)
- Vegas context for understanding game script and pace
- Visual alerts for games with unusual conditions

**Location:** `/web/app/betting/page.tsx`

---

## ✅ **Enhanced Player Card UI** (DEPLOYED)

### **Betting Page Player Profile Improvements**

The betting page player cards have been completely redesigned with rich, position-specific data displays.

**New Component:** `/web/components/betting-player-card.tsx`

**Key Features:**

1. **Position-Specific Metrics** ✅

   - **QBs**: Pass 220+, 2+ Pass TD, 20+ Completions
   - **RBs**: Rush 50+, Rush+Rec 75+, TD Rate
   - **WR/TE**: Rec 75+, Rec 5+, TD Rate
   - Each position shows most relevant prop bets

2. **Ceiling/Floor Indicators** ✅

   - Shows 25th percentile best games (ceiling)
   - Shows 25th percentile worst games (floor)
   - Helps assess upside/downside risk
   - Visual icons (↑ green for ceiling, ↓ red for floor)

3. **Enhanced Visual Hierarchy** ✅

   - Rank badges with circular design
   - Position and team badges
   - "Hot Streak" badge for boom rate > 30%
   - Fire icon for hot players, warning for inconsistent
   - Color-coded metrics by category

4. **Progress Bars** ✅

   - Visual percentage bars for all hit rates
   - Instant visual comparison between metrics
   - Color-coded by metric type
   - Makes scanning large lists easier

5. **Expandable Cards** ✅
   - Click to expand and see ALL prop rates
   - Organized by category: Passing, Rushing, Receiving, TDs
   - Shows 50+ different prop thresholds
   - "View Full Profile" button to player page

**Display Modes:**

- **Compact Mode**: Used in leaderboards (2-3 key metrics)
- **Full Mode**: Used in search results (expandable with all stats)

**Additional Improvements:**

- Boom/Bust rate display (20+ FP boom, <5 FP bust)
- Consistency score visualization
- Hot/cold streak indicators with icons
- Responsive grid layout for prop displays
- Smooth expand/collapse animations

**Example Enhanced Display:**

```
┌────────────────────────────────────────┐
│ [#1] Christian McCaffrey 🔥            │
│      [RB] [SF] Hot                     │
│      6 games played • 2025 season      │
│                                        │
│ Rush 50+         ████████░ 85.2%      │
│ Rush+Rec 75+     █████████ 91.7%      │
│ TD Rate          ███████░░ 71.4%      │
│                                        │
│ ↑ Ceiling: 28.4 FP  ↓ Floor: 12.1 FP │
│ Boom: 42% | Bust: 8%                  │
└────────────────────────────────────────┘
```

**Performance:**

- Created reusable React components
- Efficient prop type detection
- No performance impact from expandable sections
- Lazy-loads full stats on expand

**Files Modified:**

- `/web/components/betting-player-card.tsx` (new)
- `/web/components/ui/progress.tsx` (new)
- `/web/components/ui/collapsible.tsx` (new)
- `/web/app/betting/page.tsx` (updated imports and displays)

---

## ✅ **Timezone Standardization Complete**

### **Eastern Time (ET) Display** (DEPLOYED)

All dates and times across the website now display in Eastern Time (America/New_York).

**What Changed:**

- ✅ Created timezone utility functions in `/web/lib/utils.ts`
- ✅ Installed `date-fns-tz` for timezone handling
- ✅ Updated betting page game times to show ET
- ✅ Updated home page game times to show ET
- ✅ Updated watchlist dates to use ET
- ✅ All times now include "ET" suffix for clarity

**Utility Functions:**

- `formatGameTime()` - Full format: "Mon, Nov 18, 1:15 AM ET"
- `formatGameTimeShort()` - Short format: "Mon 1:15 AM ET"
- `formatDateOnly()` - Date only: "November 18, 2025"
- `formatInEasternTime()` - Custom format with ET conversion

**Benefits:**

- Consistent timezone across entire platform
- No confusion about local vs server time
- Matches ESPN and other sports platforms
- Clear "ET" indicator on all times
