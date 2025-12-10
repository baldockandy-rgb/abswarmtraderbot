#!/bin/bash
#
# Weekly Strategy Repository Sync Script
# Runs the strategy_manager service to check for updates
#

set -e

# Change to project directory
cd "$(dirname "$0")"

echo "=========================================="
echo "Strategy Repository Sync - $(date)"
echo "=========================================="

# Check if postgres is running
if ! docker ps | grep -q swarm_postgres; then
    echo "Error: PostgreSQL container is not running"
    echo "Please start it with: docker-compose up -d postgres redis"
    exit 1
fi

# Run strategy sync
echo "Starting strategy synchronization..."
docker-compose run --rm strategy_manager

# Show sync results
echo ""
echo "=========================================="
echo "Sync Results:"
echo "=========================================="
docker-compose exec -T postgres psql -U swarm_user -d swarm_db -c "
    SELECT
        name,
        display_name,
        status,
        current_version,
        category,
        last_updated
    FROM strategies
    WHERE id > 1
    ORDER BY last_updated DESC;
"

echo ""
echo "=========================================="
echo "Sync completed at $(date)"
echo "=========================================="
