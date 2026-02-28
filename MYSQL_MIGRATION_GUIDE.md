# MySQL Migration Guide

This guide covers the complete migration from SQLite to MySQL for the Sports Analytics platform.

## 🎯 What Changed

- **Database**: SQLite → MySQL 8.0
- **Driver**: Added `pymysql` + `cryptography`
- **Docker**: Added MySQL service to docker-compose.yml
- **Configuration**: Updated all config files to use MySQL connection strings

---

## 📋 Prerequisites

1. **Docker & Docker Compose** installed
2. **Existing SQLite database** at `api/sports_analytics.db` (if migrating data)
3. **Python 3.11+** with pip

---

## 🚀 Quick Start (Fresh Install)

If you're starting fresh without existing SQLite data:

```bash
# 1. Start MySQL service
docker compose up -d mysql

# Wait for MySQL to be ready (~10 seconds)
docker compose logs mysql | grep "ready for connections"

# 2. Install Python dependencies
cd api
pip install -r requirements.txt

# 3. Run database migrations
alembic upgrade head

# 4. Start services
docker compose up -d
```

**Access:**
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- MySQL: `localhost:3306`

---

## 📦 Migrating Existing SQLite Data

If you have existing data in SQLite that you want to preserve:

### Step 1: Start MySQL

```bash
# Start only MySQL service
docker compose up -d mysql

# Wait for it to be ready
docker compose logs -f mysql
# Look for: "ready for connections"
```

### Step 2: Create Database Schema

```bash
cd api
pip install -r requirements.txt
alembic upgrade head
```

### Step 3: Run Migration Script

```bash
cd /Users/lechallday/Documents/Sports\ Analytics\ Demo2
python3 scripts/migrate_sqlite_to_mysql.py
```

The script will:
- ✅ Connect to both databases
- ✅ Export data from SQLite
- ✅ Import data into MySQL
- ✅ Verify row counts
- ✅ Show migration summary

**Expected Output:**
```
============================================================
SQLite to MySQL Migration
============================================================
✅ Connected to SQLite
✅ Connected to MySQL

Migrating table: teams
  teams: Migrating 32 rows...
  teams: ✅ Migration complete (32 rows)

Migrating table: players
  players: Migrating 759 rows...
  players: ✅ Migration complete (759 rows)

... (continues for all tables)

✅ Migration completed successfully!
```

### Step 4: Start All Services

```bash
docker compose up -d
```

### Step 5: Verify

```bash
# Check API health
curl http://localhost:8000/health

# Check data via API
curl http://localhost:8000/v1/teams

# Or use MySQL shell
make db-shell
# Then run: SELECT COUNT(*) FROM players;
```

---

## 🔧 Configuration

### Connection String Format

```
mysql+pymysql://USERNAME:PASSWORD@HOST:PORT/DATABASE
```

### Default Credentials (Development)

```
Host: localhost (or 'mysql' inside Docker)
Port: 3306
Database: sports_analytics
Username: sports_user
Password: sports_password
Root Password: rootpassword
```

### Environment Variables

Create a `.env` file in the project root:

```bash
DATABASE_URL=mysql+pymysql://sports_user:sports_password@localhost:3306/sports_analytics
REDIS_URL=redis://localhost:6379/0
ENVIRONMENT=development
```

---

## 🛠️ Common Tasks

### Access MySQL Shell

```bash
# Via Make
make db-shell

# Or directly
docker compose exec mysql mysql -u sports_user -psports_password sports_analytics
```

### Backup Database

```bash
# Export MySQL dump
docker compose exec mysql mysqldump -u sports_user -psports_password sports_analytics > backup.sql

# Restore from dump
docker compose exec -T mysql mysql -u sports_user -psports_password sports_analytics < backup.sql
```

### Reset Database

```bash
# Drop and recreate database
docker compose exec mysql mysql -u root -prootpassword -e "
DROP DATABASE IF EXISTS sports_analytics;
CREATE DATABASE sports_analytics CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON sports_analytics.* TO 'sports_user'@'%';
FLUSH PRIVILEGES;"

# Re-run migrations
cd api && alembic upgrade head
```

### View MySQL Logs

```bash
docker compose logs -f mysql
```

### Stop MySQL

```bash
docker compose stop mysql
```

