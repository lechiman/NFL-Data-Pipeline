# Database Schema Documentation

This document describes the database schema for the Sports Analytics Platform.

## Overview

The database is built on **MySQL 8.0** for production-grade performance and scalability. It's designed to store NFL game data, player statistics, and machine learning features/projections.

## Tables

### 1. teams

Stores NFL team information.

| Column       | Type         | Description                         |
| ------------ | ------------ | ----------------------------------- |
| `team_id`    | INTEGER      | Primary key                         |
| `name`       | VARCHAR(100) | Full team name                      |
| `abbr`       | VARCHAR(10)  | Team abbreviation (unique)          |
| `conference` | VARCHAR(10)  | AFC or NFC                          |
| `division`   | VARCHAR(20)  | Division (North, South, East, West) |
| `created_at` | TIMESTAMP    | Record creation time                |
| `updated_at` | TIMESTAMP    | Record last update time             |

**Indexes:**

- Primary key on `team_id`
- Unique index on `abbr`

---

### 2. players

Stores NFL player information.

| Column        | Type         | Description                                         |
| ------------- | ------------ | --------------------------------------------------- |
| `player_id`   | INTEGER      | Primary key                                         |
| `team_id`     | INTEGER      | Foreign key to teams (nullable, SET NULL on delete) |
| `position`    | VARCHAR(10)  | Player position (QB, RB, WR, TE, etc.)              |
| `name`        | VARCHAR(100) | Player name                                         |
| `age`         | INTEGER      | Player age                                          |
| `height`      | INTEGER      | Height in inches                                    |
| `weight`      | INTEGER      | Weight in pounds                                    |
| `rookie_year` | INTEGER      | Year player entered the league                      |
| `status`      | VARCHAR(20)  | Active, Injured, Retired, etc.                      |
| `created_at`  | TIMESTAMP    | Record creation time                                |
| `updated_at`  | TIMESTAMP    | Record last update time                             |

**Indexes:**

- Primary key on `player_id`
- Index on `team_id`
- Index on `position`
- Index on `name`

**Foreign Keys:**

- `team_id` → `teams.team_id` (ON DELETE SET NULL)

---

### 3. games

Stores game information.

| Column                | Type         | Description                            |
| --------------------- | ------------ | -------------------------------------- |
| `game_id`             | INTEGER      | Primary key                            |
| `season`              | INTEGER      | Season year                            |
| `week`                | INTEGER      | Week number                            |
| `kickoff_datetime`    | TIMESTAMP    | Game start time                        |
| `home_team_id`        | INTEGER      | Foreign key to teams                   |
| `away_team_id`        | INTEGER      | Foreign key to teams                   |
| `venue`               | VARCHAR(100) | Stadium name                           |
| `weather_json`        | JSON         | Weather conditions                     |
| **Vegas Lines**       |              | **Game environment data**              |
| `spread`              | FLOAT        | Point spread (negative = home favored) |
| `over_under`          | FLOAT        | Total points line (O/U)                |
| `home_implied_total`  | FLOAT        | Calculated home team implied score     |
| `away_implied_total`  | FLOAT        | Calculated away team implied score     |
| `home_moneyline`      | INTEGER      | Moneyline odds for home team           |
| `away_moneyline`      | INTEGER      | Moneyline odds for away team           |
| **Weather Data**      |              | **Game weather conditions**            |
| `wind_speed`          | INTEGER      | Wind speed in mph                      |
| `wind_direction`      | VARCHAR(10)  | Wind direction (N, NE, E, etc.)        |
| `temperature`         | INTEGER      | Temperature in Fahrenheit              |
| `precipitation`       | VARCHAR(50)  | Precipitation type (none, rain, snow)  |
| `humidity`            | INTEGER      | Humidity percentage                    |
| `is_dome`             | BOOLEAN      | Indoor dome stadium flag               |
| `weather_description` | VARCHAR(200) | General weather description            |
| `created_at`          | TIMESTAMP    | Record creation time                   |
| `updated_at`          | TIMESTAMP    | Record last update time                |

**Indexes:**

