# AI Swarm Trading Bot

A sophisticated unified trading bot system that combines **Moon Dev AI Agents** (for intelligence/signal generation) with **Freqtrade** (for execution), orchestrated through n8n workflows and monitored via Prometheus/Grafana.

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────────────┐
│                         TIER 1: INTELLIGENCE                        │
│                     Moon Dev AI Agents                              │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │   Market     │  │  Sentiment   │  │    Whale     │             │
│  │   Analysis   │  │   Analysis   │  │   Tracking   │             │
│  └──────────────┘  └──────────────┘  └──────────────┘             │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐             │
│  │   Funding    │  │  Technical   │  │   On-Chain   │             │
│  │     Rate     │  │  Analysis    │  │   Analysis   │             │
│  └──────────────┘  └──────────────┘  └──────────────┘             │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                  TIER 2: SIGNAL AGGREGATION                         │
│                                                                     │
│  ┌────────────────────────────────────────────────────┐            │
│  │         Signal Aggregator (FastAPI)                │            │
│  │  • Collects signals from all AI agents             │            │
│  │  • Weighted consensus algorithm                    │            │
│  │  • Signal validation & filtering                   │            │
│  │  • Publishes to Redis                              │            │
│  └────────────────────────────────────────────────────┘            │
│                                                                     │
│  ┌──────────────┐         ┌──────────────────────────┐            │
│  │    Redis     │◄────────┤   PostgreSQL             │            │
│  │ Message Queue│         │ Signal Storage/Analytics │            │
│  └──────────────┘         └──────────────────────────┘            │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                    TIER 3: EXECUTION                                │
│                                                                     │
│  ┌─────────────────────────┐    ┌─────────────────────────┐       │
│  │  Freqtrade Aggressive   │    │ Freqtrade Conservative  │       │
│  │  • AISwarmStrategy      │    │  • AISwarmStrategy      │       │
│  │  • High risk/reward     │    │  • Lower risk           │       │
│  │  • 5 concurrent trades  │    │  • 3 concurrent trades  │       │
│  │  • Higher leverage      │    │  • Lower leverage       │       │
│  └─────────────────────────┘    └─────────────────────────┘       │
└─────────────────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────────────┐
│                 TIER 4: ORCHESTRATION & MONITORING                  │
│                                                                     │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐            │
│  │     n8n      │  │  Prometheus  │  │   Grafana    │            │
│  │  Workflows   │  │   Metrics    │  │ Dashboards   │            │
│  └──────────────┘  └──────────────┘  └──────────────┘            │
└─────────────────────────────────────────────────────────────────────┘
```

## Component Descriptions

### Tier 1: Intelligence (Moon Dev AI Agents)

AI agents analyze different aspects of the market:
- **Market Analysis**: Overall market trends, support/resistance levels
- **Sentiment Analysis**: Social media, news sentiment
- **Whale Tracking**: Large wallet movements and institutional activity
- **Funding Rate**: Perpetual futures funding rates analysis
- **Technical Analysis**: Chart patterns, indicators
- **On-Chain Analysis**: Blockchain metrics and activity

### Tier 2: Signal Aggregation

**Signal Aggregator** (`/aggregator`):
- Receives signals from all AI agents via REST API
- Applies weighted voting mechanism based on agent reliability
- Generates consensus signals with confidence scores
- Publishes to Redis for real-time consumption
- Stores all signals in PostgreSQL for analytics

**Consensus Algorithm**:
- Each signal source has a configurable weight
- Signals are grouped by type (long/short/neutral)
- Weighted average determines final consensus
- Minimum confidence threshold: 0.65
- Minimum agreeing signals: 2
- Signal expiration: 15 minutes

### Tier 3: Execution (Freqtrade)

**AISwarmStrategy** (`/strategies/AISwarmStrategy.py`):
- Subscribes to consensus signals from Redis
- Validates signal freshness and confidence
- Dynamic position sizing based on confidence
- Adaptive leverage (1x - 3x based on signal strength)
- Multiple safety mechanisms (max duration, hard stops)

**Two Instance Configuration**:
1. **Aggressive**: Higher risk/reward, 5 concurrent trades, more pairs
2. **Conservative**: Lower risk, 3 concurrent trades, major pairs only

### Tier 4: Orchestration & Monitoring

- **n8n**: Workflow automation (webhook triggers, notifications)
- **Prometheus**: Metrics collection from all services
- **Grafana**: Real-time dashboards and alerts

## Quick Start

### Prerequisites

- Docker & Docker Compose
- Python 3.11+
- Exchange API keys (Binance, etc.)
- LLM API keys (Anthropic/OpenAI for AI agents)

### Installation

1. **Clone and setup environment**:
```bash
cd /home/amdb/Desktop/abswarmtraderbot
cp .env.example .env
# Edit .env with your API keys and credentials
```

2. **Start all services**:
```bash
make setup    # First time setup
make dev      # Start in development mode
```

3. **Verify services**:
```bash
# Check service health
docker-compose ps

