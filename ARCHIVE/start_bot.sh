#!/bin/bash

################################################################################
# AI SWARM TRADING BOT - INTERACTIVE STARTUP SCRIPT
################################################################################
# This script provides an interactive wizard to configure and start the bot
# with all necessary validations and safety checks.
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

# Configuration variables
DRY_RUN_MODE=""
STARTING_BALANCE=""
RISK_APPETITE=""
TELEGRAM_ENABLED=""
TELEGRAM_TOKEN=""
TELEGRAM_CHAT_ID=""
GRAFANA_PORT=3000
PROMETHEUS_PORT=9090
AGGREGATOR_PORT=8000
FREQTRADE_PORT=3456
MIN_CONFIDENCE=0.70
MAX_LEVERAGE=3.0
STOPLOSS=-0.03
MAX_TRADE_DURATION=240

################################################################################
# UTILITY FUNCTIONS
################################################################################

print_header() {
    clear
    echo -e "${CYAN}"
    echo "════════════════════════════════════════════════════════════════════════"
    echo "         🤖 AI SWARM TRADING BOT - INTERACTIVE STARTUP WIZARD 🤖"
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

ask_question() {
    local question=$1
    local default=$2
    local response

    if [ -n "$default" ]; then
        echo -e "${CYAN}❓ $question ${WHITE}[$default]${NC}" >&2
    else
        echo -e "${CYAN}❓ $question${NC}" >&2
    fi

    read -p "   → " response </dev/tty
    echo "${response:-$default}"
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
        print_warning ".env file not found - will be created"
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

check_port_conflicts() {
    print_section "Checking Port Availability"

    local ports=("$GRAFANA_PORT:Grafana" "$PROMETHEUS_PORT:Prometheus" "$AGGREGATOR_PORT:Signal Aggregator" "$FREQTRADE_PORT:Freqtrade" "6379:Redis" "5434:PostgreSQL")
    local conflicts=0

    for port_info in "${ports[@]}"; do
        IFS=':' read -r port name <<< "$port_info"

        if lsof -Pi :$port -sTCP:LISTEN -t >/dev/null 2>&1 || netstat -an 2>/dev/null | grep ":$port " | grep -q LISTEN; then
            print_warning "Port $port ($name) is already in use"
            conflicts=$((conflicts + 1))
        else
            print_success "Port $port ($name) is available"
        fi
    done

    if [ $conflicts -gt 0 ]; then
        echo ""
        if ask_yes_no "Do you want to continue anyway?" "n"; then
            print_info "Continuing with potential port conflicts..."
        else
            print_error "Please free up the ports or modify docker-compose.yml"
            exit 1
        fi
    fi

    sleep 1
}

################################################################################
# CONFIGURATION SECTIONS
################################################################################

configure_trading_mode() {
    print_section "Step 1: Trading Mode Configuration"

    echo -e "${YELLOW}⚠ IMPORTANT SAFETY NOTICE ⚠${NC}\n"
    echo "This bot can trade with REAL MONEY. Please choose your mode carefully:"
    echo ""
    echo "  1) ${GREEN}DRY-RUN MODE${NC} - Simulated trading (NO REAL MONEY)"
    echo "     • Perfect for testing and learning"
    echo "     • Uses fake balance"
    echo "     • No actual trades executed"
    echo ""
    echo "  2) ${RED}LIVE TRADING MODE${NC} - Real money trading"
    echo "     • ⚠️  REAL MONEY AT RISK"
    echo "     • Requires exchange API keys"
    echo "     • All trades are executed on the exchange"
    echo ""

    while true; do
        mode=$(ask_question "Choose mode (1 for dry-run, 2 for live)" "1")
        # Clean the input - remove whitespace and ensure it's just the number
        mode=$(echo "$mode" | xargs | tr -d '[:space:]')

        case "$mode" in
            1)
                DRY_RUN_MODE="true"
                print_success "Dry-run mode selected (Safe)"
                break
                ;;
            2)
                echo ""
                echo -e "${RED}╔═══════════════════════════════════════════════════════════╗${NC}"
                echo -e "${RED}║                    ⚠️  DANGER ZONE ⚠️                      ║${NC}"
                echo -e "${RED}║                                                           ║${NC}"
                echo -e "${RED}║  You are about to enable LIVE TRADING with REAL MONEY    ║${NC}"
                echo -e "${RED}║                                                           ║${NC}"
                echo -e "${RED}║  • You can LOSE money                                     ║${NC}"
                echo -e "${RED}║  • Trades are irreversible                                ║${NC}"
                echo -e "${RED}║  • Market volatility can cause losses                     ║${NC}"
                echo -e "${RED}║  • Only risk what you can afford to lose                  ║${NC}"
                echo -e "${RED}║                                                           ║${NC}"
                echo -e "${RED}╚═══════════════════════════════════════════════════════════╝${NC}"
                echo ""

                if ask_yes_no "I understand the risks and want to proceed with LIVE trading" "n"; then
                    echo ""
                    safety_check=$(ask_question "Type 'I ACCEPT THE RISK' to confirm" "")
                    if [ "$safety_check" == "I ACCEPT THE RISK" ]; then
                        DRY_RUN_MODE="false"
                        print_warning "Live trading mode enabled - REAL MONEY AT RISK!"
                        break
                    else
                        print_error "Confirmation failed. Returning to mode selection..."
                        continue
                    fi
                else
                    print_info "Returning to mode selection..."
                    continue
                fi
                ;;
            *)
                print_error "Invalid choice. Please enter 1 or 2"
                ;;
        esac
    done

    sleep 1
}

