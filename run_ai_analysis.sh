#!/bin/bash
#
# Run AI Analysis Pipeline
# Analyzes top strategies using Claude API
#

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
cd "$SCRIPT_DIR"

echo "==========================================" 
echo "AI Analysis Pipeline - $(date)"
echo "=========================================="

# Check API key
if [ -z "$ANTHROPIC_API_KEY" ]; then
    echo "Error: ANTHROPIC_API_KEY environment variable not set"
    echo ""
    echo "Please set your Claude API key:"
    echo "  export ANTHROPIC_API_KEY='your-api-key-here'"
    echo ""
    exit 1
fi

# Check PostgreSQL
if ! docker ps | grep -q swarm_postgres; then
    echo "Error: PostgreSQL container is not running"
    echo "Starting required services..."
    docker-compose up -d postgres redis
    sleep 5
fi

# Run AI analysis
echo ""
echo "Running AI analysis pipeline..."
echo ""

POSTGRES_HOST=localhost POSTGRES_PORT=5434 python3 -m ai_agents.ai_orchestrator "$@"

echo ""
echo "==========================================" 
echo "AI Analysis Complete - $(date)"
echo "=========================================="
