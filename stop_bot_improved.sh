#!/bin/bash

################################################################################
# AI SWARM TRADING BOT - IMPROVED SHUTDOWN SCRIPT
################################################################################
# Enhanced version with better container detection and cleanup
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
    echo "      🛑 AI SWARM TRADING BOT - SHUTDOWN (Improved) 🛑"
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

print_header

# Check trading mode safety
print_section "Safety Check"

if [ -f ".env" ]; then
    source .env 2>/dev/null || true

    if [ "$FREQTRADE_DRY_RUN" == "false" ]; then
        echo -e "${RED}⚠ WARNING: Bot is running in LIVE TRADING mode!${NC}"
        echo ""
        read -p "  Are you sure you want to stop LIVE trading? [y/N]: " -n 1 -r
        echo
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            print_info "Shutdown cancelled"
            exit 0
        fi
    else
        print_success "Dry-run mode detected (safe to stop)"
    fi
else
    print_warning ".env file not found - cannot verify trading mode"
fi

# Check for running containers
print_section "Detecting Running Containers"

SWARM_CONTAINERS=()
for container in $(docker ps --format '{{.Names}}' | grep -E '(swarm_|.*swarm.*)' || true); do
    SWARM_CONTAINERS+=("$container")
done

if [ ${#SWARM_CONTAINERS[@]} -eq 0 ]; then
    print_warning "No Swarm Trading Bot containers are currently running"
    exit 0
fi

echo -e "${WHITE}Found ${#SWARM_CONTAINERS[@]} running container(s):${NC}"
for container in "${SWARM_CONTAINERS[@]}"; do
    STATUS=$(docker inspect --format='{{.State.Status}}' "$container")
    UPTIME=$(docker inspect --format='{{.State.StartedAt}}' "$container" | cut -d'T' -f1)
    echo "  • $container ($STATUS, started: $UPTIME)"
done

echo ""
read -p "  Stop these containers? [Y/n]: " -n 1 -r
echo
if [[ $REPLY =~ ^[Nn]$ ]]; then
    print_info "Shutdown cancelled"
    exit 0
fi

# Optional: Create database backup before shutdown
print_section "Database Backup (Optional)"

read -p "  Create database backup before shutdown? [Y/n]: " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Nn]$ ]]; then
    print_info "Creating database backup..."
    BACKUP_FILE="backup_before_stop_$(date +%Y%m%d_%H%M%S).sql"

    # Find postgres container
    POSTGRES_CONTAINER=$(docker ps --format '{{.Names}}' | grep 'postgres' | head -1)
    if [ -n "$POSTGRES_CONTAINER" ]; then
        if docker exec "$POSTGRES_CONTAINER" pg_dump -U swarm_user swarm_db > "$BACKUP_FILE" 2>/dev/null; then
            print_success "Backup saved as $BACKUP_FILE"
        else
            print_warning "Backup failed (container may not be fully running)"
        fi
    else
        print_warning "PostgreSQL container not found"
    fi
fi

# Stop services
print_section "Stopping Services"

print_info "Stopping all AI Swarm Trading Bot services..."
docker-compose down

# Check if any swarm containers still running (including orphans)
print_section "Cleanup Check"

REMAINING=()
for container in $(docker ps --format '{{.Names}}' | grep -E '(swarm_|freqtrade-)' || true); do
    REMAINING+=("$container")
done

if [ ${#REMAINING[@]} -gt 0 ]; then
    print_warning "Found ${#REMAINING[@]} container(s) still running:"
    for container in "${REMAINING[@]}"; do
        echo "    - $container"
    done

    echo ""
    read -p "  Force stop these containers? [y/N]: " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        for container in "${REMAINING[@]}"; do
            print_info "Force stopping $container..."
            docker stop "$container" 2>/dev/null || true
            docker rm "$container" 2>/dev/null || true
        done
        print_success "Remaining containers stopped"
    fi
else
    print_success "All containers stopped cleanly"
fi

# Optional: Remove volumes
print_section "Volume Cleanup (Optional)"

echo -e "${YELLOW}⚠ WARNING: Removing volumes will DELETE ALL DATA!${NC}"
read -p "  Remove Docker volumes (database, logs, etc.)? [y/N]: " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    print_warning "Removing volumes..."
    docker-compose down -v
    print_success "Volumes removed"
else
    print_info "Volumes preserved"
fi

# Final status
print_section "Shutdown Complete"

STILL_RUNNING=$(docker ps --format '{{.Names}}' | grep -E '(swarm_|freqtrade-)' | wc -l)

if [ "$STILL_RUNNING" -eq 0 ]; then
    print_success "All AI Swarm Trading Bot services stopped successfully"
else
    print_warning "$STILL_RUNNING container(s) still running"
    echo ""
    docker ps --format "table {{.Names}}\t{{.Status}}" | grep -E '(NAMES|swarm_|freqtrade-)'
fi

echo ""
print_info "To start the bot again, run: ./start_bot.sh or ./start_bot_improved.sh"
echo ""