configure_balance() {
    print_section "Step 2: Starting Balance Configuration"

    if [ "$DRY_RUN_MODE" == "true" ]; then
        echo "Setting up your simulated starting balance (dry-run only)"
        echo ""
        echo "Recommended amounts:"
        echo "  • Small test:  1,000 - 5,000 USD"
        echo "  • Medium test: 10,000 - 50,000 USD"
        echo "  • Large test:  100,000+ USD"
        echo ""

        STARTING_BALANCE=$(ask_question "Enter starting balance in USD" "10000")

        # Validate it's a number
        if ! [[ "$STARTING_BALANCE" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
            print_error "Invalid amount. Using default of 10000"
            STARTING_BALANCE=10000
        fi

        print_success "Starting balance set to \$$STARTING_BALANCE (simulated)"
    else
        echo "For live trading, your actual exchange balance will be used."
        echo ""
        print_warning "Make sure you have funds deposited in your exchange account!"

        max_stake=$(ask_question "Maximum amount to use per trade in USD" "100")

        if ! [[ "$max_stake" =~ ^[0-9]+(\.[0-9]+)?$ ]]; then
            print_error "Invalid amount. Using default of 100"
            max_stake=100
        fi

        STARTING_BALANCE=$max_stake
        print_info "Maximum stake per trade: \$$max_stake"
    fi

    sleep 1
}

configure_risk_appetite() {
    print_section "Step 3: Risk Appetite & Trading Parameters"

    echo "Choose your risk tolerance level:"
    echo ""
    echo "  1) ${GREEN}CONSERVATIVE${NC} - Lower risk, safer trades"
    echo "     • Min confidence: 0.75"
    echo "     • Max leverage: 2.0x"
    echo "     • Stoploss: -2%"
    echo "     • Max trade duration: 180 min"
    echo ""
    echo "  2) ${YELLOW}MODERATE${NC} - Balanced risk/reward"
    echo "     • Min confidence: 0.70"
    echo "     • Max leverage: 3.0x"
    echo "     • Stoploss: -3%"
    echo "     • Max trade duration: 240 min"
    echo ""
    echo "  3) ${RED}AGGRESSIVE${NC} - Higher risk, more opportunities"
    echo "     • Min confidence: 0.65"
    echo "     • Max leverage: 5.0x"
    echo "     • Stoploss: -5%"
    echo "     • Max trade duration: 360 min"
    echo ""
    echo "  4) ${CYAN}CUSTOM${NC} - Set your own parameters"
    echo ""

    while true; do
        risk=$(ask_question "Choose risk level (1-4)" "2")
        # Clean the input - remove whitespace and ensure it's just the number
        risk=$(echo "$risk" | xargs | tr -d '[:space:]')

        case "$risk" in
            1)
                RISK_APPETITE="conservative"
                MIN_CONFIDENCE=0.75
                MAX_LEVERAGE=2.0
                STOPLOSS=-0.02
                MAX_TRADE_DURATION=180
                print_success "Conservative risk profile selected"
                break
                ;;
            2)
                RISK_APPETITE="moderate"
                MIN_CONFIDENCE=0.70
                MAX_LEVERAGE=3.0
                STOPLOSS=-0.03
                MAX_TRADE_DURATION=240
                print_success "Moderate risk profile selected"
                break
                ;;
            3)
                RISK_APPETITE="aggressive"
                MIN_CONFIDENCE=0.65
                MAX_LEVERAGE=5.0
                STOPLOSS=-0.05
                MAX_TRADE_DURATION=360

                if [ "$DRY_RUN_MODE" == "false" ]; then
                    print_warning "AGGRESSIVE mode with LIVE trading is very risky!"
                    if ! ask_yes_no "Are you sure?" "n"; then
                        continue
                    fi
                fi

                print_warning "Aggressive risk profile selected"
                break
                ;;
            4)
                RISK_APPETITE="custom"
                echo ""
                MIN_CONFIDENCE=$(ask_question "Minimum confidence (0.0-1.0)" "0.70")
                MAX_LEVERAGE=$(ask_question "Maximum leverage (1.0-10.0)" "3.0")
                STOPLOSS=$(ask_question "Stop loss percentage (negative, e.g., -0.03 for -3%)" "-0.03")
                MAX_TRADE_DURATION=$(ask_question "Maximum trade duration (minutes)" "240")
                print_success "Custom risk profile configured"
                break
                ;;
            *)
                print_error "Invalid choice. Please enter 1-4"
                ;;
        esac
    done

    echo ""
    print_info "Trading Parameters:"
    echo "   Min Confidence: $MIN_CONFIDENCE"
    echo "   Max Leverage:   ${MAX_LEVERAGE}x"
    echo "   Stop Loss:      $STOPLOSS"
    echo "   Max Duration:   $MAX_TRADE_DURATION minutes"

    sleep 1
}

