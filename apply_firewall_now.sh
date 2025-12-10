#!/bin/bash

################################################################################
# QUICK FIREWALL CONFIGURATION - APPLY NOW
################################################################################
# This script applies firewall rules immediately for the current session
# Run with: sudo ./apply_firewall_now.sh
################################################################################

set -e

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
RED='\033[0;31m'
NC='\033[0m'

# Check if running as root
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}This script must be run with sudo${NC}"
    echo "Usage: sudo ./apply_firewall_now.sh"
    exit 1
fi

echo -e "${CYAN}Configuring firewall for AI Swarm Trading Bot...${NC}"
echo ""

# Get LAN subnet
LAN_SUBNET=$(ip route | grep -oP '192\.168\.\d+\.0/24' | head -1)

if [ -z "$LAN_SUBNET" ]; then
    echo -e "${RED}Could not detect LAN subnet${NC}"
    exit 1
fi

echo -e "${BLUE}Using LAN subnet: $LAN_SUBNET${NC}"

# Enable UFW if not already enabled
if ! ufw status | grep -q "Status: active"; then
    echo -e "${BLUE}Enabling UFW...${NC}"
    ufw --force enable
fi

# Ensure SSH is allowed
ufw allow 22/tcp comment 'SSH access' 2>/dev/null || true

# Define ports
declare -a PORTS=(3000 8000 3456 3457 9090 9091 5434 6379 5679)
declare -a NAMES=("Grafana" "Aggregator" "Freqtrade-UI" "Freqtrade-Web" "Prometheus" "Metrics" "PostgreSQL" "Redis" "n8n")

# Apply rules
for i in "${!PORTS[@]}"; do
    port="${PORTS[$i]}"
    name="${NAMES[$i]}"

    echo -e "${BLUE}Configuring port $port ($name)...${NC}"

    # Remove existing rule
    ufw delete allow from $LAN_SUBNET to any port $port 2>/dev/null || true

    # Add new rule
    ufw allow from $LAN_SUBNET to any port $port comment "$name" >/dev/null 2>&1
    echo -e "${GREEN}✓ Port $port configured${NC}"
done

echo ""
echo -e "${BLUE}Reloading firewall...${NC}"
ufw reload >/dev/null 2>&1

echo ""
echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
echo -e "${GREEN}    FIREWALL CONFIGURED SUCCESSFULLY${NC}"
echo -e "${GREEN}═══════════════════════════════════════════════════════${NC}"
echo ""

# Get local IP
LOCAL_IP=$(ip route get 1.1.1.1 | grep -oP 'src \K\S+')

echo -e "${CYAN}Services accessible from LAN:${NC}"
echo ""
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

echo -e "${BLUE}Active rules:${NC}"
ufw status numbered | grep -E "(3000|8000|3456|3457|9090|9091|5434|6379|5679)"
echo ""
