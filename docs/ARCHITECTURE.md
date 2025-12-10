# System Architecture

Detailed architecture documentation for the AI Swarm Trading Bot.

## High-Level Overview

The system is designed as a **4-tier architecture** that separates concerns and enables scalability:

```
AI Agents (Tier 1)
    ↓ signals
Signal Aggregator (Tier 2)
    ↓ consensus
Trading Execution (Tier 3)
    ↓ metrics
Monitoring & Orchestration (Tier 4)
```

## Component Architecture

### Tier 1: Intelligence Layer

```
┌─────────────────────────────────────────────────────────────┐
│                    Moon Dev AI Agents                        │
│                                                              │
│  Agent Type          Data Sources        Output              │
│  ──────────────────────────────────────────────────────────  │
│  Market Analysis  │  OHLCV, Indicators │  Trading signals    │
│  Sentiment        │  Twitter, Reddit   │  Sentiment score    │
│  Whale Tracking   │  On-chain data     │  Whale alerts       │
│  Funding Rate     │  Exchange APIs     │  Funding analysis   │
│  Technical        │  Chart patterns    │  Pattern signals    │
│  On-Chain         │  Blockchain data   │  Chain metrics      │
│                                                              │
│  Each agent runs independently and posts signals via HTTP    │
└─────────────────────────────────────────────────────────────┘
```

**Key Characteristics**:
- **Autonomous**: Each agent runs independently
- **Specialized**: Focused on one aspect of analysis
- **Weighted**: Different trust levels based on performance
- **Async**: Non-blocking signal submission

**Signal Format**:
```json
{
  "source": "market_analysis",
  "signal_type": "long|short|neutral|close_long|close_short",
  "pair": "BTC/USDT",
  "confidence": 0.85,
  "timeframe": "5m",
  "metadata": { /* agent-specific data */ },
  "reasoning": "AI-generated explanation"
}
```

### Tier 2: Aggregation Layer

```
┌───────────────────────────────────────────────────────────────┐
│                    Signal Aggregator                          │
│                                                               │
│  ┌─────────────┐    ┌──────────────┐    ┌─────────────┐    │
│  │   FastAPI   │───▶│   Consensus  │───▶│   Redis     │    │
│  │  REST API   │    │   Engine     │    │  Pub/Sub    │    │
│  └─────────────┘    └──────────────┘    └─────────────┘    │
│         │                   │                    │           │
│         ▼                   ▼                    ▼           │
│  ┌─────────────────────────────────────────────────────┐    │
│  │             PostgreSQL Database                     │    │
│  │  • All signals (historical)                         │    │
│  │  • Consensus history                                │    │
│  │  • Performance analytics                            │    │
│  └─────────────────────────────────────────────────────┘    │
└───────────────────────────────────────────────────────────────┘
```

**Consensus Algorithm**:

1. **Collection**: Gather signals for same pair/timeframe
2. **Validation**: Filter invalid/expired signals
3. **Grouping**: Group by signal type (long/short/neutral)
4. **Weighting**: Apply source-specific weights
5. **Scoring**: Calculate weighted average for each type
6. **Selection**: Choose type with highest weighted score
7. **Confidence**: Calculate final confidence metric
8. **Publishing**: Publish to Redis + store in PostgreSQL

**Weighted Voting Formula**:
```
weighted_score = Σ(signal_confidence × source_weight) / Σ(source_weight)

where:
  source_weight = configured weight for that agent type
  signal_confidence = individual signal's confidence (0.0-1.0)
```

**Consensus Thresholds**:
- Minimum confidence: 0.65
- Minimum contributing signals: 2
- Signal expiration: 15 minutes

### Tier 3: Execution Layer

```
┌──────────────────────────────────────────────────────────────┐
│                    Freqtrade Instances                        │
│                                                              │
│  ┌─────────────────────────┐  ┌────────────────────────┐   │
│  │  Aggressive Instance    │  │  Conservative Instance │   │
│  │  • High risk/reward     │  │  • Lower risk          │   │
│  │  • 5 max trades         │  │  • 3 max trades        │   │
│  │  • 10 pairs             │  │  • 3 pairs (majors)    │   │
│  │  • Leverage: 1-3x       │  │  • Leverage: 1-2x      │   │
│  │  • Port: 8080           │  │  • Port: 8081          │   │
│  └─────────────────────────┘  └────────────────────────┘   │
│              │                            │                  │
│              └────────────┬───────────────┘                  │
│                           ▼                                  │
│                ┌─────────────────────┐                       │
│                │  AISwarmStrategy    │                       │
│                │  • Reads Redis      │                       │
│                │  • Validates signals│                       │
│                │  • Executes trades  │                       │
│                └─────────────────────┘                       │
└──────────────────────────────────────────────────────────────┘
```

**AISwarmStrategy Flow**:

