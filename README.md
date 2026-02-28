# Sports Analytics Platform

A comprehensive sports analytics platform built with modern technologies to help athletes and teams perform better.

## 🏈 Quick Start: 2025 NFL Season

**Get 2025 NFL data in 3 commands:**

```bash
./load_2025_data.sh    # Load data & set up automation
cd api && python main.py    # Start API
cd web && npm run dev       # Start web app
```

Your system will automatically update every Tuesday at 3 AM ET. See [NFL_2025_SETUP_GUIDE.md](NFL_2025_SETUP_GUIDE.md) for details.

**📖 Daily Operations:** See [OPERATIONS.md](OPERATIONS.md) for commands to start/stop services, fetch data, and troubleshoot.

---

## 🚀 Latest Deployment: Vegas Lines & Weather - NOW LIVE! 🎉

**Production Deployment Complete** (October 22, 2025)  
**A/B Test Validation:** ✅ **APPROVED** - **+14.8% accuracy improvement confirmed**

All player projections now include Vegas lines and weather data integrated directly into the API and web UI. **A/B testing on 2,265 predictions confirms a 14.8% improvement in prediction accuracy**, validating that market-implied game environment significantly enhances model performance.

**✅ Validated Results (A/B Test):**

- **+14.8% MAE improvement** (predictions ~3 yards closer to actual)
- **+37.2% R² improvement** (model quality significantly increased)
- **TEs show best gains:** +23% MAE, +53% R²
- **10-yard accuracy:** +7-21pp improvement across positions
- **Sample Size:** 2,265 predictions (statistically significant)

**What's New:**

- ✅ Vegas lines in all projections (spread, O/U, implied totals)
- ✅ Real-time weather conditions (wind, temp, precipitation)
- ✅ Game environment badges in web UI
- ✅ 99.6% data coverage for 2024 season
- ✅ Automated weekly enrichment
- ✅ **A/B tested and validated for production use**

**Quick Links:**

- 🎯 [A/B Test Results](AB_TEST_RESULTS_SUMMARY.md) - **Validation Report**
- 🗺️ [Post-Deployment Roadmap](POST_DEPLOYMENT_ROADMAP.md) - **Next Steps & Progress**
- 📊 [Full Deployment Summary](DEPLOYMENT_SUMMARY.md)
- 🧪 [Test Deployment](test_deployment.sh): `./test_deployment.sh`
- 📈 [Feature Impact Analysis](worker/ml/FEATURE_IMPACT_SUMMARY.md)
- 🔬 [Run A/B Test](run_ab_test.sh): `./run_ab_test.sh`

---

## ✨ Key Features

### 🎰 Vegas Lines & Game Environment (NEW!)

Automatically fetches **betting lines and game environment data** from ESPN to enhance ML predictions:

- **Spread** - Point spread for game context (negative = home favored)
- **Over/Under** - Total points line for pace estimation
- **Implied Team Totals** - Calculated expected scores for each team
- **Moneylines** - Betting odds for both teams

**Why it matters:** Vegas odds incorporate ALL available information (injuries, weather, motivation) and provide the strongest predictor of game environment. Expected accuracy improvement: **+5-10%** across all positions.

**Usage:**

```python
from worker.providers.espn_provider import ESPNProvider

provider = ESPNProvider()
odds = provider.get_game_odds(401671819)
# Returns: spread, over_under, home/away implied totals, moneylines
```

See [ESPN_PROVIDER_README.md](ESPN_PROVIDER_README.md) for details.

### 🌦️ Weather Data Integration (NEW!)

Real-time **weather conditions** from NOAA Weather.gov API for outdoor games:

- **Wind Speed & Direction** - Significantly impacts passing game (15+ mph)
- **Temperature** - Extreme cold/heat affects performance
- **Precipitation** - Rain and snow reduce ball handling
- **Dome Detection** - Automatic exclusion of weather for indoor stadiums

**Why it matters:** Weather is a critical factor that affects game script, passing efficiency, and scoring. Wind >15mph historically reduces passing yards by 10-15%. All 32 NFL stadium locations pre-configured.

**Usage:**

```python
from worker.providers.weather_provider import WeatherProvider

provider = WeatherProvider()
weather = provider.get_weather_for_game("PHI", game_time, "home")
# Returns: wind_speed, temperature, precipitation, is_dome, etc.
```

### 📊 NextGen Stats Integration

Advanced player metrics from NFL's NextGen Stats:

- Snap share and route participation
- Air yards and yards after catch
- Player usage and opportunity metrics

See [NEXTGEN_AUTOMATION_GUIDE.md](NEXTGEN_AUTOMATION_GUIDE.md) for setup.

### 🤖 Machine Learning Predictions

- Multi-position models (QB, RB, WR, TE)
- Rolling averages and trend analysis
- Opponent strength (DVP) metrics
- Feature engineering with 50+ derived metrics

### 📈 Comprehensive Analytics

- Player performance tracking and projections
- Team-level statistics and efficiency metrics
- Natural language queries with AI-powered search
- Interactive data visualization

---

## Architecture

This is a monorepo containing:

