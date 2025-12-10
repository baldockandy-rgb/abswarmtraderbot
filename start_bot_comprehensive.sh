#!/bin/bash

################################################################################
# AI SWARM TRADING BOT - COMPREHENSIVE STARTUP SCRIPT WITH VALIDATION
################################################################################
# This script starts the bot with full validation and testing
# Based on comprehensive dry-run testing on December 5, 2025
################################################################################

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m'

# Timing constants (in seconds, based on actual testing)
WAIT_DB_INIT=20          # Postgres & Redis initialization
WAIT_AGGREGATOR=15       # Signal aggregator startup
WAIT_FREQTRADE=30        # Freqtrade strategy loading
WAIT_MONITORING=10       # Prometheus & Grafana
WAIT_HEALTH_CHECK=5      # Between health checks

# Print functions
print_header() {
    clear
    echo -e "${CYAN}"
    echo "════════════════════════════════════════════════════════════════"
    echo "   🤖 AI SWARM TRADING BOT - COMPREHENSIVE STARTUP 🤖"
    echo "════════════════════════════════════════════════════════════════"
    echo -e "${NC}"
    echo -e "${WHITE}With Full Validation & Dry-Run Testing${NC}\n"
}

print_section() {
    echo -e "\n${MAGENTA}━━━ $1 ━━━${NC}\n"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_wait() {
    echo -e "${CYAN}⏳${NC} $1"
}

# Progress bar
show_progress() {
    local duration=$1
    local desc=$2
    echo -ne "   ${desc}: "
    for ((i=0; i<duration; i++)); do
        echo -n "▓"
        sleep 1
    done
    echo -e " ${GREEN}Done${NC}"
}

print_header

# ============================================================================
# PHASE 0: PRE-FLIGHT CHECKS
# ============================================================================
print_section "Phase 0: Pre-Flight Checks"

# Check .env
if [ ! -f ".env" ]; then
    print_error ".env file not found!"
    echo "  Create from .env.example: cp .env.example .env"
    exit 1
fi
print_success ".env file found"

# Check docker-compose.yml
if [ ! -f "docker-compose.yml" ]; then
    print_error "docker-compose.yml not found!"
    exit 1
fi
print_success "docker-compose.yml found"

# Check Docker
if ! docker info > /dev/null 2>&1; then
    print_error "Docker is not running!"
    echo "  Please start Docker Desktop or Docker service"
    exit 1
fi
print_success "Docker is running"

# Check Docker DNS configuration
print_info "Checking Docker DNS configuration..."
if [ -f "/etc/docker/daemon.json" ]; then
    if grep -q '"dns"' /etc/docker/daemon.json 2>/dev/null; then
        print_success "Docker DNS configured"
    else
        print_warning "Docker DNS not configured (may cause build issues)"
        print_info "See CLAUDE.md for DNS troubleshooting"
    fi
else
    print_warning "No /etc/docker/daemon.json found"
    print_info "If builds fail, use: DOCKER_BUILDKIT=1 docker build --network=host"
fi

# Load .env
source .env 2>/dev/null || true

# Check trading mode
print_section "Safety Check: Trading Mode"
if [ "$FREQTRADE_DRY_RUN" == "true" ]; then
    print_success "DRY-RUN mode enabled (Safe)"
    echo "  Starting Balance: \$$FREQTRADE_DRY_RUN_WALLET"
else
    print_warning "LIVE TRADING mode detected!"
    echo -e "${RED}⚠ WARNING: This will trade with real money!${NC}"
    read -p "  Are you absolutely sure? Type 'YES' to continue: " confirm
    if [ "$confirm" != "YES" ]; then
        print_info "Startup cancelled for safety"
        exit 0
    fi
fi

# ============================================================================
# PHASE 1: CLEANUP
# ============================================================================
print_section "Phase 1: Cleanup"

# Check for orphan containers
ORPHANS=$(docker ps -a --format '{{.Names}}' | grep -E '(freqtrade-paper|freqtrade-.*-v[0-9])' | grep -v swarm_ || true)
if [ -n "$ORPHANS" ]; then
    print_warning "Found orphan containers:"
    echo "$ORPHANS" | sed 's/^/    - /'
    print_info "Removing orphan containers..."
    echo "$ORPHANS" | xargs -r docker stop 2>/dev/null || true
    echo "$ORPHANS" | xargs -r docker rm 2>/dev/null || true
    print_success "Orphan containers removed"
else
    print_success "No orphan containers found"
fi

# Stop any running services
print_info "Stopping any running services..."
docker-compose down > /dev/null 2>&1 || true
print_success "Services stopped"

# ============================================================================
# PHASE 2: START DATABASE LAYER
# ============================================================================
print_section "Phase 2: Starting Database Layer"
echo -e "${WHITE}Timing: ~${WAIT_DB_INIT}s for initialization${NC}\n"

print_info "Starting PostgreSQL and Redis..."
docker-compose up -d redis postgres

show_progress $WAIT_DB_INIT "Waiting for database initialization"

# Verify databases
print_info "Verifying database connectivity..."
if docker-compose exec -T postgres pg_isready -U swarm_user > /dev/null 2>&1; then
    print_success "PostgreSQL ready"
else
    print_error "PostgreSQL not ready"
    exit 1
fi

if docker exec $(docker ps --format '{{.Names}}' | grep redis | head -1) redis-cli ping > /dev/null 2>&1; then
    print_success "Redis ready"
else
    print_error "Redis not ready"
    exit 1
fi

# ============================================================================
# PHASE 3: START APPLICATION LAYER
# ============================================================================
print_section "Phase 3: Starting Application Layer"
echo -e "${WHITE}Timing: ~${WAIT_AGGREGATOR}s for aggregator startup${NC}\n"

print_info "Starting Signal Aggregator..."
docker-compose up -d signal_aggregator

show_progress $WAIT_AGGREGATOR "Waiting for aggregator startup"

# Verify aggregator
print_info "Verifying Signal Aggregator..."
sleep $WAIT_HEALTH_CHECK
if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
    print_success "Signal Aggregator healthy (port 8000)"
else
    print_error "Signal Aggregator not responding"
    echo "  Check logs: docker-compose logs signal_aggregator"
    exit 1
fi

# ============================================================================
# PHASE 4: START TRADING LAYER
# ============================================================================
print_section "Phase 4: Starting Trading Layer"
echo -e "${WHITE}Timing: ~${WAIT_FREQTRADE}s for strategy loading${NC}\n"

print_info "Starting Freqtrade..."
docker-compose up -d freqtrade

show_progress $WAIT_FREQTRADE "Waiting for Freqtrade strategy loading"

# Verify Freqtrade
print_info "Verifying Freqtrade..."
if docker logs swarm_freqtrade 2>&1 | tail -20 | grep -q "Bot is operational\|Bot heartbeat"; then
    print_success "Freqtrade operational"
    STRATEGY=$(docker logs swarm_freqtrade 2>&1 | grep "strategy_version" | tail -1 | grep -oP "strategy_version: \K[^'\"]+")
    if [ -n "$STRATEGY" ]; then
        echo "  Strategy: $STRATEGY"
    fi
else
    print_warning "Freqtrade may still be starting..."
    echo "  Check logs: docker logs swarm_freqtrade"
fi

# ============================================================================
# PHASE 5: START MONITORING LAYER
# ============================================================================
print_section "Phase 5: Starting Monitoring Layer"
echo -e "${WHITE}Timing: ~${WAIT_MONITORING}s for initialization${NC}\n"

print_info "Starting Prometheus, Grafana, and Metrics Exporter..."
docker-compose up -d prometheus grafana metrics_exporter n8n

show_progress $WAIT_MONITORING "Waiting for monitoring stack"

# Verify monitoring
print_info "Verifying monitoring services..."

sleep $WAIT_HEALTH_CHECK

if curl -sf http://localhost:9090/-/healthy > /dev/null 2>&1; then
    print_success "Prometheus healthy (port 9090)"
else
    print_warning "Prometheus not ready yet"
fi

if curl -sf http://localhost:3000/api/health > /dev/null 2>&1; then
    print_success "Grafana healthy (port 3000)"
else
    print_warning "Grafana not ready yet"
fi

if curl -sf http://localhost:9091/metrics > /dev/null 2>&1; then
    print_success "Metrics Exporter healthy (port 9091)"
else
    print_warning "Metrics Exporter not ready yet"
fi

# ============================================================================
# PHASE 6: COMPREHENSIVE VALIDATION
# ============================================================================
print_section "Phase 6: System Validation"

# Database tables
TABLE_COUNT=$(PGPASSWORD="$POSTGRES_PASSWORD" psql -h localhost -p 5434 -U swarm_user -d swarm_db -t -c "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema='public';" 2>/dev/null | tr -d ' ')
if [ "$TABLE_COUNT" -gt 0 ]; then
    print_success "Database tables initialized ($TABLE_COUNT tables)"
else
    print_warning "Database tables may not be initialized"
fi

# Signal stats
if STATS=$(curl -sf http://localhost:8000/stats 2>/dev/null); then
    PAIRS=$(echo "$STATS" | python3 -c "import sys,json; data=json.load(sys.stdin); print(data.get('pairs_tracked', 0))" 2>/dev/null || echo "0")
    SOURCES=$(echo "$STATS" | python3 -c "import sys,json; data=json.load(sys.stdin); print(len(data.get('source_performance', {})))" 2>/dev/null || echo "0")
    print_success "Aggregator tracking $PAIRS pairs, $SOURCES sources"
else
    print_warning "Could not retrieve aggregator stats"
fi

# ============================================================================
# PHASE 7: QUICK DRY-RUN TEST (OPTIONAL)
# ============================================================================
print_section "Phase 7: Quick Dry-Run Test"

read -p "Run quick dry-run test? [Y/n]: " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Nn]$ ]]; then
    print_info "Generating test signals..."

    # Run mock agent for 30 seconds
    timeout 30 python3 agents/mock_testing_agent.py > /dev/null 2>&1 &
    AGENT_PID=$!

    show_progress 30 "Running mock agent"

    # Check for new signals
    sleep 5
    NEW_STATS=$(curl -sf http://localhost:8000/stats 2>/dev/null)
    PENDING=$(echo "$NEW_STATS" | python3 -c "import sys,json; data=json.load(sys.stdin); print(data.get('pending_signals', 0))" 2>/dev/null || echo "0")

    if [ "$PENDING" -gt 0 ]; then
        print_success "Test signals generated ($PENDING pending)"
    else
        print_info "No pending signals yet (may need more time)"
    fi
fi

# ============================================================================
# PHASE 8: STARTUP SUMMARY
# ============================================================================
print_section "Startup Complete!"

echo -e "${WHITE}Service Summary:${NC}"
docker-compose ps

echo -e "\n${WHITE}Access Points:${NC}"
print_info "Signal Aggregator API: http://localhost:8000"
print_info "API Documentation: http://localhost:8000/docs"
print_info "Prometheus: http://localhost:9090"
print_info "Grafana: http://localhost:3000"
print_info "  Login: admin / (password from .env)"

echo -e "\n${WHITE}Trading Configuration:${NC}"
if [ "$FREQTRADE_DRY_RUN" == "true" ]; then
    print_success "Mode: DRY-RUN (Safe)"
    echo "  Starting Balance: \$$FREQTRADE_DRY_RUN_WALLET"
else
    print_warning "Mode: LIVE TRADING!"
fi

echo -e "\n${WHITE}Quick Commands:${NC}"
echo "  System status:    ./check_system.sh"
echo "  View logs:        docker-compose logs -f [service]"
echo "  Test signals:     cd agents && python3 mock_testing_agent.py"
echo "  Aggregator stats: curl http://localhost:8000/stats"
echo "  Stop bot:         ./stop_bot.sh"

echo -e "\n${GREEN}✓ AI Swarm Trading Bot started successfully!${NC}\n"