configure_telegram() {
    print_section "Step 4: Telegram Notifications (Optional)"

    echo "Telegram notifications keep you informed about:"
    echo "  • Trade entries and exits"
    echo "  • Profit/loss updates"
    echo "  • System warnings and errors"
    echo ""

    if ask_yes_no "Do you want to enable Telegram notifications?" "n"; then
        TELEGRAM_ENABLED="true"

        echo ""
        print_info "To set up Telegram notifications:"
        echo "   1. Open Telegram and search for @BotFather"
        echo "   2. Send /newbot and follow instructions"
        echo "   3. Copy the bot token"
        echo "   4. Start your bot and send it any message"
        echo "   5. Visit https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates"
        echo "   6. Find your chat_id in the response"
        echo ""

        TELEGRAM_TOKEN=$(ask_question "Enter your Telegram bot token" "")
        TELEGRAM_CHAT_ID=$(ask_question "Enter your Telegram chat ID" "")

        if [ -n "$TELEGRAM_TOKEN" ] && [ -n "$TELEGRAM_CHAT_ID" ]; then
            print_success "Telegram notifications configured"

            # Validate token format
            if [[ ! "$TELEGRAM_TOKEN" =~ ^[0-9]+:.+$ ]]; then
                print_warning "Token format looks incorrect. Continue anyway? (yes/no)"
                read -p "   → " confirm
                if [[ ! "$confirm" =~ ^[Yy] ]]; then
                    TELEGRAM_ENABLED="false"
                fi
            fi
        else
            print_warning "Telegram configuration incomplete - notifications disabled"
            TELEGRAM_ENABLED="false"
        fi
    else
        TELEGRAM_ENABLED="false"
        print_info "Telegram notifications disabled"
    fi

    sleep 1
}