# View logs
make logs

# Check aggregator API
curl http://localhost:8000/health
```

4. **Access dashboards**:
- Grafana: http://localhost:3000 (admin/changeme)
- n8n: http://localhost:5678 (admin/changeme)
- Prometheus: http://localhost:9090
- Freqtrade Aggressive: http://localhost:8080
- Freqtrade Conservative: http://localhost:8081

## Environment Variables

See `.env.example` for all required variables:

### Critical Variables
- `ANTHROPIC_API_KEY`: For Claude-based AI agents
- `OPENAI_API_KEY`: For GPT-based AI agents
- `EXCHANGE_API_KEY`: Your exchange API key
- `EXCHANGE_API_SECRET`: Your exchange API secret

### Database Credentials
- `POSTGRES_DB`: Database name (default: swarm_db)
- `POSTGRES_USER`: Database user (default: swarm_user)
- `POSTGRES_PASSWORD`: Database password

### Service Configuration
- `LOG_LEVEL`: Logging level (INFO/DEBUG/WARNING)
- `N8N_ENCRYPTION_KEY`: n8n encryption key
- `GRAFANA_PASSWORD`: Grafana admin password

## Usage

### Submitting Signals from AI Agents

```python
import requests

# Submit a signal
signal = {
    "source": "market_analysis",
    "signal_type": "long",
    "pair": "BTC/USDT",
    "confidence": 0.85,
    "timeframe": "5m",
    "metadata": {
        "rsi": 45,
        "trend": "bullish"
    },
    "reasoning": "Strong uptrend with oversold RSI indicating potential reversal"
}

response = requests.post(
    "http://localhost:8000/signal",
    json=signal
)
print(response.json())
```

### Retrieving Consensus

```python
# Get consensus for a pair
response = requests.get(
    "http://localhost:8000/consensus/BTC-USDT/5m"
)
consensus = response.json()
print(f"Signal: {consensus['signal_type']}")
print(f"Confidence: {consensus['confidence']}")
print(f"Sources: {consensus['contributing_signals']}")
```

### Checking System Stats

```bash
# Aggregator stats
curl http://localhost:8000/stats

# Prometheus metrics
curl http://localhost:9091/metrics
```

## Development

### Project Structure

```
abswarmtraderbot/
├── agents/                    # Moon Dev AI agent implementations
├── strategies/                # Freqtrade strategy files
│   └── AISwarmStrategy.py
├── aggregator/                # Signal aggregation service
│   ├── api.py                # FastAPI REST API
│   ├── signal_aggregator.py  # Core consensus engine
│   └── requirements.txt
├── config/                    # Configuration files
│   ├── dev/
│   ├── staging/
│   ├── prod/
│   ├── freqtrade_aggressive.json
│   ├── freqtrade_conservative.json
│   └── aggregator_config.yml
├── docker/                    # Dockerfiles
│   ├── aggregator/
│   ├── postgres/
│   └── metrics/
├── n8n-workflows/            # n8n workflow templates
├── monitoring/               # Prometheus & Grafana configs
│   ├── prometheus/
│   │   ├── prometheus.yml
│   │   └── alerts.yml
│   └── grafana/
│       ├── dashboards/
│       └── datasources/
├── tests/                    # Test suite
│   ├── unit/
│   └── integration/
├── docs/                     # Additional documentation
├── docker-compose.yml        # Main orchestration file
├── Makefile                  # Convenience commands
├── requirements.txt          # Python dependencies
├── .env.example             # Environment template
└── README.md                # This file
```

### Running Tests

```bash
make test                     # Run all tests
python -m pytest tests/unit   # Unit tests only
python -m pytest tests/integration  # Integration tests
```

### Development Mode

```bash
# Start with hot reload
make dev

# Rebuild specific service
docker-compose up -d --build signal_aggregator

# View specific service logs
docker-compose logs -f signal_aggregator
```

## Configuration

### Adjusting Consensus Weights

Edit `config/aggregator_config.yml`:

```yaml
consensus:
  source_weights:
    market_analysis: 1.2    # Increase for more influence
    sentiment: 0.9
    whale_tracking: 1.3     # Highest weight
    funding_rate: 1.0
    technical: 1.1
    on_chain: 1.2
