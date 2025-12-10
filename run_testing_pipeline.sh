#!/bin/bash
#
# Run Testing Pipeline
# Executes the complete automated testing workflow
#

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "=========================================="
echo "Starting Testing Pipeline - $(date)"
echo "=========================================="

# Check if postgres is running
if ! docker ps | grep -q swarm_postgres; then
    echo "Error: PostgreSQL container is not running"
    echo "Starting required services..."
    docker-compose up -d postgres redis
    sleep 5
fi

# Run testing pipeline
echo ""
echo "Running testing pipeline..."
echo ""

python3 -m testing_pipeline.orchestrator

# Show results summary
echo ""
echo "=========================================="
echo "Pipeline Results Summary"
echo "=========================================="

docker-compose exec -T postgres psql -U swarm_user -d swarm_db -c "
    SELECT
        s.name,
        sr.overall_rank,
        sr.composite_score,
        sr.profit_score,
        sr.risk_score
    FROM strategy_rankings sr
    JOIN strategies s ON sr.strategy_id = s.id
    WHERE sr.ranking_date = CURRENT_DATE
    ORDER BY sr.overall_rank
    LIMIT 10;
" 2>/dev/null || echo "Rankings not yet available - check logs for details"

echo ""
echo "=========================================="
echo "Pipeline completed - $(date)"
echo "=========================================="