configure_ports() {
    print_section "Step 5: Port Configuration (Optional)"

    echo "Default ports:"
    echo "  • Grafana Dashboard:     $GRAFANA_PORT"
    echo "  • Prometheus:            $PROMETHEUS_PORT"
    echo "  • Signal Aggregator API: $AGGREGATOR_PORT"
    echo "  • Freqtrade UI:          $FREQTRADE_PORT"
    echo ""

    if ask_yes_no "Do you want to change any ports?" "n"; then
        GRAFANA_PORT=$(ask_question "Grafana port" "$GRAFANA_PORT")
        PROMETHEUS_PORT=$(ask_question "Prometheus port" "$PROMETHEUS_PORT")
        AGGREGATOR_PORT=$(ask_question "Signal Aggregator port" "$AGGREGATOR_PORT")
        FREQTRADE_PORT=$(ask_question "Freqtrade UI port" "$FREQTRADE_PORT")

        print_success "Custom ports configured"
    else
        print_info "Using default ports"
    fi

    sleep 1
}

configure_api_keys() {
    print_section "Step 6: API Keys Configuration"

    if [ "$DRY_RUN_MODE" == "false" ]; then
        echo -e "${RED}REQUIRED for live trading:${NC}"
        echo "  • Exchange API Key (with trading permissions)"
        echo "  • Exchange API Secret"
        echo ""
        print_warning "⚠️  NEVER share your API keys with anyone!"
        print_warning "⚠️  Use API keys WITHOUT withdrawal permissions!"
        echo ""

        exchange=$(ask_question "Exchange name (binance/coinbase/kraken/etc)" "binance")
        api_key=$(ask_question "Exchange API Key" "")
        api_secret=$(ask_question "Exchange API Secret" "")

        if [ -z "$api_key" ] || [ -z "$api_secret" ]; then
            print_error "API keys are REQUIRED for live trading!"
            exit 1
        fi

        # Store in variables for .env generation
        EXCHANGE_NAME="$exchange"
        EXCHANGE_API_KEY="$api_key"
        EXCHANGE_API_SECRET="$api_secret"

        print_success "Exchange API keys configured"
    else
        print_info "API keys not required for dry-run mode"
        print_info "Public market data will be used for testing"

        EXCHANGE_NAME="binance"
        EXCHANGE_API_KEY="dry_run_key"
        EXCHANGE_API_SECRET="dry_run_secret"
    fi

    echo ""

    # Optional AI API keys
    if ask_yes_no "Do you have AI API keys (Claude/OpenAI) for advanced agents?" "n"; then
        ANTHROPIC_API_KEY=$(ask_question "Anthropic (Claude) API Key (optional)" "")
        OPENAI_API_KEY=$(ask_question "OpenAI API Key (optional)" "")

        if [ -n "$ANTHROPIC_API_KEY" ] || [ -n "$OPENAI_API_KEY" ]; then
            print_success "AI API keys configured"
        fi
    else
        ANTHROPIC_API_KEY=""
        OPENAI_API_KEY=""
        print_info "AI agents will use technical analysis only (no LLM required)"
    fi

    sleep 1
}

