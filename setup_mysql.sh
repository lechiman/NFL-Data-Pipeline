#!/bin/bash
# Quick setup script for MySQL migration

set -e  # Exit on error

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "╔════════════════════════════════════════════════════════════╗"
echo "║     Sports Analytics - MySQL Migration Setup              ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""

# Check if SQLite database exists
if [ -f "api/sports_analytics.db" ]; then
    SQLITE_SIZE=$(ls -lh api/sports_analytics.db | awk '{print $5}')
    echo "📊 Found existing SQLite database ($SQLITE_SIZE)"
    echo ""
    echo "Choose migration option:"
    echo "  1) Migrate existing SQLite data to MySQL"
    echo "  2) Start fresh with empty MySQL database"
    echo ""
    read -p "Enter choice (1 or 2): " MIGRATION_CHOICE
else
    echo "📊 No existing SQLite database found"
    echo "   Will create fresh MySQL database"
    MIGRATION_CHOICE=2
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 1: Starting MySQL service..."
echo "════════════════════════════════════════════════════════════"

# Start MySQL
docker compose up -d mysql

# Wait for MySQL to be ready
echo "⏳ Waiting for MySQL to be ready..."
sleep 5

MAX_TRIES=30
TRIES=0
while [ $TRIES -lt $MAX_TRIES ]; do
    if docker compose exec mysql mysqladmin ping -u root -prootpassword --silent 2>/dev/null; then
        echo "✅ MySQL is ready!"
        break
    fi
    echo "   Still waiting... ($TRIES/$MAX_TRIES)"
    sleep 2
    TRIES=$((TRIES + 1))
done

if [ $TRIES -eq $MAX_TRIES ]; then
    echo "❌ MySQL failed to start. Check logs:"
    echo "   docker compose logs mysql"
    exit 1
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 2: Installing Python dependencies..."
echo "════════════════════════════════════════════════════════════"

cd api
pip install -r requirements.txt
cd ..

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 3: Running database migrations..."
echo "════════════════════════════════════════════════════════════"

cd api
alembic upgrade head
cd ..

if [ "$MIGRATION_CHOICE" = "1" ]; then
    echo ""
    echo "════════════════════════════════════════════════════════════"
    echo "Step 4: Migrating SQLite data to MySQL..."
    echo "════════════════════════════════════════════════════════════"
    
    python3 scripts/migrate_sqlite_to_mysql.py
    
    if [ $? -eq 0 ]; then
        echo ""
        echo "✅ Data migration completed successfully!"
        
        # Backup SQLite database
        BACKUP_NAME="api/sports_analytics.db.backup.$(date +%Y%m%d_%H%M%S)"
        cp api/sports_analytics.db "$BACKUP_NAME"
        echo "📦 SQLite database backed up to: $BACKUP_NAME"
    else
        echo "❌ Migration failed. Check the error messages above."
        exit 1
    fi
else
    echo ""
    echo "✅ Fresh MySQL database created"
    echo ""
    echo "💡 To load 2025 NFL data, run:"
    echo "   ./load_2025_data.sh"
fi

echo ""
echo "════════════════════════════════════════════════════════════"
echo "Step 5: Starting all services..."
echo "════════════════════════════════════════════════════════════"

docker compose up -d

echo ""
echo "⏳ Waiting for services to be ready..."
sleep 5

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║              🎉 Setup Complete! 🎉                         ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "✅ MySQL is running"
echo "✅ API is running"
echo "✅ Web app is running"
echo ""
echo "🌐 Access your services:"
echo "   • API:        http://localhost:8000"
echo "   • API Docs:   http://localhost:8000/docs"
echo "   • Web App:    http://localhost:3000"
echo "   • MySQL:      localhost:3306"
echo ""
echo "🔧 Useful commands:"
echo "   • MySQL shell:     make db-shell"
echo "   • View logs:       docker compose logs -f"
echo "   • Stop services:   docker compose stop"
echo "   • Restart:         docker compose restart"
echo ""
echo "📚 Documentation:"
echo "   • Full guide:      MYSQL_MIGRATION_GUIDE.md"
echo "   • Migration info:  MIGRATION_SUMMARY.md"
echo "   • Operations:      OPERATIONS.md"
echo ""
echo "🚀 Ready to use! Check http://localhost:3000"
echo ""

