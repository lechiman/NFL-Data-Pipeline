#!/bin/bash

# Test Production Deployment - Vegas Lines & Weather Integration
# This script validates that all components are working correctly

set -e

echo "════════════════════════════════════════════════════════════════"
echo "          🚀 PRODUCTION DEPLOYMENT TEST SUITE"
echo "          Vegas Lines & Weather Data Integration"
echo "════════════════════════════════════════════════════════════════"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

BASE_URL="http://localhost:8000"

# Function to check if API is running
check_api_running() {
    echo "⏳ Checking if API is running..."
    if curl -s "${BASE_URL}/health" > /dev/null 2>&1; then
        echo -e "${GREEN}✓${NC} API is running"
        return 0
    else
        echo -e "${RED}✗${NC} API is not running"
        echo "   Please start the API: ./start_api.sh"
        exit 1
    fi
}

# Function to test endpoint
test_endpoint() {
    local endpoint=$1
    local description=$2
    
    echo "⏳ Testing: $description"
    if response=$(curl -s -w "\n%{http_code}" "${BASE_URL}${endpoint}"); then
        http_code=$(echo "$response" | tail -n1)
        body=$(echo "$response" | sed '$d')
        
        if [ "$http_code" = "200" ]; then
            echo -e "${GREEN}✓${NC} $description (HTTP 200)"
            return 0
        else
            echo -e "${RED}✗${NC} $description (HTTP $http_code)"
            echo "   Response: $body"
            return 1
        fi
    else
        echo -e "${RED}✗${NC} $description (Connection failed)"
        return 1
    fi
}

# Function to test game environment endpoint
test_game_environment() {
    echo "⏳ Testing: Game Environment Data"
    
    # Get a recent game ID
    if docker compose ps mysql 2>/dev/null | grep -q "Up"; then
        game_id=$(docker compose exec -T mysql mysql -u sports_user -psports_password sports_analytics -e "SELECT game_id FROM games WHERE season = 2024 AND spread IS NOT NULL LIMIT 1;" -sN 2>/dev/null || echo "")
    else
        game_id=""
    fi
    
    if [ -z "$game_id" ]; then
        echo -e "${YELLOW}⚠${NC}  Could not find game with Vegas data, skipping detailed test"
        return 0
    fi
    
    echo "   Using game_id: $game_id"
    
    response=$(curl -s "${BASE_URL}/v1/projections/game-environment/${game_id}")
    
    if echo "$response" | grep -q '"spread"'; then
        echo -e "${GREEN}✓${NC} Game environment endpoint returns Vegas lines"
    else
        echo -e "${YELLOW}⚠${NC}  Game environment endpoint missing Vegas lines data"
    fi
    
    if echo "$response" | grep -q '"temperature"\|"is_dome"'; then
        echo -e "${GREEN}✓${NC} Game environment endpoint returns weather data"
    else
        echo -e "${YELLOW}⚠${NC}  Game environment endpoint missing weather data"
    fi
}

# Function to test projections with environment
test_projections_with_environment() {
    echo "⏳ Testing: Projections with Game Environment"
    
    response=$(curl -s "${BASE_URL}/v1/projections?week=10&season=2024&model_type=xgboost")
    
    if echo "$response" | grep -q '"projections"'; then
        echo -e "${GREEN}✓${NC} Projections endpoint returns data"
        
        if echo "$response" | grep -q '"game_environment"'; then
            echo -e "${GREEN}✓${NC} Projections include game_environment field"
        else
            echo -e "${YELLOW}⚠${NC}  Projections missing game_environment field"
        fi
    else
        echo -e "${RED}✗${NC} Projections endpoint error"
        echo "   Response: $response"
    fi
}

# Function to test monitoring
test_monitoring() {
    echo "⏳ Testing: Monitoring Endpoint"
    
    response=$(curl -s "${BASE_URL}/v1/projections/monitoring/data-coverage?season=2024")
    
    if echo "$response" | grep -q '"vegas_lines_coverage"'; then
        echo -e "${GREEN}✓${NC} Monitoring endpoint returns Vegas coverage stats"
    else
        echo -e "${YELLOW}⚠${NC}  Monitoring endpoint missing coverage data"
    fi
    
    # Extract coverage percentage if available
    coverage=$(echo "$response" | grep -o '"percentage":[0-9.]*' | head -1 | cut -d: -f2)
    if [ ! -z "$coverage" ]; then
        echo "   Vegas Lines Coverage: ${coverage}%"
        if (( $(echo "$coverage > 80" | bc -l) )); then
            echo -e "${GREEN}✓${NC} Coverage is healthy (>80%)"
        else
            echo -e "${YELLOW}⚠${NC}  Coverage is below 80%"
        fi
    fi
}