- Primary key on `game_id`
- Index on `season`
- Index on `week`
- Index on `kickoff_datetime`
- Index on `home_team_id`
- Index on `away_team_id`

**Foreign Keys:**

- `home_team_id` → `teams.team_id` (ON DELETE CASCADE)
- `away_team_id` → `teams.team_id` (ON DELETE CASCADE)

---

### 4. team_game_stats

Stores team-level statistics for each game.

| Column                    | Type      | Description                  |
| ------------------------- | --------- | ---------------------------- |
| `id`                      | INTEGER   | Primary key                  |
| `game_id`                 | INTEGER   | Foreign key to games         |
| `team_id`                 | INTEGER   | Foreign key to teams         |
| `points`                  | INTEGER   | Points scored                |
| `plays`                   | INTEGER   | Total plays                  |
| `pass_attempts`           | INTEGER   | Pass attempts                |
| `rush_attempts`           | INTEGER   | Rush attempts                |
| `yards`                   | INTEGER   | Total yards                  |
| `turnovers`               | INTEGER   | Turnovers                    |
| `pace`                    | FLOAT     | Plays per minute             |
| `pass_rate`               | FLOAT     | Pass attempts / total plays  |
| `red_zone_trips`          | INTEGER   | Red zone trips               |
| `red_zone_conversions`    | INTEGER   | Red zone TDs                 |
| `third_down_attempts`     | INTEGER   | 3rd down attempts            |
| `third_down_conversions`  | INTEGER   | 3rd down conversions         |
| `fourth_down_attempts`    | INTEGER   | 4th down attempts            |
| `fourth_down_conversions` | INTEGER   | 4th down conversions         |
| `time_of_possession`      | INTEGER   | Time of possession (seconds) |
| `penalties`               | INTEGER   | Number of penalties          |
| `penalty_yards`           | INTEGER   | Penalty yards                |
| `sacks_allowed`           | INTEGER   | Sacks allowed                |
| `fumbles`                 | INTEGER   | Fumbles                      |
| `interceptions_thrown`    | INTEGER   | Interceptions thrown         |
| `created_at`              | TIMESTAMP | Record creation time         |
| `updated_at`              | TIMESTAMP | Record last update time      |

**Indexes:**

- Primary key on `id`
- Index on `game_id`
- Index on `team_id`
- **Unique composite index on `(game_id, team_id)`**

**Foreign Keys:**

- `game_id` → `games.game_id` (ON DELETE CASCADE)
- `team_id` → `teams.team_id` (ON DELETE CASCADE)

---

### 5. player_game_stats

Stores player-level statistics for each game. This is the core analytics table.

| Column                    | Type      | Description                |
| ------------------------- | --------- | -------------------------- |
| `id`                      | INTEGER   | Primary key                |
| `game_id`                 | INTEGER   | Foreign key to games       |
| `player_id`               | INTEGER   | Foreign key to players     |
| `team_id`                 | INTEGER   | Foreign key to teams       |
| `snap_share`              | FLOAT     | Percentage of snaps played |
| **Receiving Stats**       |           |                            |
| `routes`                  | INTEGER   | Routes run                 |
| `targets`                 | INTEGER   | Pass targets               |
| `receptions`              | INTEGER   | Receptions                 |
| `rec_yards`               | INTEGER   | Receiving yards            |
| `rec_td`                  | INTEGER   | Receiving touchdowns       |
| `rec_first_downs`         | INTEGER   | First downs via reception  |
| `rec_fumbles`             | INTEGER   | Receiving fumbles          |
| `yards_after_catch`       | INTEGER   | Yards after catch          |
| **Rushing Stats**         |           |                            |
| `carries`                 | INTEGER   | Rush attempts              |
| `rush_yards`              | INTEGER   | Rushing yards              |
| `rush_td`                 | INTEGER   | Rushing touchdowns         |
| `rush_first_downs`        | INTEGER   | First downs via rush       |
| `rush_fumbles`            | INTEGER   | Rushing fumbles            |
| **Passing Stats**         |           |                            |
| `pass_att`                | INTEGER   | Pass attempts              |
| `pass_cmp`                | INTEGER   | Pass completions           |
| `pass_yards`              | INTEGER   | Passing yards              |
| `pass_td`                 | INTEGER   | Passing touchdowns         |
| `ints`                    | INTEGER   | Interceptions              |
| `sacks`                   | INTEGER   | Times sacked               |
| `sack_yards`              | INTEGER   | Sack yards lost            |
| `air_yards`               | INTEGER   | Air yards                  |
| `yards_after_contact`     | INTEGER   | Yards after contact        |
| **Red Zone**              |           |                            |
| `red_zone_touches`        | INTEGER   | Total red zone touches     |
| `red_zone_targets`        | INTEGER   | Red zone targets           |
| `red_zone_carries`        | INTEGER   | Red zone carries           |
| **Fantasy**               |           |                            |
| `fantasy_points_ppr`      | FLOAT     | PPR fantasy points         |
| `fantasy_points_half_ppr` | FLOAT     | Half PPR fantasy points    |
| `fantasy_points_standard` | FLOAT     | Standard fantasy points    |
| `created_at`              | TIMESTAMP | Record creation time       |
| `updated_at`              | TIMESTAMP | Record last update time    |

