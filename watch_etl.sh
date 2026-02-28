#!/bin/bash
# Continuous ETL Monitor for macOS

echo "Starting ETL monitor (press Ctrl+C to stop)..."
echo ""

while true; do
    clear
    ./check_etl_progress.sh
    echo ""
    echo "Refreshing in 10 seconds... (Ctrl+C to stop)"
    sleep 10
done













