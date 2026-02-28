# Data Import Guide

This directory contains CSV templates showing the data structure needed for your sports analytics platform.

## CSV Files Provided

### 1. `sample_teams.csv`

**32 NFL teams** with complete information:

- team_id (unique identifier)
- name (full team name)
- abbr (3-letter abbreviation)
- city
- conference (AFC/NFC)
- division (East/West/North/South)
- primary_color (hex color)
- secondary_color (hex color)

### 2. `sample_players.csv`

**50 sample players** across all positions:

- player_id (unique identifier)
- name (full player name)
- position (QB, RB, WR, TE)
- team_id (reference to teams table)
- age
- height (format: 6-3)
- weight (pounds)
- rookie_year
- status (Active/Inactive/IR)
- college

### 3. `sample_games.csv`

**40 sample games** from 2024 season:

- game_id (unique identifier)
- season (year)
- week (1-18)
- home_team_id (reference to teams)
- away_team_id (reference to teams)
- game_date (YYYY-MM-DD)
- kickoff_datetime (YYYY-MM-DD HH:MM:SS)
- home_score
- away_score
- game_status (Scheduled/Final/Live)
- venue (stadium name)
- weather_temp (degrees F)
- weather_conditions

### 4. `sample_player_game_stats.csv`

**50 sample stat lines** for player performances:

- stat_id (unique identifier)
- player_id (reference to players)
- game_id (reference to games)
- targets (for WR/TE)
- receptions
- receiving_yards
- receiving_tds
- rushing_attempts
- rushing_yards
- rushing_tds
- passing_attempts (for QB)
- passing_completions
- passing_yards
- passing_tds
- interceptions
- fantasy_points (PPR scoring)
- snap_share (0.0-1.0)
- target_share (0.0-1.0)
- route_participation (0.0-1.0)
- red_zone_touches

## How to Use These Files

### Option 1: Import Using Python Script

Create an import script:

```python
# scripts/import_csv_data.py
import csv
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).parent.parent))

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config import settings
from app.models.team import Team
from app.models.player import Player
from app.models.game import Game
from app.models.player_game_stats import PlayerGameStats

engine = create_engine(settings.DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
db = SessionLocal()

# Import teams
with open('data/sample_teams.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        team = Team(**row)
        db.add(team)
    db.commit()
    print(f"✓ Imported {reader.line_num - 1} teams")

# Import players
with open('data/sample_players.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        row['team_id'] = int(row['team_id'])
        row['age'] = int(row['age']) if row['age'] else None
        row['weight'] = int(row['weight']) if row['weight'] else None
        row['rookie_year'] = int(row['rookie_year']) if row['rookie_year'] else None
        player = Player(**row)
        db.add(player)
    db.commit()
    print(f"✓ Imported {reader.line_num - 1} players")

# Import games
with open('data/sample_games.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        row['season'] = int(row['season'])
        row['week'] = int(row['week'])
        row['home_team_id'] = int(row['home_team_id'])
        row['away_team_id'] = int(row['away_team_id'])
        row['home_score'] = int(row['home_score']) if row['home_score'] else None
        row['away_score'] = int(row['away_score']) if row['away_score'] else None
        row['weather_temp'] = int(row['weather_temp']) if row['weather_temp'] else None
        game = Game(**row)
        db.add(game)
    db.commit()
    print(f"✓ Imported {reader.line_num - 1} games")

# Import player stats
with open('data/sample_player_game_stats.csv', 'r') as f:
    reader = csv.DictReader(f)
    for row in reader:
        # Convert numeric fields
        for field in ['player_id', 'game_id', 'targets', 'receptions', 'receiving_yards',
                      'receiving_tds', 'rushing_attempts', 'rushing_yards', 'rushing_tds',
                      'passing_attempts', 'passing_completions', 'passing_yards',
                      'passing_tds', 'interceptions', 'red_zone_touches']:
            if row[field]:
                row[field] = int(row[field])
            else:
                row[field] = None

        for field in ['fantasy_points', 'snap_share', 'target_share', 'route_participation']:
            if row[field]:
                row[field] = float(row[field])
            else:
                row[field] = None

        stat = PlayerGameStats(**row)
        db.add(stat)
    db.commit()
    print(f"✓ Imported {reader.line_num - 1} player stats")

db.close()
print("\n✅ All data imported successfully!")
```

Run the script:

```bash
cd api
python scripts/import_csv_data.py
```

### Option 2: Import Using MySQL LOAD DATA