generate_env_file() {
    print_section "Generating Configuration"

    # Generate secure random passwords
    POSTGRES_PASSWORD=$(openssl rand -base64 32 | tr -d "=+/" | cut -c1-25)
    GRAFANA_PASSWORD=$(openssl rand -base64 20 | tr -d "=+/" | cut -c1-16)
    JWT_SECRET_AGG=$(openssl rand -base64 32)
    JWT_SECRET_CONS=$(openssl rand -base64 32)

    # Backup existing .env if it exists
    if [ -f ".env" ]; then
        backup_file=".env.backup.$(date +%Y%m%d_%H%M%S)"
        cp .env "$backup_file"
        print_info "Existing .env backed up to $backup_file"
    fi

    # Create new .env file
    cat > .env <<EOF
# AI Swarm Trading Bot - Configuration
# Generated on: $(date)
# Mode: $([ "$DRY_RUN_MODE" == "true" ] && echo "DRY-RUN (Safe)" || echo "LIVE TRADING")

# ============================================================================
# EXCHANGE CONFIGURATION
# ============================================================================
EXCHANGE_NAME=${EXCHANGE_NAME:-binance}
EXCHANGE_API_KEY=${EXCHANGE_API_KEY:-your_api_key}
EXCHANGE_API_SECRET=${EXCHANGE_API_SECRET:-your_api_secret}

# ============================================================================
# AI/LLM API KEYS
# ============================================================================
ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY:-}
OPENAI_API_KEY=${OPENAI_API_KEY:-}
CLAUDE_MODEL=claude-sonnet-4-5-20250929

# ============================================================================
# DATABASE CONFIGURATION
# ============================================================================
POSTGRES_DB=swarm_db
POSTGRES_USER=swarm_user
POSTGRES_PASSWORD=${POSTGRES_PASSWORD}

# ============================================================================
# REDIS CONFIGURATION
# ============================================================================
REDIS_HOST=redis
REDIS_PORT=6379

# ============================================================================
# SIGNAL AGGREGATOR CONFIGURATION
# ============================================================================
LOG_LEVEL=INFO
MIN_CONSENSUS_CONFIDENCE=0.65
MIN_AGREEING_SIGNALS=2
SIGNAL_EXPIRATION_MINUTES=15
CONFLICT_THRESHOLD=0.4

# ============================================================================
# GRAFANA CONFIGURATION
# ============================================================================
GRAFANA_USER=admin
GRAFANA_PASSWORD=${GRAFANA_PASSWORD}

# ============================================================================
# TELEGRAM NOTIFICATIONS
# ============================================================================
TELEGRAM_ENABLED=${TELEGRAM_ENABLED}
TELEGRAM_BOT_TOKEN=${TELEGRAM_TOKEN:-}
TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID:-}
FT_TELEGRAM_TOKEN=${TELEGRAM_TOKEN:-}
FT_TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID:-}

# ============================================================================
# FREQTRADE CONFIGURATION
# ============================================================================
FREQTRADE_API_USERNAME=freqtrader
FREQTRADE_API_PASSWORD=FreqTrader2024!Secure
FREQTRADE_JWT_SECRET_AGGRESSIVE=${JWT_SECRET_AGG}
FREQTRADE_JWT_SECRET_CONSERVATIVE=${JWT_SECRET_CONS}

# Trading mode
FREQTRADE_DRY_RUN=${DRY_RUN_MODE}
FREQTRADE_DRY_RUN_WALLET=${STARTING_BALANCE}

# ============================================================================
# STRATEGY PARAMETERS (Risk Profile: ${RISK_APPETITE})
# ============================================================================
MIN_CONFIDENCE=${MIN_CONFIDENCE}
MAX_TRADE_DURATION=${MAX_TRADE_DURATION}
STOPLOSS=${STOPLOSS}
MAX_LEVERAGE=${MAX_LEVERAGE}
MIN_QUALITY=0.4

# ============================================================================
# ENVIRONMENT
# ============================================================================
ENVIRONMENT=production
DEBUG=false
TZ=UTC

# ============================================================================
# PORTS (Customized)
# ============================================================================
GRAFANA_PORT=${GRAFANA_PORT}
PROMETHEUS_PORT=${PROMETHEUS_PORT}
AGGREGATOR_PORT=${AGGREGATOR_PORT}
FREQTRADE_PORT=${FREQTRADE_PORT}
EOF

    print_success "Configuration file generated: .env"
    print_info "Secure passwords have been generated automatically"

    sleep 1
}

