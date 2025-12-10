#!/bin/bash

################################################################################
# AI SWARM TRADING BOT - STARTUP SCRIPT (Updated for Host Networking)
################################################################################
# This script starts the AI Swarm Trading Bot with the DNS fix applied
# Uses host networking for Freqtrade to resolve Binance API connection issues
################################################################################

set -e  # Exit on error

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
WHITE='\033[1;37m'
NC='\033[0m' # No Color

print_header() {
    clear
    echo -e "${CYAN}"
    echo "════════════════════════════════════════════════════════════════════════"
    echo "             🤖 AI SWARM TRADING BOT - STARTUP 🤖"
    echo "════════════════════════════════════════════════════════════════════════"
    echo -e "${NC}"
}

print_section() {
    echo -e "\n${WHITE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${MAGENTA}$1${NC}"
    echo -e "${WHITE}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}\n"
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

check_prerequisites() {
    print_section "Checking Prerequisites"

    local has_error=0

    # Check Docker
    if command -v docker &> /dev/null; then
        print_success "Docker is installed"
    else
        print_error "Docker is NOT installed"
        has_error=1
    fi

    # Check Docker Compose
    if command -v docker-compose &> /dev/null || docker compose version &> /dev/null; then
        print_success "Docker Compose is available"
    else
        print_error "Docker Compose is NOT available"
        has_error=1
    fi

    # Check if Docker daemon is running
    if docker info &> /dev/null; then
        print_success "Docker daemon is running"
    else
        print_error "Docker daemon is NOT running"
        has_error=1
    fi

    # Check if .env exists
    if [ -f ".env" ]; then
        print_success ".env file exists"
    else
        print_error ".env file not found"
        print_info "Run the interactive setup: ./start_bot.sh"
        has_error=1
    fi

    if [ $has_error -eq 1 ]; then
        echo ""
        print_error "Please install missing prerequisites before continuing"
        exit 1
    fi

    echo ""
    print_success "All prerequisites met!"
    sleep 1
}

stop_old_containers() {
    print_section "Stopping Old Containers"

    print_info "Stopping any existing containers..."

    # Stop old Freqtrade containers
    docker stop swarm_freqtrade swarm_freqtrade_webserver 2>/dev/null || true

    print_success "Old containers stopped"
    sleep 1
}

start_core_services() {
    print_section "Starting Core Services"

    print_info "Starting PostgreSQL, Redis, Signal Aggregator, Prometheus, Grafana..."
    echo ""

    # Start core services (everything except Freqtrade)
    if docker-compose up -d postgres redis signal_aggregator prometheus grafana metrics_exporter 2>&1 | tee /tmp/docker_core_start.log; then
        print_success "Core services started successfully"
    else
        print_error "Failed to start core services"
        echo "Check /tmp/docker_core_start.log for details"
        exit 1
    fi

    echo ""
    print_info "Waiting for core services to initialize (15 seconds)..."
    for i in {1..15}; do
        echo -n "."
        sleep 1
    done
    echo ""

    print_success "Core services initialized"
    sleep 1
}

start_freqtrade_hostnet() {
    print_section "Starting Freqtrade (Host Networking)"

    print_info "Starting Freqtrade with DNS fix (host networking mode)..."
    echo ""

    # Start Freqtrade with host networking
    if docker-compose -f docker-compose.freqtrade-hostnet.yml up -d 2>&1 | tee /tmp/docker_freqtrade_start.log; then
        print_success "Freqtrade started with host networking"
    else
        print_error "Failed to start Freqtrade"
        echo "Check /tmp/docker_freqtrade_start.log for details"
        exit 1
    fi

    echo ""
    print_info "Waiting for Freqtrade to initialize (20 seconds)..."
    for i in {1..20}; do
        echo -n "."
        sleep 1
    done
    echo ""

    print_success "Freqtrade initialized"
    sleep 1
}

install_redis_module() {
    print_section "Installing Python Dependencies"

    print_info "Checking if redis module needs installation..."

    # Check if redis is already installed
    if docker exec swarm_freqtrade_hostnet python3 -c "import redis" 2>/dev/null; then
        print_success "Redis module already installed"
        return 0
    fi

    print_warning "Redis module not found, installing..."

    # Check if wheel files exist
    if [ -d "/tmp/python_wheels" ] && [ -f "/tmp/python_wheels/redis-7.1.0-py3-none-any.whl" ]; then
        print_info "Using cached wheel files..."

        # Copy to container
        docker cp /tmp/python_wheels swarm_freqtrade_hostnet:/tmp/ 2>/dev/null || true

        # Install from wheels
        if docker exec swarm_freqtrade_hostnet pip install --no-index --find-links /tmp/python_wheels redis 2>&1 | grep -q "Successfully installed"; then
            print_success "Redis module installed from cache"

            # Restart Freqtrade to load the module
            print_info "Restarting Freqtrade to load new module..."
            docker-compose -f docker-compose.freqtrade-hostnet.yml restart
            sleep 10

            print_success "Freqtrade restarted"
            return 0
        fi
    fi

    print_warning "Cached wheels not found. Redis module may need manual installation."
    print_info "If strategy fails to load, run: docker exec swarm_freqtrade_hostnet pip install redis"
}

verify_services() {
    print_section "Verifying Services"

    local all_ok=1

    # Check Docker containers
    print_info "Checking container status..."
    sleep 2

    services=("signal_aggregator" "postgres" "redis" "prometheus" "grafana" "freqtrade_hostnet")

    for service in "${services[@]}"; do
        if docker ps --format "table {{.Names}}\t{{.Status}}" | grep -q "swarm_${service}.*Up"; then
            print_success "$service is running"
        else
            print_error "$service is NOT running"
            all_ok=0
        fi
    done

    echo ""

    # Check API endpoints
    print_info "Checking API endpoints..."
    sleep 2

    if curl -s http://localhost:8000/health > /dev/null 2>&1; then
        print_success "Signal Aggregator API is responding"
    else
        print_warning "Signal Aggregator API not responding yet (may need more time)"
    fi

    if curl -s http://localhost:3000 > /dev/null 2>&1; then
        print_success "Grafana is accessible"
    else
        print_warning "Grafana not responding yet (may need more time)"
    fi

    if curl -s http://localhost:9090 > /dev/null 2>&1; then
        print_success "Prometheus is accessible"
    else
        print_warning "Prometheus not responding yet (may need more time)"
    fi

    echo ""

    # Check Freqtrade status
    print_info "Checking Freqtrade operational status..."
    sleep 2

    if docker logs swarm_freqtrade_hostnet 2>&1 | grep -q "state='RUNNING'"; then
        print_success "Freqtrade bot is OPERATIONAL"
    elif docker logs swarm_freqtrade_hostnet 2>&1 | grep -q "Bot is operational"; then
        print_success "Freqtrade bot is OPERATIONAL"
    else
        print_warning "Freqtrade may still be initializing"
        print_info "Check logs with: docker logs swarm_freqtrade_hostnet"
    fi

    if [ $all_ok -eq 0 ]; then
        print_warning "Some services may need more time to start"
        print_info "Run './check_system.sh' in a few minutes to verify"
    fi
}

show_access_info() {
    clear
    echo -e "${GREEN}"
    echo "════════════════════════════════════════════════════════════════════════"
    echo "                 🎉 AI SWARM TRADING BOT STARTED! 🎉"
    echo "════════════════════════════════════════════════════════════════════════"
    echo -e "${NC}"
    echo ""

    # Load credentials from .env
    source .env 2>/dev/null || true

    # Determine mode
    if [ "$FREQTRADE_DRY_RUN" == "true" ]; then
        echo -e "${WHITE}Trading Mode:${NC} ${GREEN}DRY-RUN (Safe - No Real Money)${NC}"
    else
        echo -e "${WHITE}Trading Mode:${NC} ${RED}⚠️  LIVE TRADING (Real Money at Risk!)${NC}"
    fi
    echo ""

    echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║                        ACCESS INFORMATION                         ║${NC}"
    echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
    echo ""

    echo -e "${WHITE}📊 GRAFANA DASHBOARD${NC}"
    echo -e "   ${BLUE}URL:${NC}      http://localhost:${GRAFANA_PORT:-3000}"
    echo -e "   ${BLUE}URL (LAN):${NC} http://192.168.8.129:${GRAFANA_PORT:-3000}"
    echo -e "   ${GREEN}Username:${NC} ${WHITE}admin${NC}"
    echo -e "   ${GREEN}Password:${NC} ${WHITE}${GRAFANA_PASSWORD}${NC}"
    echo ""

    echo -e "${WHITE}📈 PROMETHEUS MONITORING${NC}"
    echo -e "   ${BLUE}URL:${NC}      http://localhost:${PROMETHEUS_PORT:-9090}"
    echo -e "   ${BLUE}URL (LAN):${NC} http://192.168.8.129:${PROMETHEUS_PORT:-9090}"
    echo -e "   ${YELLOW}Note:${NC}     No authentication required"
    echo ""

    echo -e "${WHITE}🤖 FREQTRADE WEB UI${NC}"
    echo -e "   ${BLUE}URL:${NC}      http://localhost:8080 (via host networking)"
    echo -e "   ${GREEN}Username:${NC} ${WHITE}${FREQTRADE_API_USERNAME:-freqtrader}${NC}"
    echo -e "   ${GREEN}Password:${NC} ${WHITE}${FREQTRADE_API_PASSWORD:-FreqTrader2024!Secure}${NC}"
    echo ""

    echo -e "${WHITE}🔌 SIGNAL AGGREGATOR API${NC}"
    echo -e "   ${BLUE}API URL:${NC}  http://localhost:${AGGREGATOR_PORT:-8000}"
    echo -e "   ${BLUE}Docs:${NC}     http://localhost:${AGGREGATOR_PORT:-8000}/docs"
    echo -e "   ${BLUE}Health:${NC}   http://localhost:${AGGREGATOR_PORT:-8000}/health"
    echo ""

    echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║                         IMPORTANT NOTES                           ║${NC}"
    echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
    echo ""

    echo -e "${YELLOW}⚠️  DNS FIX APPLIED:${NC} Freqtrade is using host networking to resolve"
    echo "   Binance API connection issues. This is a workaround for Docker DNS"
    echo "   problems. See DNS_FIX_SOLUTION.md for details."
    echo ""

    if [ "$FREQTRADE_DRY_RUN" == "true" ]; then
        echo -e "${GREEN}✓ DRY-RUN MODE ACTIVE${NC}"
        echo "  • All trades are simulated"
        echo "  • No real money at risk"
        echo "  • Perfect for testing and learning"
        echo "  • Starting balance: \$${FREQTRADE_DRY_RUN_WALLET:-10000} (simulated)"
    else
        echo -e "${RED}⚠️  LIVE TRADING ACTIVE${NC}"
        echo "  • Real money at risk!"
        echo "  • Monitor trades closely"
        echo "  • Set up alerts"
        echo "  • Check positions regularly"
    fi

    echo ""
    echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║                         USEFUL COMMANDS                           ║${NC}"
    echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
    echo ""

    echo -e "  ${WHITE}./check_system.sh${NC}"
    echo "     Check system status and health"
    echo ""

    echo -e "  ${WHITE}./stop_bot.sh${NC}"
    echo "     Stop all services gracefully"
    echo ""

    echo -e "  ${WHITE}docker logs -f swarm_freqtrade_hostnet${NC}"
    echo "     Follow Freqtrade logs in real-time"
    echo ""

    echo -e "  ${WHITE}curl http://localhost:8000/stats | python3 -m json.tool${NC}"
    echo "     View signal aggregator statistics"
    echo ""

    echo -e "  ${WHITE}cd agents && python3 mock_testing_agent.py multi${NC}"
    echo "     Test signal generation with mock agents"
    echo ""

    echo -e "${CYAN}╔═══════════════════════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║                         NEXT STEPS                                ║${NC}"
    echo -e "${CYAN}╚═══════════════════════════════════════════════════════════════════╝${NC}"
    echo ""

    echo "  1. Open Grafana at http://localhost:${GRAFANA_PORT:-3000}"
    echo "  2. Login with credentials shown above"
    echo "  3. Explore the pre-configured dashboards"
    echo "  4. Test signal generation: cd agents && python3 mock_testing_agent.py"
    echo "  5. Monitor in real-time via Grafana and logs"
    echo ""

    echo "════════════════════════════════════════════════════════════════════════"
    echo ""
}

check_firewall_configuration() {
    print_section "Checking Firewall Configuration"

    print_info "Checking UFW status for LAN access..."
    echo ""

    # Check if UFW is active and has our rules
    if command -v ufw &> /dev/null; then
        if sudo -n ufw status numbered 2>/dev/null | grep -q "3000\|8000\|8080"; then
            print_success "Firewall rules already configured for LAN access"
            echo ""
            return 0
        else
            print_warning "Firewall is active but LAN access rules are not configured"
            echo ""
            echo -e "${YELLOW}To enable LAN access to all services:${NC}"
            echo -e "  ${WHITE}sudo ./configure_firewall.sh${NC}"
            echo ""
            echo "This will allow devices on your local network to access:"
            echo "  • Grafana Dashboard (port 3000)"
            echo "  • Freqtrade Web UI (port 8080)"
            echo "  • Prometheus (port 9090)"
            echo "  • Signal Aggregator API (port 8000)"
            echo "  • And other services"
            echo ""

            read -p "Would you like to configure firewall now? (y/n): " -n 1 -r
            echo ""
            if [[ $REPLY =~ ^[Yy]$ ]]; then
                print_info "Running firewall configuration..."
                if sudo ./configure_firewall.sh; then
                    print_success "Firewall configured successfully"
                else
                    print_error "Firewall configuration failed"
                fi
            else
                print_info "Skipping firewall configuration"
                print_info "You can configure it later by running: sudo ./configure_firewall.sh"
            fi
            echo ""
        fi
    else
        print_info "UFW firewall not found - LAN access should work by default"
        echo ""
    fi

    sleep 1
}

save_startup_info() {
    local info_file="STARTUP_INFO.txt"

    source .env 2>/dev/null || true

    cat > "$info_file" <<EOF
╔════════════════════════════════════════════════════════════════════╗
║          AI SWARM TRADING BOT - ACCESS INFORMATION                 ║
╚════════════════════════════════════════════════════════════════════╝

Generated: $(date)
Mode: $([ "$FREQTRADE_DRY_RUN" == "true" ] && echo "DRY-RUN (Safe)" || echo "LIVE TRADING")

════════════════════════════════════════════════════════════════════
📊 GRAFANA DASHBOARD
════════════════════════════════════════════════════════════════════
URL (Local):  http://localhost:${GRAFANA_PORT:-3000}
URL (LAN):    http://192.168.8.129:${GRAFANA_PORT:-3000}
Username:     admin
Password:     ${GRAFANA_PASSWORD}

════════════════════════════════════════════════════════════════════
📈 PROMETHEUS MONITORING
════════════════════════════════════════════════════════════════════
URL (Local):  http://localhost:${PROMETHEUS_PORT:-9090}
URL (LAN):    http://192.168.8.129:${PROMETHEUS_PORT:-9090}
Auth:         None required

════════════════════════════════════════════════════════════════════
🤖 FREQTRADE WEB UI
════════════════════════════════════════════════════════════════════
URL (Local):  http://localhost:8080
Username:     ${FREQTRADE_API_USERNAME:-freqtrader}
Password:     ${FREQTRADE_API_PASSWORD:-FreqTrader2024!Secure}

════════════════════════════════════════════════════════════════════
🔌 SIGNAL AGGREGATOR API
════════════════════════════════════════════════════════════════════
API URL:      http://localhost:${AGGREGATOR_PORT:-8000}
Docs (Swagger): http://localhost:${AGGREGATOR_PORT:-8000}/docs
Health Check: http://localhost:${AGGREGATOR_PORT:-8000}/health

════════════════════════════════════════════════════════════════════
📝 DATABASE CREDENTIALS
════════════════════════════════════════════════════════════════════
PostgreSQL:
  Host:       localhost:5434
  Database:   ${POSTGRES_DB:-swarm_db}
  Username:   ${POSTGRES_USER:-swarm_user}
  Password:   ${POSTGRES_PASSWORD}

Redis:
  Host:       localhost:6379
  Password:   None

════════════════════════════════════════════════════════════════════
⚙️  CONFIGURATION
════════════════════════════════════════════════════════════════════
Risk Profile:       ${RISK_APPETITE:-moderate}
Min Confidence:     ${MIN_CONFIDENCE:-0.70}
Max Leverage:       ${MAX_LEVERAGE:-3.0}x
Stop Loss:          ${STOPLOSS:--0.03}
Max Trade Duration: ${MAX_TRADE_DURATION:-240} minutes

════════════════════════════════════════════════════════════════════
⚠️  IMPORTANT NOTES
════════════════════════════════════════════════════════════════════
• DNS Fix Applied: Freqtrade uses host networking
• This resolves Binance API connection issues
• All credentials stored in .env file
• Never share these credentials publicly
• Change default passwords in production

════════════════════════════════════════════════════════════════════
📚 USEFUL COMMANDS
════════════════════════════════════════════════════════════════════
Check Status:       ./check_system.sh
Stop Bot:           ./stop_bot.sh
View Logs:          docker logs -f swarm_freqtrade_hostnet
Aggregator Stats:   curl http://localhost:8000/stats
Test Signals:       cd agents && python3 mock_testing_agent.py

════════════════════════════════════════════════════════════════════
EOF

    print_info "Access information saved to: ${WHITE}$info_file${NC}"
    echo ""
}

################################################################################
# MAIN EXECUTION
################################################################################

main() {
    print_header

    echo -e "${CYAN}Starting AI Swarm Trading Bot...${NC}"
    echo ""

    check_prerequisites
    check_firewall_configuration
    stop_old_containers
    start_core_services
    start_freqtrade_hostnet
    install_redis_module
    verify_services
    save_startup_info
    show_access_info
}

# Run main function
main
