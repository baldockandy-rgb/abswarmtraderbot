#!/bin/bash

################################################################################
# AI SWARM TRADING BOT - REMOVE FIREWALL RULES
################################################################################
# This script removes UFW firewall rules for AI Swarm Trading Bot
# Run with: sudo ./remove_firewall_rules.sh
################################################################################

set -e

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m'

print_header() {
    echo -e "${CYAN}"
    echo "════════════════════════════════════════════════════════════════════════"
    echo "          🔒 REMOVE FIREWALL RULES 🔒"
    echo "════════════════════════════════════════════════════════════════════════"
    echo -e "${NC}"
}

print_success() {
    echo -e "${GREEN}✓${NC} $1"
}

print_error() {
    echo -e "${RED}✗${NC} $1"
}

print_info() {
    echo -e "${BLUE}ℹ${NC} $1"
}

print_warning() {
    echo -e "${YELLOW}⚠${NC} $1"
}

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    print_error "This script must be run with sudo"
    echo "Usage: sudo ./remove_firewall_rules.sh"
    exit 1
fi

print_header

echo ""
print_warning "This will remove firewall rules for AI Swarm Trading Bot services"
print_info "Services will no longer be accessible from LAN devices"
echo ""

read -p "Continue? (yes/no): " confirm
if [[ ! "$confirm" =~ ^[Yy](es)?$ ]]; then
    print_info "Operation cancelled"
    exit 0
fi

echo ""
print_info "Removing firewall rules..."
echo ""

# Ports to remove
PORTS=(3000 8000 3456 3457 9090 9091 5434 6379 5679)

for port in "${PORTS[@]}"; do
    print_info "Removing rules for port $port..."

    # Get rule numbers for this port (in reverse order to delete correctly)
    rule_numbers=$(ufw status numbered | grep "ALLOW.*$port " | awk '{print $1}' | tr -d '[]' | tac)

    if [ -n "$rule_numbers" ]; then
        for rule_num in $rule_numbers; do
            yes | ufw delete $rule_num 2>/dev/null || true
        done
        print_success "Removed rules for port $port"
    else
        print_info "No rules found for port $port"
    fi
done

echo ""
print_info "Reloading firewall..."
ufw reload

echo ""
print_success "Firewall rules removed!"
echo ""

# Show remaining status
echo -e "${CYAN}Current UFW status:${NC}"
ufw status numbered | head -20

echo ""
print_info "AI Swarm Trading Bot services are no longer accessible from LAN"
echo ""
