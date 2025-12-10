# AI Swarm Trading Bot - Scripts Documentation

## Overview

This document provides complete documentation for the bot control scripts, including all access credentials and operational procedures.

## Scripts Summary

| Script | Purpose | Usage |
|--------|---------|-------|
| `start_bot_updated.sh` | Start bot with DNS fix + firewall check | `./start_bot_updated.sh` |
| `stop_bot.sh` | Stop all services + optional firewall cleanup | `./stop_bot.sh` |
| `configure_firewall.sh` | Enable LAN access to all services | `sudo ./configure_firewall.sh` |
| `remove_firewall_rules.sh` | Remove firewall rules for bot services | `sudo ./remove_firewall_rules.sh` |
| `start_bot.sh` | Interactive setup wizard | `./start_bot.sh` |
| `check_system.sh` | Health check | `./check_system.sh` |
| `fix_docker_dns.sh` | Fix Docker DNS (requires sudo) | `./fix_docker_dns.sh` |

---

## 🔒 configure_firewall.sh

### Purpose
Configures UFW firewall to allow LAN access to all AI Swarm Trading Bot services.

### What It Does

1. **Auto-detects LAN Subnet**
   - Identifies your local network range (e.g., 192.168.8.0/24)
   - Prompts for manual entry if auto-detection fails

2. **Opens Required Ports**
   - Port 3000: Grafana Dashboard
   - Port 8000: Signal Aggregator API
   - Port 8080: Freqtrade Web UI
   - Port 9090: Prometheus
   - Port 9091: Metrics Exporter
   - Port 5434: PostgreSQL Database
   - Port 6379: Redis
   - Port 5679: n8n Automation

3. **Security Features**
   - Restricts access to LAN subnet only (not internet-accessible)
   - Ensures SSH access remains enabled
   - Enables UFW if not already active
   - Adds descriptive comments to each rule

### Usage

```bash
# Run with sudo (requires password)
sudo ./configure_firewall.sh

# Follow the prompts
# Confirm LAN subnet
# Confirm port configuration
```

### Output

Shows current UFW status with all configured rules for the bot services.

### Security Notes

- Access is restricted to your LAN subnet only
- Services are NOT exposed to the internet
- SSH access is automatically preserved
- All rules are commented for easy identification

---

## 🔓 remove_firewall_rules.sh

### Purpose
Removes UFW firewall rules to block LAN access to AI Swarm Trading Bot services.

### What It Does

1. **Identifies Rules**
   - Finds all rules for bot service ports
   - Lists rules to be removed

2. **Removes Rules Safely**
   - Deletes rules in reverse order (prevents numbering issues)
   - Confirms each port processed
   - Reloads firewall

3. **Shows Final Status**
   - Displays remaining UFW rules
   - Confirms services no longer accessible from LAN

### Usage

```bash
# Run with sudo (requires password)
sudo ./remove_firewall_rules.sh

# Confirm removal when prompted
```

### When to Use

- When stopping the bot permanently
- When troubleshooting connectivity issues
- When changing network configuration
- When you want to restrict access to localhost only

---

## 🚀 start_bot_updated.sh

### Purpose
Updated startup script that handles the Binance API DNS fix by using host networking for Freqtrade, and offers to configure firewall for LAN access.

### What It Does

1. **Prerequisites Check**
   - Verifies Docker and Docker Compose installed
   - Checks if Docker daemon is running
   - Validates .env file exists

2. **Stops Old Containers**
   - Cleanly stops any running Freqtrade instances
   - Prevents port conflicts

3. **Starts Core Services**
   - PostgreSQL (database)
   - Redis (message queue)
   - Signal Aggregator (AI coordination)
   - Prometheus (metrics)
   - Grafana (dashboards)
   - Metrics Exporter (custom metrics)

4. **Starts Freqtrade (Host Networking)**
   - Uses `docker-compose.freqtrade-hostnet.yml`
   - Bypasses Docker DNS issues
   - Connects to Binance successfully

5. **Installs Dependencies**
   - Checks if `redis` Python module installed
   - Installs from cached wheels if needed
   - Restarts Freqtrade if installation needed