```
1. populate_indicators()
   ├─ Fetch latest consensus from Redis
   ├─ Calculate technical indicators (RSI, MACD, EMA)
   └─ Add AI signal data to dataframe

2. populate_entry_trend()
   ├─ Check AI signal type (long/short)
   ├─ Verify confidence ≥ threshold
   ├─ Confirm with technical indicators
   └─ Set entry signal

3. populate_exit_trend()
   ├─ Check for opposite signal
   ├─ Check for neutral signal
   └─ Set exit signal

4. custom_stake_amount()
   ├─ Get consensus confidence
   ├─ Scale position size by confidence
   └─ Return adjusted stake

5. confirm_trade_entry()
   ├─ Double-check signal still valid
   ├─ Verify confidence still above threshold
   └─ Approve or reject entry

6. custom_exit()
   ├─ Check max trade duration
   ├─ Check for strong opposite signal
   └─ Force exit if needed
```

**Risk Management**:
- Hard stoploss: -3%
- Trailing stop: +1% (activates at +2%)
- Max trade duration: 4 hours
- Dynamic position sizing based on confidence
- Adaptive leverage (1x-3x) based on signal strength

### Tier 4: Orchestration & Monitoring

```
┌──────────────────────────────────────────────────────────────┐
│                   Monitoring Stack                            │
│                                                              │
│  ┌──────────────┐         ┌──────────────┐                  │
│  │  Prometheus  │────────▶│   Grafana    │                  │
│  │  (Metrics)   │         │ (Dashboards) │                  │
│  └──────────────┘         └──────────────┘                  │
│         ▲                                                     │
│         │                                                     │
│    ┌────┴─────────────────────────┐                         │
│    │   Metrics Exporter           │                         │
│    │   • Signal statistics        │                         │
│    │   • Consensus metrics        │                         │
│    │   • Trading performance      │                         │
│    │   • System health            │                         │
│    └──────────────────────────────┘                         │
│                                                              │
│  ┌──────────────────────────────────────────────────────┐  │
│  │                    n8n Workflows                      │  │
│  │  • Telegram notifications                            │  │
│  │  • Alert webhooks                                    │  │
│  │  • Automated actions                                 │  │
│  │  • Health check automation                           │  │
│  └──────────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────────────┘
```

## Data Flow

### Signal Submission Flow

```
1. AI Agent analyzes market
   │
   ├─▶ Generates signal
   │
   └─▶ POST /signal (HTTP)
        │
        ▼
   FastAPI validates
        │
        ├─▶ Store in PostgreSQL
        │
        ├─▶ Publish to Redis
        │
        └─▶ Add to aggregator buffer
             │
             ▼
   Aggregation Loop (every 30s)
        │
        ├─▶ Collect signals for each pair
        │
        ├─▶ Calculate consensus
        │
        └─▶ If consensus reached:
             ├─▶ Store in PostgreSQL
             ├─▶ Publish to Redis
             └─▶ Available for Freqtrade
```

### Trade Execution Flow

```
1. Freqtrade runs strategy loop (every 5s)
   │
   ├─▶ populate_indicators()
   │    └─▶ Fetch consensus from Redis
   │
   ├─▶ populate_entry_trend()
   │    ├─▶ Check AI signal
   │    ├─▶ Verify confidence
   │    └─▶ Confirm with technicals
   │
   ├─▶ If entry signal triggered:
   │    │
   │    ├─▶ custom_stake_amount()
   │    │    └─▶ Adjust size by confidence
   │    │
   │    ├─▶ confirm_trade_entry()
   │    │    └─▶ Final validation
   │    │
   │    └─▶ Place order on exchange
   │
   └─▶ For open trades:
        │
        ├─▶ populate_exit_trend()
        │
        ├─▶ custom_exit()
        │    ├─▶ Check max duration
        │    └─▶ Check opposite signal
        │
        └─▶ Close if exit triggered
```

## Database Schema

### PostgreSQL Tables

**signals**:
```sql
id                SERIAL PRIMARY KEY
source            VARCHAR(100)      -- Agent name
signal_type       VARCHAR(50)       -- long/short/neutral
pair              VARCHAR(50)       -- Trading pair
confidence        DECIMAL(5,4)      -- 0.0000 to 1.0000
timeframe         VARCHAR(10)       -- 5m, 15m, 1h, etc.
timestamp         TIMESTAMP         -- Signal creation time
metadata          JSONB             -- Additional data
reasoning         TEXT              -- AI explanation
created_at        TIMESTAMP DEFAULT NOW()
```

**consensus_signals**:
```sql
id                      SERIAL PRIMARY KEY
pair                    VARCHAR(50)
signal_type             VARCHAR(50)
confidence              DECIMAL(5,4)
timeframe               VARCHAR(10)
timestamp               TIMESTAMP
contributing_signals    INTEGER
weighted_score          DECIMAL(5,4)
sources                 JSONB
metadata                JSONB
created_at              TIMESTAMP DEFAULT NOW()
```