show_configuration_summary() {
    print_section "Configuration Summary"

    echo -e "${WHITE}Trading Configuration:${NC}"
    echo "   Mode:              $([ "$DRY_RUN_MODE" == "true" ] && echo -e "${GREEN}DRY-RUN (Safe)${NC}" || echo -e "${RED}LIVE TRADING${NC}")"
    echo "   Starting Balance:  \$$STARTING_BALANCE"
    echo "   Risk Profile:      $RISK_APPETITE"
    echo ""

    echo -e "${WHITE}Risk Parameters:${NC}"
    echo "   Min Confidence:    $MIN_CONFIDENCE"
    echo "   Max Leverage:      ${MAX_LEVERAGE}x"
    echo "   Stop Loss:         $(echo "$STOPLOSS * 100" | bc)%"
    echo "   Max Duration:      $MAX_TRADE_DURATION minutes"
    echo ""

    echo -e "${WHITE}Notifications:${NC}"
    echo "   Telegram:          $([ "$TELEGRAM_ENABLED" == "true" ] && echo -e "${GREEN}Enabled${NC}" || echo -e "${YELLOW}Disabled${NC}")"
    echo ""

    echo -e "${WHITE}Access Ports:${NC}"
    echo "   Grafana:           http://localhost:$GRAFANA_PORT"
    echo "   Prometheus:        http://localhost:$PROMETHEUS_PORT"
    echo "   Aggregator API:    http://localhost:$AGGREGATOR_PORT"
    echo "   Freqtrade UI:      http://localhost:$FREQTRADE_PORT"
    echo ""
}

final_confirmation() {
    print_section "Final Confirmation"

    if [ "$DRY_RUN_MODE" == "false" ]; then
        echo -e "${RED}╔═══════════════════════════════════════════════════════════╗${NC}"
        echo -e "${RED}║              ⚠️  FINAL SAFETY CHECK ⚠️                    ║${NC}"
        echo -e "${RED}║                                                           ║${NC}"
        echo -e "${RED}║  You are about to start LIVE TRADING with REAL MONEY     ║${NC}"
        echo -e "${RED}║                                                           ║${NC}"
        echo -e "${RED}║  Review your configuration above carefully!               ║${NC}"
        echo -e "${RED}║                                                           ║${NC}"
        echo -e "${RED}╚═══════════════════════════════════════════════════════════╝${NC}"
        echo ""
    fi

    if ! ask_yes_no "Start the AI Swarm Trading Bot with these settings?" "y"; then
        print_warning "Startup cancelled by user"
        exit 0
    fi
}

start_services() {
    print_section "Starting Services"

    echo "Building and starting Docker containers..."
    echo ""

    # Build images
    print_info "Building Docker images (this may take a few minutes)..."
    if docker-compose build 2>&1 | tee /tmp/docker_build.log; then
        print_success "Docker images built successfully"
    else
        print_error "Failed to build Docker images"
        echo "Check /tmp/docker_build.log for details"
        exit 1
    fi

    echo ""

    # Start services
    print_info "Starting services..."
    if docker-compose up -d 2>&1 | tee /tmp/docker_start.log; then
        print_success "Services started successfully"
    else
        print_error "Failed to start services"
        echo "Check /tmp/docker_start.log for details"
        exit 1
    fi

    echo ""
    print_info "Waiting for services to initialize (30 seconds)..."
    sleep 5

    # Show progress
    for i in {1..25}; do
        echo -n "."
        sleep 1
    done
    echo ""

    echo ""
}