**Indexes:**

- Primary key on `id`
- Index on `game_id`
- **Index on `player_id`**
- Index on `team_id`
- **Composite index on `(player_id, game_id)`**
- **Composite index on `(game_id, player_id)`**

**Foreign Keys:**

- `game_id` → `games.game_id` (ON DELETE CASCADE)
- `player_id` → `players.player_id` (ON DELETE CASCADE)
- `team_id` → `teams.team_id` (ON DELETE CASCADE)

---

### 6. ingestion_log

Tracks ETL job runs for data ingestion.

| Column           | Type         | Description                |
| ---------------- | ------------ | -------------------------- |
| `id`             | INTEGER      | Primary key                |
| `source`         | VARCHAR(100) | Data source identifier     |
| `run_started_at` | TIMESTAMP    | Job start time             |
| `run_ended_at`   | TIMESTAMP    | Job end time               |
| `items`          | INTEGER      | Number of items processed  |
| `status`         | VARCHAR(20)  | success, failed, running   |
| `notes`          | TEXT         | Additional notes or errors |

**Indexes:**

- Primary key on `id`
- Index on `source`
- Index on `run_started_at`
- Index on `status`

---

### 7. features_player_game

Stores computed ML features for player-game combinations.

| Column                      | Type      | Description                        |
| --------------------------- | --------- | ---------------------------------- |
| `id`                        | INTEGER   | Primary key                        |
| `player_id`                 | INTEGER   | Foreign key to players             |
| `game_id`                   | INTEGER   | Foreign key to games               |
| **Rolling 3-game averages** |           |                                    |
| `rolling_3_targets`         | FLOAT     | Avg targets (last 3 games)         |
| `rolling_3_receptions`      | FLOAT     | Avg receptions (last 3 games)      |
| `rolling_3_rec_yards`       | FLOAT     | Avg receiving yards (last 3 games) |
| `rolling_3_rec_td`          | FLOAT     | Avg receiving TDs (last 3 games)   |
| `rolling_3_carries`         | FLOAT     | Avg carries (last 3 games)         |
| `rolling_3_rush_yards`      | FLOAT     | Avg rushing yards (last 3 games)   |
| `rolling_3_rush_td`         | FLOAT     | Avg rushing TDs (last 3 games)     |
| `rolling_3_fantasy_ppr`     | FLOAT     | Avg fantasy points (last 3 games)  |
| **Rolling 5-game averages** |           |                                    |
| `rolling_5_targets`         | FLOAT     | Avg targets (last 5 games)         |
| `rolling_5_receptions`      | FLOAT     | Avg receptions (last 5 games)      |
| `rolling_5_rec_yards`       | FLOAT     | Avg receiving yards (last 5 games) |
| `rolling_5_rec_td`          | FLOAT     | Avg receiving TDs (last 5 games)   |
| `rolling_5_carries`         | FLOAT     | Avg carries (last 5 games)         |
| `rolling_5_rush_yards`      | FLOAT     | Avg rushing yards (last 5 games)   |
| `rolling_5_rush_td`         | FLOAT     | Avg rushing TDs (last 5 games)     |
| `rolling_5_fantasy_ppr`     | FLOAT     | Avg fantasy points (last 5 games)  |
| **Season averages**         |           |                                    |
| `season_avg_targets`        | FLOAT     | Season avg targets                 |
| `season_avg_receptions`     | FLOAT     | Season avg receptions              |
| `season_avg_rec_yards`      | FLOAT     | Season avg receiving yards         |
| `season_avg_carries`        | FLOAT     | Season avg carries                 |
| `season_avg_rush_yards`     | FLOAT     | Season avg rushing yards           |
| `season_avg_fantasy_ppr`    | FLOAT     | Season avg fantasy points          |
| **Opponent/situational**    |           |                                    |
| `opponent_def_rank`         | INTEGER   | Opponent defense rank              |
| `opponent_def_pass_rank`    | INTEGER   | Opponent pass defense rank         |
| `opponent_def_rush_rank`    | INTEGER   | Opponent rush defense rank         |
| `home_game`                 | INTEGER   | 1 if home, 0 if away               |
| `spread`                    | FLOAT     | Point spread                       |
| `over_under`                | FLOAT     | Total points line                  |
| **Snap trends**             |           |                                    |
| `rolling_3_snap_share`      | FLOAT     | Avg snap share (last 3 games)      |
| `rolling_5_snap_share`      | FLOAT     | Avg snap share (last 5 games)      |
| `season_avg_snap_share`     | FLOAT     | Season avg snap share              |
| `additional_features`       | JSON      | Flexible JSON for custom features  |
| `created_at`                | TIMESTAMP | Record creation time               |
| `updated_at`                | TIMESTAMP | Record last update time            |

