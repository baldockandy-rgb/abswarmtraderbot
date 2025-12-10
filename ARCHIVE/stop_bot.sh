#!/bin/bash

################################################################################
# AI SWARM TRADING BOT - SHUTDOWN SCRIPT
################################################################################
# This script gracefully stops all services of the AI Swarm Trading Bot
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
    echo "            🛑 AI SWARM TRADING BOT - SHUTDOWN 🛑"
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

ask_yes_no() {
    local question=$1
    local default=$2
    local response

    while true; do
        if [ "$default" == "y" ]; then
            echo -e "${CYAN}❓ $question ${WHITE}[Y/n]${NC}" >&2
        else
            echo -e "${CYAN}❓ $question ${WHITE}[y/N]${NC}" >&2
        fi

        read -p "   → " response </dev/tty
        response=${response:-$default}

        case ${response,,} in
            y|yes) return 0 ;;
            n|no) return 1 ;;
            *) echo -e "${RED}Please answer yes or no${NC}" >&2 ;;
        esac
    done
}

check_running_containers() {
    print_section "Checking Running Containers"

    print_info "Detecting active containers..."
    echo ""

    # List all swarm containers
    if docker ps --format "table {{.Names}}\t{{.Status}}" | grep "swarm_" > /dev/null 2>&1; then
        echo -e "${WHITE}Active Swarm Trading Bot containers:${NC}"
        docker ps --format "table {{.Names}}\t{{.Status}}" | grep "swarm_" || echo "None"
        echo ""
        return 0
    else
        print_warning "No running Swarm Trading Bot containers found"
        return 1
    fi
}

check_trading_mode() {
    print_section "Safety Check"

    # Load .env to check trading mode
    if [ -f ".env" ]; then
        source .env 2>/dev/null || true

        if [ "$FREQTRADE_DRY_RUN" == "false" ]; then
            echo -e "${RED}╔═══════════════════════════════════════════════════════════╗${NC}"
            echo -e "${RED}║                    ⚠️  WARNING ⚠️                         ║${NC}"
            echo -e "${RED}║                                                           ║${NC}"
            echo -e "${RED}║  The bot is currently in LIVE TRADING MODE                ║${NC}"
            echo -e "${RED}║                                                           ║${NC}"
            echo -e "${RED}║  Stopping the bot will:                                  ║${NC}"
            echo -e "${RED}║  • Close all active trading connections                   ║${NC}"
            echo -e "${RED}║  • Stop signal processing                                 ║${NC}"
            echo -e "${RED}║  • Keep existing positions OPEN on the exchange          ║${NC}"
            echo -e "${RED}║                                                           ║${NC}"
            echo -e "${RED}╚═══════════════════════════════════════════════════════════╝${NC}"
            echo ""

            if ! ask_yes_no "Are you sure you want to stop the bot?" "n"; then
                print_info "Shutdown cancelled"
                exit 0
            fi
        else
            print_info "Bot is in DRY-RUN mode (safe to stop)"
        fi
    fi

    sleep 1
}

stop_freqtrade() {
    print_section "Stopping Freqtrade"

    print_info "Stopping Freqtrade (host networking)..."

    # Stop Freqtrade host networking instance
    if docker-compose -f docker-compose.freqtrade-hostnet.yml stop 2>&1 | grep -q "Stopping"; then
        print_success "Freqtrade stopped"
    else
        print_info "Freqtrade was not running"
    fi

    # Also try to stop standard Freqtrade containers
    docker stop swarm_freqtrade swarm_freqtrade_webserver 2>/dev/null && print_success "Standard Freqtrade containers stopped" || true

    sleep 1
}

stop_core_services() {
    print_section "Stopping Core Services"

    print_info "Stopping Signal Aggregator, Prometheus, Grafana, Metrics Exporter..."

    if docker-compose stop signal_aggregator prometheus grafana metrics_exporter 2>&1 | grep -q "Stopping"; then
        print_success "Monitoring services stopped"
    else
        print_info "Monitoring services were not running"
    fi

    sleep 1
}