```

### Freqtrade Strategy Tuning

Edit `strategies/AISwarmStrategy.py`:

```python
# Minimum confidence for trade entry
min_confidence = 0.70  # Increase for more selective trading

# Maximum trade duration
max_trade_duration = 240  # minutes

# Stoploss
stoploss = -0.03  # -3%
```

### Adding More Freqtrade Instances

1. Add to `docker-compose.yml`:
```yaml
freqtrade_balanced:
  image: freqtradeorg/freqtrade:stable
  volumes:
    - ./strategies:/freqtrade/user_data/strategies
    - ./config/freqtrade_balanced.json:/freqtrade/user_data/config.json
  # ... rest of config
```

2. Create config file: `config/freqtrade_balanced.json`

## Monitoring & Analytics

### Grafana Dashboards

1. **Signal Flow Dashboard**:
   - Signals received per source
   - Consensus generation rate
   - Signal confidence distribution

2. **Trading Performance Dashboard**:
   - Win rate by instance
   - Profit/loss tracking
   - Open positions

3. **System Health Dashboard**:
   - Redis queue depth
   - Database performance
   - API latency

### Prometheus Alerts

Configured in `monitoring/prometheus/alerts.yml`:
- High signal processing latency
- Low consensus confidence
- Database connection failures
- Redis queue overflow

## Production Deployment

### Security Checklist

- [ ] Change all default passwords
- [ ] Use strong JWT secrets
- [ ] Enable SSL/TLS for all services
- [ ] Restrict network access (firewall rules)
- [ ] Use secrets management (Vault, AWS Secrets Manager)
- [ ] Enable 2FA on exchange accounts
- [ ] Review API key permissions (trading only, no withdrawals)

### Scaling Considerations

1. **Horizontal Scaling**:
   - Add more Freqtrade instances for different strategies
   - Run multiple aggregator instances (load balanced)

2. **Database Optimization**:
   - Enable PostgreSQL replication
   - Add read replicas for analytics
   - Implement data retention policies

3. **Redis Clustering**:
   - Use Redis Cluster for high availability
   - Enable persistence (AOF + RDB)

### Backup Strategy

```bash
# Automated backups
make backup-db    # Backup PostgreSQL
make backup-config  # Backup configurations

# Restore from backup
make restore-db BACKUP_FILE=backup_2024-01-01.sql
```

## Troubleshooting

### Common Issues

**Signal Aggregator not receiving signals**:
```bash
# Check Redis connection
docker-compose exec redis redis-cli ping

# Check aggregator logs
docker-compose logs -f signal_aggregator
```

**Freqtrade not executing trades**:
```bash
# Verify consensus signals are being published
docker-compose exec redis redis-cli MONITOR

# Check Freqtrade logs
docker-compose logs -f freqtrade_aggressive
```

**Database connection errors**:
```bash
# Check PostgreSQL health
docker-compose exec postgres pg_isready

# View connection attempts
docker-compose logs postgres | grep ERROR
```

## API Reference

### Signal Aggregator API

**Submit Signal**:
```
POST /signal
Content-Type: application/json

{
  "source": "market_analysis",
  "signal_type": "long",
  "pair": "BTC/USDT",
  "confidence": 0.85,
  "timeframe": "5m",
  "metadata": {},
  "reasoning": "..."
}
```

**Get Consensus**:
```
GET /consensus/{pair}/{timeframe}

Response:
{
  "pair": "BTC/USDT",
  "signal_type": "long",
  "confidence": 0.82,
  "timestamp": "2024-01-01T12:00:00Z",
  "contributing_signals": 4,
  "sources": ["market_analysis", "technical", "whale_tracking", "funding_rate"]
}
```

**Health Check**:
```
GET /health

Response:
{
  "status": "healthy",
  "redis_connected": true,
  "postgres_connected": true,
  "version": "1.0.0"
}
```

## Contributing

Contributions are welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Submit a pull request

## License

MIT License - See LICENSE file for details

## Disclaimer

**IMPORTANT**: This is experimental trading software. Use at your own risk.
- Always start with dry-run mode (paper trading)
- Never invest more than you can afford to lose
- Past performance does not guarantee future results
- The authors are not responsible for any financial losses

## Support

- Issues: https://github.com/yourusername/abswarmtraderbot/issues
- Documentation: https://docs.abswarmtrader.com
- Discord: https://discord.gg/abswarmtrader

## Roadmap

- [ ] Machine learning model for weight optimization
- [ ] Multi-exchange support
- [ ] Mobile app for monitoring
- [ ] Advanced backtesting framework
- [ ] Strategy marketplace
- [ ] Live trading competition mode

---

Built with ❤️ using Claude AI, Moon Dev AI Agents, and Freqtrade
