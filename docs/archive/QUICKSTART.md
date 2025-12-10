# Quick Start Guide

Get your AI Swarm Trading Bot up and running in 10 minutes.

## Prerequisites

- Docker & Docker Compose installed
- Python 3.11+ installed
- Exchange API keys (Binance recommended)
- Anthropic API key (for AI agents)

## Step 1: Clone and Configure

```bash
cd /home/amdb/Desktop/abswarmtraderbot

# Create environment file
cp .env.example .env

# Edit .env with your API keys
nano .env
```

Required variables to set:
```bash
ANTHROPIC_API_KEY=sk-ant-your-key-here
EXCHANGE_API_KEY=your-exchange-key
EXCHANGE_API_SECRET=your-exchange-secret
POSTGRES_PASSWORD=your-secure-password
```

## Step 2: Initial Setup

```bash
# Run setup (installs dependencies and builds images)
make setup
```

## Step 3: Start Services

```bash
# Start all services
make dev
```

This will start:
- ✅ Redis (message queue)
- ✅ PostgreSQL (signal storage)
- ✅ Signal Aggregator (consensus engine)
- ✅ Freqtrade instances (trading bots)
- ✅ n8n (workflow orchestration)
- ✅ Prometheus (metrics)
- ✅ Grafana (dashboards)

## Step 4: Verify Everything is Running

```bash
# Check service health
make health

# View logs
make logs
```

Expected output:
```
Signal Aggregator: {"status": "healthy", "redis_connected": true, ...}
Redis: PONG
PostgreSQL: accepting connections
```

## Step 5: Send Your First Signal

```python
# test_signal.py
import requests

signal = {
    "source": "manual_test",
    "signal_type": "long",
    "pair": "BTC/USDT",
    "confidence": 0.85,
    "timeframe": "5m",
    "metadata": {"test": True},
    "reasoning": "Testing the system"
}

response = requests.post(
    "http://localhost:8000/signal",
    json=signal
)

print(response.json())
```

Run it:
```bash
python test_signal.py
```

## Step 6: Check Consensus

```bash
# Wait a few seconds, then check consensus
curl http://localhost:8000/consensus/BTC-USDT/5m | python -m json.tool
```

## Step 7: Run Example AI Agent

```bash
# Set your API key
export ANTHROPIC_API_KEY=your-key-here

# Run the example market analysis agent
python agents/example_market_analysis_agent.py
```

The agent will:
1. Fetch market data for BTC/USDT, ETH/USDT, SOL/USDT
2. Analyze with Claude AI
3. Send signals to aggregator every 5 minutes

## Step 8: Access Dashboards

Open in your browser:

- **Grafana**: http://localhost:3000
  - Username: `admin`
  - Password: (check your `.env` file)

- **n8n**: http://localhost:5678
  - Username: `admin`
  - Password: (check your `.env` file)

- **Prometheus**: http://localhost:9090

- **Signal Aggregator API Docs**: http://localhost:8000/docs

## Step 9: Monitor Trading

```bash
# View Freqtrade logs
make logs-freq

# Check aggregator stats
make stats

# Watch Redis activity
make monitor-redis
```

## Step 10: Start Live Trading (When Ready)

⚠️ **WARNING**: Only do this after thorough testing in dry-run mode!

1. Edit Freqtrade configs:
```bash
nano config/freqtrade_aggressive.json
```

2. Change:
```json
{
  "dry_run": false,
  "exchange": {
    "key": "your-real-api-key",
    "secret": "your-real-api-secret"
  }
}
```

3. Restart Freqtrade:
```bash
docker-compose restart freqtrade_aggressive
```

## Common Commands

```bash
# Start all services
make dev

# Stop all services
make stop

# Restart services
make restart

# View logs
make logs
make logs-agg    # Aggregator only
make logs-freq   # Freqtrade only

# Check health
make health

# Get stats
make stats

# Clean everything (⚠️ removes all data)
make clean

# Backup database
make backup-db

# Access shells
make shell-agg       # Aggregator container
make shell-redis     # Redis CLI
make shell-postgres  # PostgreSQL CLI
```

## Troubleshooting

### Services won't start

```bash
# Check Docker is running
docker ps

# View error logs
docker-compose logs
```

### Aggregator can't connect to Redis/PostgreSQL

```bash
# Check services are running
docker-compose ps

# Test connections
docker-compose exec redis redis-cli ping
docker-compose exec postgres pg_isready
```

### No signals appearing

1. Check agent is running:
```bash
ps aux | grep python
```

2. Check aggregator logs:
```bash
make logs-agg
```

3. Verify API endpoint:
```bash
curl http://localhost:8000/health
```

### Freqtrade not trading

1. Check dry_run is enabled (for testing)
2. Verify strategy is loaded
3. Check exchange connection:
```bash
make logs-freq | grep -i "exchange"
```

## Next Steps

- [Create custom AI agents](agents/README.md)
- [Configure consensus weights](config/aggregator_config.yml)
- [Set up Telegram notifications](.env.example)
- [Add custom Freqtrade strategies](strategies/)
- [Build n8n workflows](n8n-workflows/)

## Support

If you encounter issues:
1. Check logs: `make logs`
2. Verify .env configuration
3. Review README.md for detailed docs
4. Check GitHub issues

## Safety Reminders

- ⚠️ **Always test in dry-run mode first**
- 💰 **Never risk more than you can afford to lose**
- 🔑 **Use API keys with trading permissions only (no withdrawals)**
- 📊 **Monitor your bot regularly**
- 🛡️ **Enable 2FA on your exchange account**

---

Happy trading! 🚀