6. **Verifies Services**
   - Checks all containers running
   - Tests API endpoints
   - Confirms Freqtrade operational status

7. **Displays Access Information**
   - Shows all credentials
   - Provides URLs for all services
   - Saves info to `STARTUP_INFO.txt`

### Usage

```bash
# Simple start (uses existing .env)
./start_bot_updated.sh

# With sudo for better permissions (optional)
sudo ./start_bot_updated.sh
```

### Output Files

- `STARTUP_INFO.txt` - Access credentials and URLs
- `/tmp/docker_core_start.log` - Core services startup log
- `/tmp/docker_freqtrade_start.log` - Freqtrade startup log

### Access Information Displayed

The script shows:
- **Grafana**: URL, username, password
- **Prometheus**: URL (no auth)
- **Freqtrade**: URL, username, password
- **Signal Aggregator**: API URLs
- **Database**: Connection details

### Example Output

```
════════════════════════════════════════════════════════════════════════
                 🎉 AI SWARM TRADING BOT STARTED! 🎉
════════════════════════════════════════════════════════════════════════

╔═══════════════════════════════════════════════════════════════════╗
║                        ACCESS INFORMATION                         ║
╚═══════════════════════════════════════════════════════════════════╝

📊 GRAFANA DASHBOARD
   URL:      http://localhost:3000
   URL (LAN): http://192.168.8.129:3000
   Username: admin
   Password: [from .env file]

📈 PROMETHEUS MONITORING
   URL:      http://localhost:9090
   URL (LAN): http://192.168.8.129:9090
   Note:     No authentication required

🤖 FREQTRADE WEB UI
   URL:      http://localhost:8080
   Username: freqtrader
   Password: FreqTrader2024!Secure

🔌 SIGNAL AGGREGATOR API
   API URL:  http://localhost:8000
   Docs:     http://localhost:8000/docs
   Health:   http://localhost:8000/health
```

---

## 🛑 stop_bot.sh

### Purpose
Gracefully stops all AI Swarm Trading Bot services with safety checks.

### What It Does

1. **Checks Running Containers**
   - Lists all active bot containers
   - Shows their status

2. **Safety Check**
   - Reads .env to determine trading mode
   - Warns if in LIVE TRADING mode
   - Confirms user wants to proceed

3. **Stops Services in Order**
   - Freqtrade (trading bot) first
   - Monitoring services (Prometheus, Grafana)
   - Data services (PostgreSQL, Redis)
   - Other services (n8n, etc.)

4. **Verifies Shutdown**
   - Checks no containers still running
   - Reports any stragglers

5. **Offers Cleanup**
   - Option to remove containers
   - Option to remove volumes (deletes ALL data)
   - Multiple confirmation for destructive actions

6. **Shows Summary**
   - Final status
   - Commands to restart
   - Reminders about exchange positions

### Usage

```bash
# Interactive stop with prompts
./stop_bot.sh

# Or manually stop services
docker-compose stop
docker-compose -f docker-compose.freqtrade-hostnet.yml stop
```

### Safety Features

- ⚠️ Warns if LIVE TRADING active
- ⚠️ Reminds about open exchange positions
- ⚠️ Multiple confirmations for data deletion
- ✓ Saves shutdown log

### Cleanup Options

**Option 1: Stop only** (Default)
- Containers remain (stopped)
- Volumes retained
- Data preserved
- Fast restart possible

**Option 2: Remove containers**
- Containers deleted
- Volumes retained
- Data preserved
- Rebuild needed to restart

**Option 3: Remove containers and volumes** (Destructive!)
- Everything deleted
- All data lost
- Complete fresh start needed

### Output Files

- `shutdown_log_[timestamp].txt` - Shutdown record

---

## 📋 Access Credentials Reference

### Grafana Dashboard

**Local Access:**
```
URL:      http://localhost:3000
Username: admin
Password: [check .env file - GRAFANA_PASSWORD]
```

**LAN Access:**
```
URL: http://192.168.8.129:3000
```

**Default Dashboards:**
- Swarm Overview
- Trading Performance
- System Metrics

### Prometheus