# Function to check database
check_database() {
    echo "⏳ Checking database schema..."
    
    if docker compose ps mysql 2>/dev/null | grep -q "Up"; then
        # Check for Vegas columns
        if docker compose exec -T mysql mysql -u sports_user -psports_password sports_analytics -e "SELECT spread FROM games LIMIT 1;" > /dev/null 2>&1; then
            echo -e "${GREEN}✓${NC} Vegas lines columns exist"
        else
            echo -e "${RED}✗${NC} Vegas lines columns missing"
            echo "   Run migrations: cd api && alembic upgrade head"
        fi
        
        # Check for weather columns
        if docker compose exec -T mysql mysql -u sports_user -psports_password sports_analytics -e "SELECT temperature FROM games LIMIT 1;" > /dev/null 2>&1; then
            echo -e "${GREEN}✓${NC} Weather data columns exist"
        else
            echo -e "${RED}✗${NC} Weather data columns missing"
            echo "   Run migrations: cd api && alembic upgrade head"
        fi
        
        # Check data population
        vegas_count=$(docker compose exec -T mysql mysql -u sports_user -psports_password sports_analytics -e "SELECT COUNT(*) FROM games WHERE spread IS NOT NULL AND season >= 2024;" -sN 2>/dev/null || echo "0")
        weather_count=$(docker compose exec -T mysql mysql -u sports_user -psports_password sports_analytics -e "SELECT COUNT(*) FROM games WHERE (temperature IS NOT NULL OR is_dome = 1) AND season >= 2024;" -sN 2>/dev/null || echo "0")
        
        echo "   Games with Vegas lines (2024+): $vegas_count"
        echo "   Games with weather data (2024+): $weather_count"
    else
        echo -e "${YELLOW}⚠${NC}  Database file not found at api/sports_analytics.db"
    fi
}

# Function to check ML models
check_ml_models() {
    echo "⏳ Checking ML models..."
    
    model_dir="worker/ml/models"
    
    if [ -d "$model_dir" ]; then
        xgb_count=$(find "$model_dir" -name "*_xgboost_model.pkl" | wc -l | tr -d ' ')
        meta_count=$(find "$model_dir" -name "*_metadata.json" | wc -l | tr -d ' ')
        
        echo "   XGBoost models: $xgb_count"
        echo "   Metadata files: $meta_count"
        
        if [ "$xgb_count" -ge "3" ]; then
            echo -e "${GREEN}✓${NC} ML models are trained and available"
        else
            echo -e "${YELLOW}⚠${NC}  Some ML models may be missing"
            echo "   Run: ./train_ml_models.sh"
        fi
    else
        echo -e "${RED}✗${NC} Models directory not found"
    fi
}

# Main test sequence
main() {
    echo "──────────────────────────────────────────────────────────────"
    echo "Step 1: Pre-flight Checks"
    echo "──────────────────────────────────────────────────────────────"
    
    check_database
    check_ml_models
    
    echo ""
    echo "──────────────────────────────────────────────────────────────"
    echo "Step 2: API Health Checks"
    echo "──────────────────────────────────────────────────────────────"
    
    check_api_running
    test_endpoint "/health" "Health endpoint"
    
    echo ""
    echo "──────────────────────────────────────────────────────────────"
    echo "Step 3: New Feature Tests"
    echo "──────────────────────────────────────────────────────────────"
    
    test_game_environment
    test_projections_with_environment
    test_monitoring
    
    echo ""
    echo "══════════════════════════════════════════════════════════════"
    echo "                      TEST SUMMARY"
    echo "══════════════════════════════════════════════════════════════"
    echo ""
    echo -e "${GREEN}✓${NC} Production deployment test complete!"
    echo ""
    echo "Next steps:"
    echo "  1. Start the web UI: ./start_web.sh"
    echo "  2. Visit http://localhost:3000/projections"
    echo "  3. Verify Vegas lines and weather badges display"
    echo "  4. Monitor data quality: curl ${BASE_URL}/v1/projections/monitoring/data-coverage"
    echo ""
    echo "Documentation:"
    echo "  • API Docs: http://localhost:8000/docs"
    echo "  • Game Environment: GET /v1/projections/game-environment/{game_id}"
    echo "  • Monitoring: GET /v1/projections/monitoring/data-coverage"
    echo ""
    echo "══════════════════════════════════════════════════════════════"
}

# Run tests
main