stop_data_services() {
    print_section "Stopping Data Services"

    print_info "Stopping PostgreSQL and Redis..."

    if docker-compose stop postgres redis 2>&1 | grep -q "Stopping"; then
        print_success "Data services stopped"
    else
        print_info "Data services were not running"
    fi

    sleep 1
}

stop_other_services() {
    print_section "Stopping Other Services"

    print_info "Stopping n8n and any other services..."

    if docker-compose stop n8n 2>&1 | grep -q "Stopping"; then
        print_success "Other services stopped"
    else
        print_info "No other services were running"
    fi

    sleep 1
}

verify_shutdown() {
    print_section "Verifying Shutdown"

    print_info "Checking for remaining containers..."
    sleep 2

    if docker ps --format "table {{.Names}}\t{{.Status}}" | grep "swarm_" > /dev/null 2>&1; then
        print_warning "Some containers are still running:"
        docker ps --format "table {{.Names}}\t{{.Status}}" | grep "swarm_"
        echo ""
        print_info "These may need manual stopping: docker stop <container_name>"
    else
        print_success "All Swarm Trading Bot containers stopped"
    fi

    sleep 1
}

remove_firewall_rules() {
    print_section "Removing Firewall Rules"

    # Check if UFW is available
    if ! command -v ufw &> /dev/null; then
        print_info "UFW firewall not installed - skipping firewall rule removal"
        return 0
    fi

    print_info "Checking for firewall rules..."

    # Check if firewall rules exist (try with and without sudo)
    local has_rules=0
    if sudo -n ufw status numbered 2>/dev/null | grep -qE "3000|8000|8080|9090|9091|5434|6379|5679"; then
        has_rules=1
    fi

    if [ $has_rules -eq 0 ]; then
        print_info "No firewall rules found for AI Swarm Trading Bot"
        return 0
    fi

    print_info "Firewall rules for LAN access are currently configured"
    echo ""

    # Try to run the removal script
    if [ -f "./remove_firewall_rules.sh" ]; then
        if sudo -n true 2>/dev/null; then
            # We have sudo without password
            print_info "Removing firewall rules automatically..."
            if sudo ./remove_firewall_rules.sh <<< "yes" 2>&1 | tail -3; then
                print_success "Firewall rules removed"
            else
                print_warning "Firewall rule removal failed"
                print_info "Run manually: sudo ./remove_firewall_rules.sh"
            fi
        else
            # Need sudo password
            if ask_yes_no "Remove firewall rules?" "y"; then
                if sudo ./remove_firewall_rules.sh; then
                    print_success "Firewall rules removed"
                else
                    print_warning "Firewall rule removal failed"
                fi
            else
                print_info "Firewall rules will remain active"
                print_info "Services will still be accessible from LAN when restarted"
            fi
        fi
    else
        print_warning "remove_firewall_rules.sh not found"
        print_info "You may have active firewall rules that need manual removal"
    fi

    echo ""
    sleep 1
}

offer_cleanup() {
    print_section "Cleanup Options"

    echo "You can optionally remove containers and/or volumes:"
    echo ""
    echo -e "  ${YELLOW}WARNING:${NC} Removing volumes will delete all data:"
    echo "  • Trading history"
    echo "  • Signal records"
    echo "  • Database contents"
    echo "  • Grafana dashboards customizations"
    echo ""

    if ask_yes_no "Do you want to remove stopped containers?" "n"; then
        print_info "Removing containers..."

        docker-compose down 2>&1 | grep -v "Network" || true
        docker-compose -f docker-compose.freqtrade-hostnet.yml down 2>&1 | grep -v "Network" || true

        print_success "Containers removed"
        echo ""

        if ask_yes_no "Do you want to ALSO remove volumes (deletes ALL data)?" "n"; then
            echo ""
            echo -e "${RED}⚠️  FINAL WARNING: This will permanently delete all data!${NC}"

            if ask_yes_no "Type YES to confirm volume deletion" "n"; then
                print_info "Removing volumes..."

                docker-compose down -v 2>&1 || true
                docker-compose -f docker-compose.freqtrade-hostnet.yml down -v 2>&1 || true

                print_success "Volumes removed - all data deleted"
            else
                print_info "Volume deletion cancelled"
            fi
        fi
    else
        print_info "Containers will remain (stopped)"
        print_info "Run 'docker-compose down' to remove them later"
    fi

    sleep 1
}