**Local Access:**
```
URL: http://localhost:9090
Auth: None required
```

**LAN Access:**
```
URL: http://192.168.8.129:9090
```

**Useful Queries:**
- `signal_aggregator_pending_signals`
- `signal_aggregator_consensus_confidence`
- `freqtrade_open_trades`

### Freqtrade Web UI

**Local Access:**
```
URL:      http://localhost:8080
Username: freqtrader
Password: FreqTrader2024!Secure
```

**Note**: Uses host networking, so accessible via localhost only (not via Docker network name)

**Features:**
- View open trades
- Manual trade entry/exit
- Strategy parameters
- Performance stats

### Signal Aggregator API

**API Endpoints:**
```
Base URL: http://localhost:8000
Docs:     http://localhost:8000/docs (Swagger UI)
Health:   http://localhost:8000/health
```

**Key Endpoints:**
- `POST /signal` - Submit signal from agent
- `GET /consensus/{pair}/{timeframe}` - Get latest consensus
- `GET /stats` - System statistics
- `POST /performance/{consensus_id}` - Update performance

### PostgreSQL Database

**Connection Details:**
```
Host:     localhost:5434
Database: swarm_db
Username: swarm_user
Password: [check .env file - POSTGRES_PASSWORD]
```

**Access:**
```bash
# Via docker
docker exec -it swarm_postgres psql -U swarm_user -d swarm_db

# Via local psql
psql -h localhost -p 5434 -U swarm_user -d swarm_db
```

**Important Tables:**
- `signals` - All incoming signals
- `consensus_signals` - Generated consensus
- `trades` - Trade execution history
- `source_performance_history` - Agent performance

### Redis

**Connection:**
```
Host:     localhost:6379
Password: None
```

**Access:**
```bash
# Via docker
docker exec -it swarm_redis redis-cli

# Via local redis-cli
redis-cli -h localhost -p 6379
```

**Key Patterns:**
- `signal:*` - Signal data
- `consensus:*` - Consensus results
- Pub/sub channels for real-time updates

---

## 🔄 Common Workflows

### First-Time Setup (LAN Access)

```bash
# 1. Start the bot
./start_bot_updated.sh

# 2. When prompted, configure firewall for LAN access
# Choose "yes" to run firewall configuration
# This enables access from phones, tablets, other computers on your network

# 3. Access services from any LAN device:
# - Grafana: http://192.168.8.129:3000
# - Freqtrade: http://192.168.8.129:8080
# - Prometheus: http://192.168.8.129:9090
```

### Daily Startup

```bash
# Quick start (if configured)
./start_bot_updated.sh

# Firewall rules persist across restarts
# No need to reconfigure unless you removed them

# Wait for "BOT STARTED" message
# Open Grafana: http://localhost:3000 (local)
# Or from phone: http://192.168.8.129:3000 (LAN)
```

### Daily Shutdown

```bash
# Safe stop
./stop_bot.sh

# Answer prompts
# Containers remain for fast restart
```

### Check System Health

```bash
# Automated health check
./check_system.sh

# Manual checks
docker ps
docker logs swarm_freqtrade_hostnet --tail=50
curl http://localhost:8000/health
```

### View Logs

```bash
# All services
docker-compose logs -f

# Specific service
docker logs -f swarm_freqtrade_hostnet
docker logs -f swarm_aggregator
docker logs -f swarm_postgres

# Last N lines
docker logs swarm_freqtrade_hostnet --tail=100
```

### Test Signal Generation

```bash
# Start mock agents
cd agents
python3 mock_testing_agent.py multi

# Check aggregator stats
curl http://localhost:8000/stats | python3 -m json.tool

# View in Grafana
# Open http://localhost:3000
```

### Restart After Issues

```bash
# Stop everything
./stop_bot.sh

# Wait 10 seconds
sleep 10

# Start fresh
./start_bot_updated.sh

# Verify
./check_system.sh
```

### Complete Reset

```bash
# Stop and remove EVERYTHING (including data)
./stop_bot.sh
# Choose "yes" to remove containers
# Choose "yes" to remove volumes
# Confirm deletion

# Reconfigure
./start_bot.sh  # Interactive wizard

# Or use existing config
./start_bot_updated.sh
```