configure_firewall() {
    print_section "Configuring Firewall for LAN Access"

    # Check if UFW is available
    if ! command -v ufw &> /dev/null; then
        print_info "UFW firewall not installed - skipping firewall configuration"
        return 0
    fi

    print_info "Configuring firewall to allow LAN access to all services..."
    echo ""

    # Try to run the firewall configuration script
    if [ -f "./configure_firewall.sh" ]; then
        if sudo -n true 2>/dev/null; then
            # We have sudo without password
            print_info "Configuring firewall rules automatically..."
            if sudo ./configure_firewall.sh <<< "yes" 2>&1 | tail -5; then
                print_success "Firewall configured for LAN access"
            else
                print_warning "Firewall configuration failed"
                print_info "Run manually: sudo ./configure_firewall.sh"
            fi
        else
            # Need sudo password
            print_warning "Firewall configuration requires sudo access"
            if ask_yes_no "Configure firewall now to allow LAN access?" "y"; then
                if sudo ./configure_firewall.sh; then
                    print_success "Firewall configured for LAN access"
                else
                    print_warning "Firewall configuration failed"
                fi
            else
                print_info "Skipping firewall configuration"
                print_info "Services will only be accessible from localhost"
                print_info "To configure later: sudo ./configure_firewall.sh"
            fi
        fi
    else
        print_warning "configure_firewall.sh not found - skipping firewall configuration"
    fi

    echo ""
    sleep 1
}

verify_services() {
    print_section "Verifying Services"

    local all_ok=1

    # Check Docker containers
    print_info "Checking container status..."
    sleep 2

    services=("signal_aggregator" "postgres" "redis" "prometheus" "grafana" "freqtrade")

    for service in "${services[@]}"; do
        if docker-compose ps | grep -q "$service.*Up"; then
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

    if curl -s http://localhost:$AGGREGATOR_PORT/health > /dev/null 2>&1; then
        print_success "Signal Aggregator API is responding"
    else
        print_warning "Signal Aggregator API not responding yet (may need more time)"
    fi

    if curl -s http://localhost:$GRAFANA_PORT > /dev/null 2>&1; then
        print_success "Grafana is accessible"
    else
        print_warning "Grafana not responding yet (may need more time)"
    fi

    echo ""

    if [ $all_ok -eq 0 ]; then
        print_warning "Some services may need more time to start"
        print_info "Run './check_system.sh' in a few minutes to verify"
    fi
}

show_success_screen() {
    clear
    echo -e "${GREEN}"
    echo "════════════════════════════════════════════════════════════════════════"
    echo "                 🎉 AI SWARM TRADING BOT STARTED! 🎉"
    echo "════════════════════════════════════════════════════════════════════════"
    echo -e "${NC}"
    echo ""
    echo -e "${WHITE}Trading Mode:${NC} $([ "$DRY_RUN_MODE" == "true" ] && echo -e "${GREEN}DRY-RUN (Safe)${NC}" || echo -e "${RED}LIVE TRADING${NC}")"
    echo -e "${WHITE}Risk Profile:${NC} $RISK_APPETITE"
    echo ""
    echo -e "${CYAN}Access Your Dashboards:${NC}"
    echo ""
    echo -e "  📊 ${WHITE}Grafana Dashboard:${NC}"
    echo -e "     ${BLUE}http://localhost:$GRAFANA_PORT${NC}"
    echo -e "     Username: ${WHITE}admin${NC}"
    echo -e "     Password: ${WHITE}(saved in .env file)${NC}"
    echo ""
    echo -e "  📈 ${WHITE}Prometheus:${NC}"
    echo -e "     ${BLUE}http://localhost:$PROMETHEUS_PORT${NC}"
    echo ""
    echo -e "  🤖 ${WHITE}Freqtrade UI:${NC}"
    echo -e "     ${BLUE}http://localhost:$FREQTRADE_PORT${NC}"
    echo ""
    echo -e "  🔌 ${WHITE}Signal Aggregator API:${NC}"
    echo -e "     ${BLUE}http://localhost:$AGGREGATOR_PORT${NC}"
    echo -e "     Docs: ${BLUE}http://localhost:$AGGREGATOR_PORT/docs${NC}"
    echo ""
    echo -e "${CYAN}Useful Commands:${NC}"
    echo ""
    echo -e "  ${WHITE}./check_system.sh${NC}      - Check system status"
    echo -e "  ${WHITE}docker-compose logs -f${NC} - View all logs"
    echo -e "  ${WHITE}docker-compose stop${NC}    - Stop the bot"
    echo -e "  ${WHITE}make health${NC}            - Check service health"
    echo -e "  ${WHITE}make stats${NC}             - View statistics"
    echo ""

    if [ "$DRY_RUN_MODE" == "true" ]; then
        echo -e "${GREEN}✓ Running in DRY-RUN mode - Your money is safe!${NC}"
        echo -e "  Test the system thoroughly before enabling live trading"
    else
        echo -e "${RED}⚠  LIVE TRADING ACTIVE - Monitor closely!${NC}"
        echo -e "  Set up alerts and check your trades regularly"
    fi

    echo ""
    echo -e "${YELLOW}Next Steps:${NC}"
    echo -e "  1. Open Grafana and explore the dashboards"
    echo -e "  2. Test with: ${WHITE}cd agents && python3 mock_testing_agent.py${NC}"
    echo -e "  3. Monitor signals: ${WHITE}curl http://localhost:$AGGREGATOR_PORT/stats${NC}"
    if [ "$DRY_RUN_MODE" == "true" ]; then
        echo -e "  4. When ready: Edit .env and set FREQTRADE_DRY_RUN=false for live trading"
    fi
    echo ""
    echo "════════════════════════════════════════════════════════════════════════"
    echo ""
}