**Indexes:**

- Primary key on `id`
- Index on `player_id`
- Index on `game_id`
- **Unique composite index on `(player_id, game_id)`**

**Foreign Keys:**

- `player_id` → `players.player_id` (ON DELETE CASCADE)
- `game_id` → `games.game_id` (ON DELETE CASCADE)

---

### 8. projections_player_game

Stores ML model predictions for player performance.

| Column                      | Type        | Description                        |
| --------------------------- | ----------- | ---------------------------------- |
| `id`                        | INTEGER     | Primary key                        |
| `model_id`                  | VARCHAR(50) | Model identifier                   |
| `player_id`                 | INTEGER     | Foreign key to players             |
| `game_id`                   | INTEGER     | Foreign key to games               |
| `target`                    | VARCHAR(50) | What's being predicted             |
| `y_hat`                     | FLOAT       | Prediction value                   |
| `p_over`                    | FLOAT       | Probability of exceeding threshold |
| `confidence_interval_lower` | FLOAT       | Lower CI bound                     |
| `confidence_interval_upper` | FLOAT       | Upper CI bound                     |
| `version`                   | VARCHAR(20) | Model version                      |
| `created_at`                | TIMESTAMP   | Prediction creation time           |
| `updated_at`                | TIMESTAMP   | Record last update time            |

**Indexes:**

- Primary key on `id`
- Index on `model_id`
- Index on `player_id`
- Index on `game_id`
- Index on `created_at`
- **Composite index on `(player_id, game_id, model_id)`**
- **Composite index on `(game_id, created_at)`**

**Foreign Keys:**

- `player_id` → `players.player_id` (ON DELETE CASCADE)
- `game_id` → `games.game_id` (ON DELETE CASCADE)

---

### 9. ai_docs (Deprecated)

_This table has been removed as it required PostgreSQL-specific types not supported in MySQL._

| Column           | Type        | Description                       |
| ---------------- | ----------- | --------------------------------- |
| `id`             | INTEGER     | Primary key                       |
| `kind`           | VARCHAR(50) | Document type                     |
| `text`           | TEXT        | Document text content             |
| `embedding`      | VECTOR      | 1536-dimensional embedding vector |
| `reference_id`   | INTEGER     | Related entity ID                 |
| `reference_type` | VARCHAR(50) | Type of reference                 |
| `created_at`     | TIMESTAMP   | Record creation time              |
| `updated_at`     | TIMESTAMP   | Record last update time           |

