#!/bin/bash

################################################################################
# AI SWARM TRADING BOT - FIREWALL CONFIGURATION
################################################################################
# This script configures UFW firewall to allow LAN access to all services
# Run with: sudo ./configure_firewall.sh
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
    echo "          🔒 FIREWALL CONFIGURATION FOR LAN ACCESS 🔒"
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
    echo "Usage: sudo ./configure_firewall.sh"
    exit 1
fi

print_header

echo ""
print_info "This script will configure UFW firewall to allow LAN access"
echo ""

# Get LAN subnet (typically 192.168.x.0/24)
LAN_SUBNET=$(ip route | grep -oP '192\.168\.\d+\.0/24' | head -1)

if [ -z "$LAN_SUBNET" ]; then
    print_warning "Could not auto-detect LAN subnet"
    print_info "Please enter your LAN subnet (e.g., 192.168.8.0/24)"
    read -p "   → " LAN_SUBNET
fi

echo ""
print_info "Using LAN subnet: ${WHITE}$LAN_SUBNET${NC}"
echo ""

# Define ports to open
declare -A PORTS=(
    ["3000"]="Grafana Dashboard"
    ["8000"]="Signal Aggregator API"
    ["3456"]="Freqtrade UI (Consolidated)"
    ["3457"]="Freqtrade Webserver"
    ["9090"]="Prometheus"
    ["9091"]="Metrics Exporter"
    ["5434"]="PostgreSQL Database"
    ["6379"]="Redis"
    ["5679"]="n8n Automation"
)

echo -e "${CYAN}Ports to configure:${NC}"
for port in "${!PORTS[@]}"; do
    echo "  • Port $port - ${PORTS[$port]}"
done
echo ""

read -p "Continue with firewall configuration? (yes/no): " confirm
if [[ ! "$confirm" =~ ^[Yy](es)?$ ]]; then
    print_info "Configuration cancelled"
    exit 0
fi

echo ""
print_info "Configuring firewall rules..."
echo ""

# Enable UFW if not already enabled
if ! ufw status | grep -q "Status: active"; then
    print_info "Enabling UFW firewall..."
    ufw --force enable
    print_success "UFW enabled"
fi

# Allow SSH first (important!)
print_info "Ensuring SSH access is allowed..."
ufw allow 22/tcp comment 'SSH access' 2>/dev/null || true
print_success "SSH access allowed"

# Configure each port
for port in "${!PORTS[@]}"; do
    service_name="${PORTS[$port]}"

    print_info "Configuring port $port ($service_name)..."

    # Remove any existing rules for this port
    ufw delete allow from $LAN_SUBNET to any port $port 2>/dev/null || true

    # Add new rule
    if ufw allow from $LAN_SUBNET to any port $port comment "$service_name"; then
        print_success "Port $port opened for LAN ($service_name)"
    else
        print_error "Failed to open port $port"
    fi
done

echo ""
print_info "Reloading firewall..."
ufw reload

echo ""
print_success "Firewall configuration complete!"
echo ""

# Show current status
echo -e "${CYAN}Current UFW status:${NC}"
ufw status numbered | grep -E "(3000|8000|3456|3457|9090|9091|5434|6379|5679)" || echo "No AI Swarm Bot rules found"

echo ""
echo -e "${GREEN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║                  FIREWALL CONFIGURED SUCCESSFULLY                 ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
echo ""

echo -e "${WHITE}Services accessible from LAN ($LAN_SUBNET):${NC}"
echo ""
LOCAL_IP=$(ip route get 1.1.1.1 | grep -oP 'src \K\S+')
echo "  📊 Grafana:           http://${LOCAL_IP}:3000"
echo "  🤖 Freqtrade UI:      http://${LOCAL_IP}:3456"
echo "  🤖 Freqtrade Web:     http://${LOCAL_IP}:3457"
echo "  📈 Prometheus:        http://${LOCAL_IP}:9090"
echo "  🔌 Aggregator API:    http://${LOCAL_IP}:8000"
echo "  📊 Metrics:           http://${LOCAL_IP}:9091"
echo "  🗄️  PostgreSQL:        ${LOCAL_IP}:5434"
echo "  🔴 Redis:             ${LOCAL_IP}:6379"
echo "  🔄 n8n:               http://${LOCAL_IP}:5679"
echo ""

echo -e "${YELLOW}Security Notes:${NC}"
echo "  • Access is restricted to your LAN ($LAN_SUBNET)"
echo "  • Services are NOT exposed to the internet"
echo "  • Use strong passwords for all services"
echo "  • Consider using VPN for remote access"
echo ""

echo -e "${CYAN}To remove these rules later:${NC}"
echo "  sudo ./remove_firewall_rules.sh"
echo ""