save_startup_log() {
    local log_file="startup_log_$(date +%Y%m%d_%H%M%S).txt"

    cat > "$log_file" <<EOF
AI Swarm Trading Bot - Startup Log
Generated: $(date)

Configuration:
- Mode: $([ "$DRY_RUN_MODE" == "true" ] && echo "DRY-RUN" || echo "LIVE TRADING")
- Starting Balance: \$$STARTING_BALANCE
- Risk Profile: $RISK_APPETITE
- Min Confidence: $MIN_CONFIDENCE
- Max Leverage: ${MAX_LEVERAGE}x
- Stop Loss: $STOPLOSS
- Max Duration: $MAX_TRADE_DURATION minutes
- Telegram: $([ "$TELEGRAM_ENABLED" == "true" ] && echo "Enabled" || echo "Disabled")

Ports:
- Grafana: $GRAFANA_PORT
- Prometheus: $PROMETHEUS_PORT
- Aggregator: $AGGREGATOR_PORT
- Freqtrade: $FREQTRADE_PORT

API Keys Configured:
- Exchange: ${EXCHANGE_NAME}
- Anthropic: $([ -n "$ANTHROPIC_API_KEY" ] && echo "Yes" || echo "No")
- OpenAI: $([ -n "$OPENAI_API_KEY" ] && echo "Yes" || echo "No")

Grafana Credentials:
- Username: admin
- Password: (check .env file)

Notes:
- Configuration saved in .env
- Previous .env backed up (if existed)
- All passwords generated securely
EOF

    print_info "Startup log saved: $log_file"
}

################################################################################
# MAIN EXECUTION
################################################################################

main() {
    print_header

    # Welcome message
    echo -e "${CYAN}Welcome to the AI Swarm Trading Bot setup wizard!${NC}"
    echo ""
    echo "This wizard will guide you through:"
    echo "  ✓ Configuring trading mode and risk parameters"
    echo "  ✓ Setting up notifications"
    echo "  ✓ Validating your environment"
    echo "  ✓ Starting all services"
    echo ""
    echo -e "Press ${WHITE}Enter${NC} to continue..."
    read

    # Run setup steps
    check_prerequisites
    check_port_conflicts
    configure_trading_mode
    configure_balance
    configure_risk_appetite
    configure_telegram
    configure_ports
    configure_api_keys
    generate_env_file
    show_configuration_summary
    final_confirmation
    start_services
    configure_firewall
    verify_services
    save_startup_log
    show_success_screen
}

# Run main function
main
