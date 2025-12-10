#!/bin/bash

echo "================================================================"
echo "   AI SWARM TRADING BOT - SYSTEM STATUS CHECK"
echo "================================================================"
echo ""

# Colors
GREEN='\033[0;32m'
RED='\033[0;31m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

check_container() {
    # Check using docker ps (works for all containers, not just compose)
    local container_pattern="$1"
    local display_name="$2"

    if docker ps --format "{{.Names}}" | grep -q "$container_pattern"; then
        echo -e "${GREEN}✓${NC} $display_name is running"
        return 0
    else
        echo -e "${RED}✗${NC} $display_name is NOT running"
        return 1
    fi
}

echo "1. Docker Services Status:"
echo "----------------------------"
check_container "swarm_aggregator" "signal_aggregator"
check_container "swarm_postgres" "postgres"
check_container "swarm_redis" "redis"
check_container "swarm_prometheus" "prometheus"
check_container "swarm_grafana" "grafana"
check_container "swarm_freqtrade" "freqtrade"
check_container "swarm_freqtrade_webserver" "freqtrade_webserver"
check_container "swarm_metrics" "metrics_exporter"
echo ""

echo "2. API Endpoints:"
echo "----------------------------"
if curl -s http://localhost:8000/health > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Signal Aggregator API (http://localhost:8000)"
else
    echo -e "${RED}✗${NC} Signal Aggregator API not responding"
fi

if curl -s http://localhost:9090 > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Prometheus (http://localhost:9090)"
else
    echo -e "${RED}✗${NC} Prometheus not responding"
fi

if curl -s http://localhost:3000 > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Grafana (http://localhost:3000)"
else
    echo -e "${RED}✗${NC} Grafana not responding"
fi
echo ""

echo "3. Database Connectivity:"
echo "----------------------------"
if docker-compose exec -T postgres pg_isready -U swarm_user > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} PostgreSQL is ready"
    # Check tables
    TABLE_COUNT=$(docker-compose exec -T postgres psql -U swarm_user -d swarm_db -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';" 2>/dev/null | tr -d ' ')
    if [ "$TABLE_COUNT" -ge "4" ]; then
        echo -e "${GREEN}✓${NC} Database tables exist ($TABLE_COUNT tables)"
    else
        echo -e "${YELLOW}⚠${NC} Database may need initialization"
    fi
else
    echo -e "${RED}✗${NC} PostgreSQL not responding"
fi

if docker-compose exec -T redis redis-cli ping > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Redis is responding"
else
    echo -e "${RED}✗${NC} Redis not responding"
fi
echo ""

echo "4. Signal Statistics:"
echo "----------------------------"
STATS=$(curl -s http://localhost:8000/stats 2>/dev/null)
if [ $? -eq 0 ]; then
    echo "$STATS" | python3 -c "
import sys, json
try:
    data = json.load(sys.stdin)
    print(f'Pending signals: {data.get(\"pending_signals\", 0)}')
    print(f'Pairs tracked: {data.get(\"pairs_tracked\", 0)}')
    perf = data.get('source_performance', {})
    if perf:
        print(f'Active sources: {len(perf)}')
    else:
        print('Active sources: 0')
except:
    print('Could not parse stats')
"
else
    echo -e "${RED}✗${NC} Cannot retrieve stats"
fi
echo ""

echo "5. Recent Activity:"
echo "----------------------------"
docker-compose exec -T postgres psql -U swarm_user -d swarm_db -t -c "
SELECT 
    COUNT(*) as total_signals,
    COUNT(DISTINCT source) as unique_sources,
    MAX(timestamp) as latest_signal
FROM signals
WHERE timestamp > NOW() - INTERVAL '1 hour';
" 2>/dev/null || echo "No recent signal data"
echo ""

echo "6. System Resources:"
echo "----------------------------"
echo "Docker containers:"
docker stats --no-stream --format "table {{.Name}}\t{{.CPUPerc}}\t{{.MemUsage}}" | head -10
echo ""

echo "7. Configuration Check:"
echo "----------------------------"
if grep -q "FREQTRADE_DRY_RUN=true" .env 2>/dev/null; then
    echo -e "${GREEN}✓${NC} Dry-run mode ENABLED (safe for testing)"
elif grep -q "FREQTRADE_DRY_RUN=false" .env 2>/dev/null; then
    echo -e "${YELLOW}⚠${NC} LIVE TRADING MODE - Using real money!"
else
    echo -e "${YELLOW}⚠${NC} Dry-run setting not found in .env"
fi

if [ -f ".env" ]; then
    echo -e "${GREEN}✓${NC} .env file exists"
else
    echo -e "${RED}✗${NC} .env file missing"
fi
echo ""

echo "================================================================"
echo "System check complete!"
echo "================================================================"
echo ""
echo "Quick Actions:"
echo "  View logs:     docker-compose logs -f signal_aggregator"
echo "  Test signals:  cd agents && python3 mock_testing_agent.py"
echo "  View stats:    curl http://localhost:8000/stats"
echo "  Grafana:       http://localhost:3000"
echo ""