show_shutdown_summary() {
    clear
    echo -e "${GREEN}"
    echo "════════════════════════════════════════════════════════════════════════"
    echo "               ✅ AI SWARM TRADING BOT STOPPED ✅"
    echo "════════════════════════════════════════════════════════════════════════"
    echo -e "${NC}"
    echo ""
    echo -e "${WHITE}All services have been stopped gracefully.${NC}"
    echo ""

    # Check if containers still exist
    if docker ps -a --format "table {{.Names}}\t{{.Status}}" | grep "swarm_" > /dev/null 2>&1; then
        echo -e "${CYAN}Container Status:${NC}"
        docker ps -a --format "table {{.Names}}\t{{.Status}}" | grep "swarm_" | head -10
        echo ""
    fi

    echo -e "${CYAN}To Restart the Bot:${NC}"
    echo -e "  ${WHITE}./start_bot_updated.sh${NC}"
    echo "     or"
    echo -e "  ${WHITE}./start_bot.sh${NC} (interactive wizard)"
    echo ""

    echo -e "${CYAN}To Check Status:${NC}"
    echo -e "  ${WHITE}docker ps -a${NC}                     View all containers"
    echo -e "  ${WHITE}docker-compose ps${NC}                View compose services"
    echo -e "  ${WHITE}docker volume ls${NC}                 View volumes"
    echo ""

    echo -e "${CYAN}To Completely Remove Everything:${NC}"
    echo -e "  ${WHITE}docker-compose down -v${NC}           Remove containers and volumes"
    echo -e "  ${WHITE}docker system prune${NC}              Clean up Docker system"
    echo ""

    if [ -f ".env" ]; then
        source .env 2>/dev/null || true
        if [ "$FREQTRADE_DRY_RUN" == "false" ]; then
            echo -e "${YELLOW}⚠️  IMPORTANT: Live trading positions may still be open on the exchange${NC}"
            echo "   Check your exchange account to manage any active positions"
            echo ""
        fi
    fi

    echo "════════════════════════════════════════════════════════════════════════"
    echo ""
}

save_shutdown_log() {
    local log_file="shutdown_log_$(date +%Y%m%d_%H%M%S).txt"

    cat > "$log_file" <<EOF
AI Swarm Trading Bot - Shutdown Log
Generated: $(date)

Stopped Services:
- Freqtrade (host networking)
- Signal Aggregator
- PostgreSQL
- Redis
- Prometheus
- Grafana
- Metrics Exporter
- n8n (if running)

Status: All services gracefully stopped

To restart: ./start_bot_updated.sh
EOF

    print_info "Shutdown log saved: $log_file"
}

################################################################################
# MAIN EXECUTION
################################################################################

main() {
    print_header

    echo -e "${CYAN}Stopping AI Swarm Trading Bot...${NC}"
    echo ""

    # Check if anything is running
    if ! check_running_containers; then
        echo ""
        print_info "No active containers found. Nothing to stop."
        echo ""
        echo "If you expected services to be running, check:"
        echo "  • docker ps -a (view all containers)"
        echo "  • docker-compose ps (view compose services)"
        exit 0
    fi

    check_trading_mode
    stop_freqtrade
    stop_core_services
    stop_data_services
    stop_other_services
    verify_shutdown
    remove_firewall_rules
    offer_cleanup
    save_shutdown_log
    show_shutdown_summary
}

# Run main function
main
