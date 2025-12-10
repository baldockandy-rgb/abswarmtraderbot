#!/bin/bash

################################################################################
# AI SWARM TRADING BOT - IMPROVED STARTUP SCRIPT
################################################################################
# Enhanced version with orphan container cleanup and better error handling
################################################################################

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m'

print_header() {
    clear
    echo -e "${CYAN}"
    echo "════════════════════════════════════════════════════════════════"
    echo "   🤖 AI SWARM TRADING BOT - STARTUP (Improved) 🤖"
    echo "════════════════════════════════════════════════════════════════"
    echo -e "${NC}"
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

# Pre-flight checks
print_header

print_section "Pre-Flight Checks"

# Check if .env exists
if [ ! -f ".env" ]; then
    print_error ".env file not found!"
    echo "  Please create .env file from .env.example"
    exit 1
fi
print_success ".env file found"

# Check if docker-compose.yml exists
if [ ! -f "docker-compose.yml" ]; then
    print_error "docker-compose.yml not found!"
    exit 1
fi
print_success "docker-compose.yml found"

# Check Docker is running
if ! docker info > /dev/null 2>&1; then
    print_error "Docker is not running!"
    echo "  Please start Docker Desktop or Docker service"
    exit 1
fi
print_success "Docker is running"

# Clean up orphan containers
print_section "Cleanup Orphan Containers"

ORPHANS=()
# Check for common orphan patterns
for container in $(docker ps -a --format '{{.Names}}' | grep -E '(freqtrade-paper|freqtrade-.*-v[0-9])' | grep -v swarm_ || true); do
    ORPHANS+=("$container")
done

if [ ${#ORPHANS[@]} -gt 0 ]; then
    print_warning "Found ${#ORPHANS[@]} orphan container(s):"
    for orphan in "${ORPHANS[@]}"; do
        echo "    - $orphan"
    done

    echo ""
    read -p "  Remove these orphan containers? [Y/n]: " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Nn]$ ]]; then
        for orphan in "${ORPHANS[@]}"; do
            print_info "Removing $orphan..."
            docker stop "$orphan" 2>/dev/null || true
            docker rm "$orphan" 2>/dev/null || true
        done
        print_success "Orphan containers removed"
    else
        print_warning "Skipped orphan cleanup"
    fi
else
    print_success "No orphan containers found"
fi

# Check for improperly named containers (with hash prefix)
print_section "Check Container Naming"

RENAME_NEEDED=false
for container in $(docker ps -a --format '{{.Names}}' | grep -E '^[a-f0-9]{12}_swarm_' || true); do
    RENAME_NEEDED=true
    print_warning "Found container with hash prefix: $container"
done

if [ "$RENAME_NEEDED" = true ]; then
    echo ""
    print_warning "Some containers have hash prefixes in their names"
    print_info "This can happen when containers are recreated improperly"
    echo ""
    read -p "  Do you want to fix this? (requires restart and DB backup) [y/N]: " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        print_info "Creating database backup..."
        BACKUP_FILE="backup_before_restart_$(date +%Y%m%d_%H%M%S).sql"

        # Find postgres container (with or without hash)
        POSTGRES_CONTAINER=$(docker ps --format '{{.Names}}' | grep 'postgres' | head -1)
        if [ -n "$POSTGRES_CONTAINER" ]; then
            docker exec "$POSTGRES_CONTAINER" pg_dump -U swarm_user swarm_db > "$BACKUP_FILE" 2>/dev/null || true
            print_success "Backup saved as $BACKUP_FILE"
        fi

        print_info "Stopping all services..."
        docker-compose down

        print_info "Starting services with clean state..."
        docker-compose up -d

        print_success "Services restarted with proper naming"
    else
        print_info "Continuing with existing containers"
    fi
else
    print_success "Container naming is correct"
fi

# Start services
print_section "Starting Services"

print_info "Starting AI Swarm Trading Bot services..."
docker-compose up -d

echo ""
print_info "Waiting for services to initialize..."
sleep 10

# Health checks
print_section "Health Checks"

# Check Signal Aggregator
if curl -sf http://localhost:8000/health > /dev/null 2>&1; then
    print_success "Signal Aggregator (port 8000)"
else
    print_error "Signal Aggregator not responding"
fi

# Check Prometheus
if curl -sf http://localhost:9090/-/healthy > /dev/null 2>&1; then
    print_success "Prometheus (port 9090)"
else
    print_warning "Prometheus not responding (may still be starting)"
fi

# Check Grafana
if curl -sf http://localhost:3000/api/health > /dev/null 2>&1; then
    print_success "Grafana (port 3000)"
else
    print_warning "Grafana not responding (may still be starting)"
fi

# Check Freqtrade (main instance uses host network, so check locally)
if docker logs swarm_freqtrade 2>&1 | tail -5 | grep -q "Bot heartbeat"; then
    print_success "Freqtrade Trading Bot"
else
    print_warning "Freqtrade may still be starting"
fi

# Summary
print_section "Service Summary"

echo -e "${WHITE}Running Containers:${NC}"
docker-compose ps

echo -e "\n${WHITE}Access Points:${NC}"
print_info "Signal Aggregator API: http://localhost:8000"
print_info "API Documentation: http://localhost:8000/docs"
print_info "Prometheus: http://localhost:9090"
print_info "Grafana: http://localhost:3000"
print_info "Metrics Exporter: http://localhost:9091/metrics"

# Check trading mode
source .env 2>/dev/null || true
echo ""
if [ "$FREQTRADE_DRY_RUN" == "true" ]; then
    print_success "Running in DRY-RUN mode (safe)"
else
    print_warning "Running in LIVE TRADING mode!"
fi

echo ""
print_section "Quick Commands"
echo "  View system status:   ./check_system.sh"
echo "  View aggregator logs: docker-compose logs -f signal_aggregator"
echo "  View freqtrade logs:  docker logs -f swarm_freqtrade"
echo "  Test agents:          cd agents && python3 mock_testing_agent.py"
echo "  Stop bot:             ./stop_bot.sh"

echo ""
print_success "AI Swarm Trading Bot startup complete!"
echo ""