**Indexes:**

- Primary key on `id`
- Index on `kind`
- Index on `reference_id`
- **IVFFlat vector index on `embedding` using cosine similarity**

**Notes:**

- Embeddings are typically 1536 dimensions (OpenAI ada-002)
- IVFFlat index optimizes similarity search
- Can be used for semantic search over player bios, game recaps, etc.

---

## Relationships

```
teams
  ├── players (1:many, SET NULL)
  ├── games (home_team, 1:many, CASCADE)
  ├── games (away_team, 1:many, CASCADE)
  ├── team_game_stats (1:many, CASCADE)
  └── player_game_stats (1:many, CASCADE)

players
  ├── player_game_stats (1:many, CASCADE)
  ├── features_player_game (1:many, CASCADE)
  └── projections_player_game (1:many, CASCADE)

games
  ├── team_game_stats (1:many, CASCADE)
  ├── player_game_stats (1:many, CASCADE)
  ├── features_player_game (1:many, CASCADE)
  └── projections_player_game (1:many, CASCADE)
```

## Key Design Decisions

1. **Composite Indexes**: Added on `(player_id, game_id)` for fast lookups
2. **Foreign Key Cascades**: CASCADE on games, SET NULL on team assignments
3. **JSON Fields**: Flexible storage for weather, additional features
4. **Timestamps**: All tables have `created_at` and `updated_at`
5. **Fantasy Points**: Pre-calculated for common scoring formats
6. **Upsert Operations**: MySQL's ON DUPLICATE KEY UPDATE for idempotent loading

## Migration Commands

```bash
# Run migrations
make migrate

# Create new migration
make migrate-create MESSAGE="add new field"

# Rollback last migration
make migrate-down

# View migration history
make migrate-history

# Seed sample data
make seed
```

## Usage Examples

### Query player stats for a specific game

```sql
SELECT p.name, p.position, pgs.*
FROM player_game_stats pgs
JOIN players p ON pgs.player_id = p.player_id
WHERE pgs.game_id = 1 AND p.position = 'WR'
ORDER BY pgs.fantasy_points_ppr DESC;
```

### Get rolling averages for a player

```sql
SELECT p.name, f.*
FROM features_player_game f
JOIN players p ON f.player_id = p.player_id
WHERE f.player_id = 1
ORDER BY f.game_id DESC
LIMIT 5;
```

### Get games with Vegas lines and weather

```sql
SELECT
    g.game_id,
    g.season,
    g.week,
    ht.name as home_team,
    at.name as away_team,
    g.spread,
    g.over_under,
    g.home_implied_total,
    g.away_implied_total,
    g.temperature,
    g.wind_speed,
    g.precipitation,
    g.is_dome,
    g.kickoff_datetime
FROM games g
JOIN teams ht ON g.home_team_id = ht.team_id
JOIN teams at ON g.away_team_id = at.team_id
WHERE g.spread IS NOT NULL
ORDER BY g.kickoff_datetime DESC
LIMIT 10;
```

### Find games with adverse weather conditions

```sql
-- Games with high wind or extreme temperatures
SELECT
    g.game_id,
    ht.abbr as home,
    at.abbr as away,
    g.temperature,
    g.wind_speed,
    g.precipitation,
    g.weather_description
FROM games g
JOIN teams ht ON g.home_team_id = ht.team_id
JOIN teams at ON g.away_team_id = at.team_id
WHERE g.is_dome = FALSE
  AND (g.wind_speed >= 15 OR g.temperature < 32 OR g.precipitation IN ('rain', 'snow'))
  AND g.season = 2024
ORDER BY g.wind_speed DESC NULLS LAST;
```

### Find similar text using vector search

```sql
SELECT kind, text
FROM ai_docs
ORDER BY embedding <-> '[your_embedding_vector]'::vector
LIMIT 10;
```
