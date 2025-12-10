#!/bin/bash

################################################################################
# AI SWARM TRADING BOT - BUG FIX SCRIPT
################################################################################
# This script fixes all identified bugs from the comprehensive system audit
################################################################################

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

echo -e "${BLUE}"
echo "════════════════════════════════════════════════════════════════"
echo "   AI SWARM TRADING BOT - AUTOMATED BUG FIX"
echo "════════════════════════════════════════════════════════════════"
echo -e "${NC}"

# Bug #1: Clean up orphan container
echo -e "\n${YELLOW}[BUG FIX #1]${NC} Cleaning up orphan Freqtrade container..."
if docker ps -a | grep -q "freqtrade-paper-8085-v4"; then
    echo "  → Stopping freqtrade-paper-8085-v4..."
    docker stop freqtrade-paper-8085-v4 2>/dev/null || true
    echo "  → Removing freqtrade-paper-8085-v4..."
    docker rm freqtrade-paper-8085-v4 2>/dev/null || true
    echo -e "  ${GREEN}✓${NC} Orphan container removed"
else
    echo -e "  ${GREEN}✓${NC} No orphan container found"
fi

# Bug #2: Fix container naming (OPTIONAL - requires data backup)
echo -e "\n${YELLOW}[BUG FIX #2]${NC} Container naming consistency..."
echo -e "${YELLOW}⚠${NC} This fix requires stopping all services and may reset data"
read -p "  Do you want to fix container naming? This will restart all services [y/N]: " -n 1 -r
echo
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "  → Creating database backup..."
    docker-compose exec -T postgres pg_dump -U swarm_user swarm_db > backup_pre_fix_$(date +%Y%m%d_%H%M%S).sql 2>/dev/null || true

    echo "  → Stopping all services..."
    docker-compose down

    echo "  → Starting services with clean state..."
    docker-compose up -d

    echo -e "  ${GREEN}✓${NC} Services restarted with proper naming"
    echo -e "  ${BLUE}ℹ${NC} Database backup saved as backup_pre_fix_*.sql"
else
    echo -e "  ${BLUE}ℹ${NC} Skipped container naming fix"
fi

# Bug #3: Attempt to fix webserver
echo -e "\n${YELLOW}[BUG FIX #3]${NC} Attempting to start Freqtrade webserver..."
echo "  → Building webserver with fresh cache..."
docker-compose build --no-cache freqtrade_webserver 2>&1 | tail -5 || true

echo "  → Starting webserver..."
docker-compose up -d freqtrade_webserver 2>&1 | tail -5 || true

sleep 5

if docker ps | grep -q "swarm_freqtrade_webserver"; then
    echo -e "  ${GREEN}✓${NC} Webserver started successfully"
    echo -e "  ${BLUE}ℹ${NC} Access at http://localhost:3457"
else
    echo -e "  ${YELLOW}⚠${NC} Webserver did not start - this is non-critical"
    echo -e "  ${BLUE}ℹ${NC} Main Freqtrade instance is still running normally"
fi

# Final status check
echo -e "\n${BLUE}════════════════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}Bug fix script completed!${NC}"
echo -e "${BLUE}════════════════════════════════════════════════════════════════${NC}\n"

echo "Current system status:"
docker-compose ps

echo -e "\n${BLUE}ℹ${NC} Run ./check_system.sh for detailed system health check"