### Remove MySQL Data (Fresh Start)

```bash
docker compose down -v  # ⚠️ This deletes ALL data!
docker compose up -d mysql
```

---

## 📊 Database Comparison

| Feature | SQLite | MySQL |
|---------|--------|-------|
| **Performance** | Good for < 100K rows | Excellent for millions |
| **Concurrent Writes** | Limited | Excellent |
| **Production Ready** | No | Yes |
| **Transactions** | Yes | Yes |
| **Full-text Search** | Limited | Excellent |
| **JSON Support** | Basic | Native |
| **Backup** | Copy file | mysqldump |
| **Monitoring** | Limited | Extensive tools |

---

## 🔍 Troubleshooting

### MySQL Won't Start

```bash
# Check logs
docker compose logs mysql

# Common issues:
# 1. Port 3306 already in use
lsof -i :3306  # See what's using port 3306

# 2. Volume permission issues
docker compose down -v
docker compose up -d mysql
```

### Connection Refused

```bash
# Wait for MySQL to fully start
docker compose logs mysql | grep "ready for connections"

# Test connection
docker compose exec mysql mysqladmin ping -u root -prootpassword
```

### Migration Script Fails

```bash
# Make sure MySQL is running
docker compose ps

# Check if database exists
docker compose exec mysql mysql -u root -prootpassword -e "SHOW DATABASES;"

# Verify tables are created
docker compose exec mysql mysql -u sports_user -psports_password sports_analytics -e "SHOW TABLES;"
```

### API Can't Connect to MySQL

```bash
# From inside Docker: use 'mysql' as hostname
DATABASE_URL=mysql+pymysql://sports_user:sports_password@mysql:3306/sports_analytics

# From host machine: use 'localhost'
DATABASE_URL=mysql+pymysql://sports_user:sports_password@localhost:3306/sports_analytics
```

---

## 🚨 Important Notes

### Production Deployment

For production, update credentials in your environment:

```bash
# NEVER use default credentials in production!
DATABASE_URL=mysql+pymysql://prod_user:SECURE_PASSWORD@db-host:3306/sports_analytics
```

### Character Encoding

MySQL is configured with:
- Character Set: `utf8mb4`
- Collation: `utf8mb4_unicode_ci`

This supports emojis and international characters.

### Data Types

Some SQLite types map to MySQL differently:
- `INTEGER` → `INT` or `BIGINT`
- `REAL` → `DOUBLE`
- `TEXT` → `TEXT` or `VARCHAR`
- `BLOB` → `BLOB`

The migration handles these automatically.

---

## 📈 Performance Optimization

### Enable Query Cache (if needed)

```sql
SET GLOBAL query_cache_type = 1;
SET GLOBAL query_cache_size = 1048576;
```

### Add Indexes

Alembic migrations include indexes. Check with:

```sql
SHOW INDEX FROM player_game_stats;
```

### Monitor Queries

```sql
-- Enable slow query log
SET GLOBAL slow_query_log = 'ON';
SET GLOBAL long_query_time = 2;

-- Show slow queries
SELECT * FROM mysql.slow_log;
```

---

## ✅ Verification Checklist

After migration, verify:

- [ ] MySQL service is running (`docker compose ps`)
- [ ] Database has all tables (`make db-shell` then `SHOW TABLES;`)
- [ ] Row counts match SQLite (`SELECT COUNT(*) FROM ...`)
- [ ] API can connect (`curl http://localhost:8000/health`)
- [ ] Data is accessible via API (`curl http://localhost:8000/v1/players?limit=5`)
- [ ] Web app loads data (`http://localhost:3000`)
- [ ] ETL jobs can write to database

---

## 🎓 Learn More

- [MySQL Documentation](https://dev.mysql.com/doc/)
- [SQLAlchemy MySQL Dialect](https://docs.sqlalchemy.org/en/20/dialects/mysql.html)
- [Docker MySQL Image](https://hub.docker.com/_/mysql)
- [PyMySQL Documentation](https://pymysql.readthedocs.io/)

---

## 🆘 Need Help?

If you encounter issues:

1. Check the troubleshooting section above
2. Review logs: `docker compose logs mysql`
3. Test connection: `make db-shell`
4. Verify API logs: `docker compose logs api`

---

**Happy migrating! 🚀**