```sql
-- Connect to database
mysql -u sports_user -p sports_analytics

-- Import teams
LOAD DATA LOCAL INFILE 'data/sample_teams.csv'
INTO TABLE teams
FIELDS TERMINATED BY ','
ENCLOSED BY '"'
LINES TERMINATED BY '\n'
IGNORE 1 ROWS;

-- Import players, games, and stats similarly
```

### Option 3: Extend with Your Own Data

1. **Copy the CSV templates**
2. **Add your own rows** following the same format
3. **Maintain referential integrity**:
   - team_id in players must exist in teams
   - player_id in stats must exist in players
   - game_id in stats must exist in games
4. **Follow data types**:
   - IDs: integers
   - Names/text: strings
   - Dates: YYYY-MM-DD
   - Datetimes: YYYY-MM-DD HH:MM:SS
   - Decimals: 0.00 format

## Data Requirements

### Minimum Data Needed

For the website to function properly, you need:

- ✅ **32 teams** (provided)
- ✅ **At least 50 players** (provided - expand as needed)
- ✅ **At least 10 games** (provided - expand as needed)
- ✅ **At least 100 player stats** (provided - expand as needed)

### Recommended Data

For a fully functional demo:

- **272 games** (full NFL season: 32 teams × 17 weeks / 2)
- **500-1000 players** (active rosters)
- **5000+ stat lines** (players × games they played)

### Additional Tables (Optional)

You may also want to populate:

- **team_game_stats** - Team-level statistics
- **features** - Pre-computed features for ML
- **projections_player_game** - ML projections
- **ai_docs** - AI documentation (run seed_ai_docs.py)

## Data Sources

### Where to Get Real Data

1. **Official NFL API** (if available)
2. **SportsData.io** - Paid, comprehensive
3. **The Odds API** - Free tier available
4. **Sleeper API** - Fantasy-focused, free
5. **ESPN API** - Free but unofficial
6. **Web scraping** - Pro-Football-Reference, ESPN (check ToS)

### CSV Export Examples

Most APIs provide JSON. Convert to CSV using:

```python
import json
import csv

# Convert JSON to CSV
with open('data.json', 'r') as f:
    data = json.load(f)

with open('output.csv', 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=data[0].keys())
    writer.writeheader()
    writer.writerows(data)
```

## Verification

After importing, verify your data:

```sql
-- Check counts
SELECT
    (SELECT COUNT(*) FROM teams) as teams,
    (SELECT COUNT(*) FROM players) as players,
    (SELECT COUNT(*) FROM games) as games,
    (SELECT COUNT(*) FROM player_game_stats) as stats;

-- Check sample data
SELECT p.name, t.abbr, pgs.fantasy_points
FROM player_game_stats pgs
JOIN players p ON pgs.player_id = p.player_id
JOIN teams t ON p.team_id = t.team_id
ORDER BY pgs.fantasy_points DESC
LIMIT 10;
```

Expected output:

```
 teams | players | games | stats
-------+---------+-------+-------
    32 |      50 |    40 |    50
```

## Troubleshooting

### Foreign Key Violations

**Error:** `foreign key violation`

**Solution:** Import in order: teams → players → games → stats

### Data Type Errors

**Error:** `invalid input syntax for type integer`

**Solution:** Check CSV for empty values that should be NULL

### Duplicate Keys

**Error:** `duplicate key value violates unique constraint`

**Solution:** Ensure IDs are unique or remove existing data first

### Date Format Errors

**Error:** `invalid input syntax for type date`

**Solution:** Use YYYY-MM-DD format consistently

## Next Steps

1. **Import sample data** using one of the methods above
2. **Verify data** loaded correctly
3. **Test the website** - browse players, view stats
4. **Expand data** - add more players, games, stats
5. **Set up ETL pipeline** for automatic updates (optional)
6. **Connect to live API** for real-time data (optional)

## Sample Data Statistics

The provided CSV files contain:

- **32 teams** (complete NFL)
- **50 players** (10 QB, 15 RB, 20 WR, 5 TE)
- **40 games** (Weeks 1-8 sample from 2024 season)
- **50 stat lines** (sample performances)

This is enough to:

- ✅ Test all website features
- ✅ Run ML model training
- ✅ Generate projections
- ✅ Use AI features
- ✅ Compare players
- ✅ View trends

For production, expand to full season data (272 games, 1000+ players, 10000+ stats).

## Support

Need help importing data?

1. Check MySQL is running: `docker compose ps mysql`
2. Verify schema is created: `make db-shell`
3. Check file paths are correct
4. Review error messages carefully
5. Ensure data types match schema

---

**Ready to import?** Start with Option 1 (Python script) for the most control and error handling.