- **web/** - Next.js frontend with TypeScript, Tailwind CSS, and shadcn/ui
- **api/** - FastAPI backend with Python
- **worker/** - ETL jobs for data processing

## Tech Stack

### Frontend

- Next.js 14+ with TypeScript
- Tailwind CSS for styling
- shadcn/ui for UI components
- TanStack Query for data fetching
- React Error Boundary for error handling

### Backend

- FastAPI for API endpoints
- MySQL 8.0 for primary database
- Redis for caching and rate limiting
- Alembic for database migrations
- SQLAlchemy ORM with comprehensive sports data models

### Database Schema

- **9 tables** covering teams, players, games, stats, features, and projections
- Optimized indexes on `player_id`, `game_id`, and composite keys
- Full support for QB/RB/WR/TE statistics
- ML features and projections tables
- Vector embeddings for natural language queries
- See [DATABASE_SCHEMA.md](DATABASE_SCHEMA.md) for details

### Infrastructure

- Docker & Docker Compose for local development
- GitHub Actions for CI/CD
- MySQL 8.0 (development & production)
- Redis (development & production)
- Sentry for error tracking

## Getting Started

### Prerequisites

- Node.js 18+
- Python 3.11+
- Docker & Docker Compose
- Make

### Local Development

1. Clone the repository:

```bash
git clone <repository-url>
cd sports-analytics-demo2
```

2. Copy environment variables:

```bash
cp .env.example .env
# Edit .env if needed (default MySQL credentials are already configured)
```

3. Start all services:

```bash
make dev
```

or

```bash
docker compose up
```

4. Run database migrations:

```bash
make migrate
```

5. (Optional) Seed with sample data:

```bash
make seed
```

6. Access the applications:

- Web: http://localhost:3000
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs

### Common Commands

```bash
make dev           # Start all services
make stop          # Stop all services
make clean         # Clean up containers and volumes
make test          # Run all tests
make lint          # Run linters
make format        # Format code
make migrate       # Run database migrations
make seed          # Seed database with sample data
make db-shell      # Open MySQL shell
```

## Project Structure

```
.
├── web/                 # Next.js frontend
│   ├── app/            # App router pages
│   ├── components/     # React components
│   ├── lib/            # Utilities and helpers
│   └── styles/         # Global styles
├── api/                # FastAPI backend
│   ├── routers/        # API route handlers
│   ├── models/         # Database models (9 tables)
│   ├── schemas/        # Pydantic schemas
│   ├── services/       # Business logic
│   ├── db/             # Database utilities
│   └── alembic/        # Database migrations
├── worker/             # ETL pipeline
│   ├── extract/        # Data extraction
│   ├── transform/      # Data normalization
│   ├── load/           # Database loading
│   ├── validate/       # Data validation
│   ├── providers/      # Data source adapters
│   ├── pipeline/       # Orchestration
│   ├── jobs/           # Runnable ETL jobs
│   └── utils/          # Utilities
└── docker-compose.yml  # Local development setup
```

## Development

### Running Tests

```bash
# All tests
make test

# Frontend tests only
cd web && npm test

# Backend tests only
cd api && pytest
```

### Code Quality

```bash
# Lint all code
make lint

# Format all code
make format

# Type check
make typecheck
```

## Deployment

- **Frontend**: Deployed to Vercel with automatic preview deployments
- **Backend**: Containerized and deployed via Docker
- **Database**: MySQL 8.0 (Docker or hosted)
- **Cache**: Upstash Redis

## ETL Pipeline

Complete ETL system for data ingestion:

### Features

- **Extract**: Pluggable provider interface (easily swap data sources)
- **Transform**: Strict schema normalization
- **Load**: Idempotent upserts (reruns produce identical results)
- **Validate**: Comprehensive data quality checks
- **Schedule**: GitHub Actions + cron support

### Quick Start

```bash
# Run full season ETL
cd worker
python jobs/run_full_etl.py

# Run weekly update (for nightly jobs)
python jobs/run_weekly_update.py

# Verify data integrity
python jobs/verify_data.py
```

See [worker/README.md](worker/README.md) and [ETL_IMPLEMENTATION.md](ETL_IMPLEMENTATION.md) for details.

## NextGen Stats Integration ⚡

Advanced NFL metrics powered by `nfl_data_py`:

**Available Metrics:**

- `air_yards` - Intended depth of target (receivers)
- `yards_after_catch` - YAC for all receivers
- `avg_separation` - Average separation from defender (season totals)
- `efficiency` - Rushing efficiency rating (season totals)

**Coverage:** 2,207 player-game records enriched (2024: 1,599 | 2025: 608)

### Manual Update

```bash
python3 enrich_nextgen_standalone.py --season 2025
```

### Enable Automation

```bash
./setup_nextgen_cron.sh  # Weekly updates every Tuesday at 3 AM
```

📖 **Full Guide:** [NEXTGEN_AUTOMATION_GUIDE.md](NEXTGEN_AUTOMATION_GUIDE.md)

## Contributing

1. Create a feature branch
2. Make your changes
3. Ensure tests pass and code is formatted
4. Submit a pull request

## License

MIT
