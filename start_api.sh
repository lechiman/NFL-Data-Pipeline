#!/bin/bash
# Start the Sports Analytics API with MySQL database

echo "🚀 Starting Sports Analytics API..."
echo ""

# Get the directory where this script is located
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

# Set database URL for MySQL (default for local development)
# Override with your own DATABASE_URL if needed
export DATABASE_URL="${DATABASE_URL:-mysql+pymysql://sports_user:sports_password@localhost:3306/sports_analytics}"

# Navigate to API directory
cd "${SCRIPT_DIR}/api"

# Start the API
echo "📊 Database: $DATABASE_URL"
echo "🌐 API will be available at: http://localhost:8000"
echo "📖 API docs at: http://localhost:8000/docs"
echo ""

uvicorn main:app --reload --port 8000