---

## ⚙️ Configuration Files

### .env
Main configuration file with all settings and credentials.

**Location**: `/home/amdb/Desktop/abswarmtraderbot/.env`

**Key Variables:**
```bash
# Trading
FREQTRADE_DRY_RUN=true
FREQTRADE_DRY_RUN_WALLET=10000

# Access
GRAFANA_PASSWORD=<auto-generated>
FREQTRADE_API_PASSWORD=FreqTrader2024!Secure

# Database
POSTGRES_PASSWORD=<auto-generated>

# Strategy
MIN_CONFIDENCE=0.70
MAX_LEVERAGE=3.0
STOPLOSS=-0.03
```

### docker-compose.yml
Main services configuration (core services).

### docker-compose.freqtrade-hostnet.yml
Freqtrade with host networking (DNS fix).

---

## 🚨 Troubleshooting

### Script Won't Start

**Symptom**: `./start_bot_updated.sh` fails

**Solutions**:
```bash
# Check permissions
chmod +x start_bot_updated.sh

# Check prerequisites
docker --version
docker-compose --version
docker info

# Check .env exists
ls -la .env

# Run interactively
bash -x ./start_bot_updated.sh
```

### Services Won't Stop

**Symptom**: `./stop_bot.sh` doesn't stop containers

**Solutions**:
```bash
# Force stop
docker stop $(docker ps -q --filter "name=swarm_")

# Or individually
docker stop swarm_freqtrade_hostnet
docker stop swarm_aggregator
# etc.

# Nuclear option
docker stop $(docker ps -aq)
```

### Access Info Not Displaying

**Symptom**: Credentials not shown after startup

**Solutions**:
```bash
# Check STARTUP_INFO.txt
cat STARTUP_INFO.txt

# Check .env directly
cat .env | grep PASSWORD

# Regenerate
source .env
echo "Grafana: $GRAFANA_PASSWORD"
echo "Postgres: $POSTGRES_PASSWORD"
```

### Redis Module Missing

**Symptom**: Freqtrade can't load strategy

**Solution**:
```bash
# Check module
docker exec swarm_freqtrade_hostnet python3 -c "import redis"

# Install manually
docker exec swarm_freqtrade_hostnet pip install redis

# Restart
docker-compose -f docker-compose.freqtrade-hostnet.yml restart
```

---

## 📝 Script Maintenance

### Updating Scripts

```bash
# Backup before editing
cp start_bot_updated.sh start_bot_updated.sh.backup
cp stop_bot.sh stop_bot.sh.backup

# Edit
nano start_bot_updated.sh

# Test syntax
bash -n start_bot_updated.sh

# Test run (dry-run mode safe)
./start_bot_updated.sh
```

### Version Control

```bash
# Track changes
git add start_bot_updated.sh stop_bot.sh
git commit -m "Updated bot control scripts"

# Compare versions
git diff start_bot_updated.sh
```

---

## 🔒 Security Notes

1. **Never commit .env to git**
   - Contains passwords and API keys
   - Already in .gitignore

2. **Change default passwords**
   - Freqtrade: Edit FREQTRADE_API_PASSWORD in .env
   - Grafana: Change via UI or .env

3. **Use strong passwords**
   - Scripts generate secure passwords automatically
   - Don't use simple passwords for production

4. **Restrict access**
   - Firewall rules for production
   - VPN for remote access
   - No direct internet exposure

5. **API keys**
   - Trading permissions only (no withdrawals)
   - IP whitelist on exchange
   - Rotate regularly

---

## 📚 Related Documentation

- `BINANCE_CONNECTION_RESOLVED.md` - DNS fix details
- `DNS_FIX_SOLUTION.md` - Technical DNS troubleshooting
- `CLAUDE.md` - Complete system documentation
- `QUICKSTART.md` - Quick start guide
- `FINAL_SUMMARY.md` - System overview

---

**Last Updated**: 2025-12-03
**Scripts Version**: 2.0 (Host Networking)
**Status**: Production Ready
