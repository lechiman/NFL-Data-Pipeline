# Database Migrations (MySQL)

## Current Status

The MySQL database schema is managed through Alembic migrations and direct schema creation.

## Existing Migrations

1. `7a1f519a018d_add_weather_data_to_games.py` - Adds weather data fields to games table
2. `efe8076fa00b_add_vegas_lines_to_games.py` - Adds Vegas betting lines to games table

## Initial Setup

For a fresh MySQL database, use the schema creation script:

```bash
cd /path/to/project
python scripts/create_mysql_schema.py
```

Then apply any pending migrations:

```bash
cd api
alembic upgrade head
```

## Common Alembic Commands

```bash
# Check current migration status
alembic current

# Generate a new migration
alembic revision --autogenerate -m "description"

# Apply migrations
alembic upgrade head

# Rollback last migration
alembic downgrade -1

# Show migration history
alembic history
```

## Database Reset

To reset the MySQL database:

```bash
# Drop and recreate the database
docker compose down -v
docker compose up -d mysql

# Recreate schema
python scripts/create_mysql_schema.py

# Apply migrations
cd api
alembic upgrade head

# Migrate data from SQLite if needed
python scripts/migrate_sqlite_to_mysql.py
```

## Notes

- All migrations are tested against MySQL 8.0
- Use `alembic revision --autogenerate` to detect schema changes
- Always review auto-generated migrations before applying
- Test migrations on a development database first