**trades**:
```sql
id                      SERIAL PRIMARY KEY
pair                    VARCHAR(50)
side                    VARCHAR(10)
entry_price             DECIMAL(20,8)
exit_price              DECIMAL(20,8)
amount                  DECIMAL(20,8)
profit_pct              DECIMAL(10,4)
consensus_signal_id     INTEGER REFERENCES consensus_signals(id)
freqtrade_instance      VARCHAR(50)
open_timestamp          TIMESTAMP
close_timestamp         TIMESTAMP
status                  VARCHAR(50)
metadata                JSONB
created_at              TIMESTAMP DEFAULT NOW()
```

### Redis Keys

**Consensus Storage**:
```
consensus:latest:{pair}:{timeframe}
  → JSON string of latest consensus
  → TTL: 300 seconds (5 minutes)
```

**Pub/Sub Channels**:
```
signal:{pair}:{timeframe}
  → Individual signal broadcasts

consensus:{pair}:{timeframe}
  → Consensus signal broadcasts
```

## Network Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                     Docker Network: swarm_network            │
│                                                              │
│  Service               Internal Port    External Port       │
│  ────────────────────────────────────────────────────────   │
│  redis                 6379             6379                │
│  postgres              5432             5432                │
│  signal_aggregator     8000             8000                │
│  freqtrade_aggressive  8080             8080                │
│  freqtrade_conservative 8081            8081                │
│  n8n                   5678             5678                │
│  prometheus            9090             9090                │
│  grafana               3000             3000                │
│  metrics_exporter      9091             9091                │
│                                                              │
│  All services communicate via service names                 │
│  (e.g., redis:6379, postgres:5432)                          │
└─────────────────────────────────────────────────────────────┘
```

## Security Considerations

### API Keys & Secrets
- Stored in `.env` file (never committed)
- Loaded as environment variables
- Separate secrets for each environment (dev/staging/prod)

### Exchange API Permissions
- **Required**: Trading, Read account data
- **Prohibited**: Withdrawals, Transfers
- IP whitelist recommended

### Network Security
- All services on isolated Docker network
- Expose only necessary ports
- Use firewall rules in production
- SSL/TLS for all external connections

### Database Security
- Strong passwords (generated)
- Connection pooling
- Prepared statements (SQL injection prevention)
- Regular backups

## Scalability

### Horizontal Scaling

**Add More Freqtrade Instances**:
```yaml
freqtrade_balanced:
  image: freqtradeorg/freqtrade:stable
  # ... configuration
```

**Run Multiple Aggregator Instances**:
```yaml
signal_aggregator_2:
  build: ./aggregator
  # Load balanced with nginx
```

### Vertical Scaling

**Redis**:
- Enable clustering
- Add read replicas
- Increase memory allocation

**PostgreSQL**:
- Add read replicas
- Enable connection pooling
- Partition large tables

**Freqtrade**:
- Increase CPU allocation
- More pairs per instance
- Faster timeframes

## Performance Optimization

### Signal Aggregator
- Async I/O for all operations
- Connection pooling (Redis, PostgreSQL)
- Batch processing for high volume
- In-memory signal buffering

### Freqtrade
- Minimal indicator calculation
- Redis caching for consensus
- Optimized database queries
- Efficient order placement

### Database
- Indexed columns (pair, timestamp, source)
- Partitioned tables for historical data
- Regular VACUUM and ANALYZE
- Materialized views for analytics

## Disaster Recovery

### Backup Strategy
- PostgreSQL: Daily full backup, hourly incremental
- Redis: AOF + RDB persistence
- Config files: Version controlled
- Logs: Retained 30 days

### Recovery Procedures
1. Stop all services
2. Restore PostgreSQL from backup
3. Restore Redis from RDB/AOF
4. Verify data integrity
5. Restart services
6. Monitor for issues

## Monitoring Metrics

### Key Performance Indicators

**Signal Quality**:
- Signals received per minute
- Signal rejection rate
- Average confidence level
- Consensus generation rate

**Trading Performance**:
- Win rate
- Average profit per trade
- Maximum drawdown
- Sharpe ratio

**System Health**:
- API response time
- Database query latency
- Redis queue depth
- Memory/CPU usage

## Future Enhancements

1. **Machine Learning**:
   - Optimize source weights automatically
   - Predict signal accuracy
   - Adaptive confidence thresholds

2. **Multi-Exchange**:
   - Arbitrage opportunities
   - Exchange-specific strategies
   - Unified order routing

3. **Advanced Analytics**:
   - Real-time P&L tracking
   - Strategy backtesting
   - Performance attribution

4. **Mobile App**:
   - iOS/Android monitoring
   - Push notifications
   - Emergency controls

5. **Strategy Marketplace**:
   - Share/sell strategies
   - Community rankings
   - Automated testing

---

This architecture provides a robust, scalable foundation for AI-driven trading with proper separation of concerns, fault tolerance, and observability.
