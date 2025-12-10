# Comprehensive Testing Plan - AI Swarm Trading Bot

**Project**: AI Swarm Trading Bot
**Version**: 1.0
**Date**: December 5, 2025
**Status**: Active - NFI Strategy Deployed in Paper Trading

---

## Table of Contents

1. [Testing Overview](#testing-overview)
2. [Phase 1: Unit Testing](#phase-1-unit-testing)
3. [Phase 2: Integration Testing](#phase-2-integration-testing)
4. [Phase 3: Functional Testing](#phase-3-functional-testing)
5. [Phase 4: User Acceptance Testing](#phase-4-user-acceptance-testing)
6. [Phase 5: System & Performance Testing](#phase-5-system--performance-testing)
7. [Phase 6: Security & Safety Testing](#phase-6-security--safety-testing)
8. [Test Execution Schedule](#test-execution-schedule)
9. [Success Criteria & Metrics](#success-criteria--metrics)
10. [Test Reporting & Documentation](#test-reporting--documentation)

---

## Testing Overview

### Purpose
Validate every component, integration, and workflow of the AI Swarm Trading Bot across all development phases, ensuring production readiness for both paper and live trading.

### Scope
- **Intelligence Layer**: AI Agents (Mock, Technical Analysis, Claude-based)
- **Aggregation Layer**: Signal processing, consensus generation, conflict detection
- **Execution Layer**: Freqtrade strategies (AISwarmStrategy, NFI X7)
- **Storage Layer**: PostgreSQL databases, Redis pub/sub
- **Monitoring Layer**: Prometheus metrics, Grafana dashboards, alerting
- **Communication Layer**: Telegram notifications, API servers
- **Infrastructure**: Docker services, networking, health checks

### Testing Levels
```
Level 1: Unit Tests          → Individual component validation
Level 2: Integration Tests   → Component interaction validation
Level 3: Functional Tests    → End-to-end workflow validation
Level 4: UAT                 → User-facing feature validation
Level 5: System Tests        → Performance, load, resilience
Level 6: Security Tests      → Safety protocols, risk controls
```

### Test Environment
- **Paper Trading**: Primary test environment (dry_run_wallet: $10,000)
- **Local Development**: Docker Compose stack on host machine
- **Data Sources**: Binance testnet + production public API
- **Monitoring**: Full Prometheus/Grafana stack active

---

## Phase 1: Unit Testing

### 1.1 AI Agent Components

#### 1.1.1 Mock Testing Agent (`agents/mock_testing_agent.py`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-MA-001 | Generate random signal with valid confidence (0.6-0.95) | Signal created with confidence in range | HIGH |
| UT-MA-002 | Validate signal type enum (long/short/neutral/close) | Only valid types accepted | HIGH |
| UT-MA-003 | Submit signal to aggregator endpoint | HTTP 200/201 response | HIGH |
| UT-MA-004 | Multi-agent mode creates 3+ unique signals | 3+ signals with different sources | MEDIUM |
| UT-MA-005 | Error handling for aggregator unavailable | Graceful failure with retry logic | MEDIUM |
| UT-MA-006 | Metadata includes all required fields | reasoning, timestamp, indicators present | LOW |

**Test Data**:
```python
# Valid signal
{
    "source": "mock_agent_1",
    "signal_type": "long",
    "pair": "BTC/USDT",
    "confidence": 0.75,
    "timeframe": "5m",
    "metadata": {"test": true},
    "reasoning": "Test signal"
}

# Invalid signal (confidence out of range)
{
    "confidence": 1.5  # Should fail validation
}
```

**Automation**: `tests/unit/test_mock_agent.py`

---

#### 1.1.2 Technical Analysis Agent (`agents/technical_analysis_agent.py`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-TA-001 | Fetch OHLCV data from Binance | Valid DataFrame with OHLCV columns | HIGH |
| UT-TA-002 | Calculate RSI indicator | RSI values between 0-100 | HIGH |
| UT-TA-003 | Calculate MACD indicator | MACD line, signal line, histogram present | HIGH |
| UT-TA-004 | Calculate Bollinger Bands | Upper, middle, lower bands calculated | HIGH |
| UT-TA-005 | Detect oversold condition (RSI < 30) | Signal type = 'long', confidence > 0.7 | HIGH |
| UT-TA-006 | Detect overbought condition (RSI > 70) | Signal type = 'short', confidence > 0.7 | HIGH |
| UT-TA-007 | MACD bullish crossover | Signal type = 'long', reasoning includes "MACD" | MEDIUM |
| UT-TA-008 | Volume validation (> 20 period average) | Volume confirmation included in metadata | MEDIUM |
| UT-TA-009 | Handle API rate limits | Exponential backoff retry logic | HIGH |
| UT-TA-010 | Handle missing/incomplete data | Skip pair or use cached data | MEDIUM |

**Test Data**:
- Historical OHLCV for BTC/USDT (30 days, 5m timeframe)
- Mocked Binance API responses
- Edge cases: gaps in data, extreme volatility

**Automation**: `tests/unit/test_technical_agent.py`

---

#### 1.1.3 Claude AI Agent Template (`agents/example_market_analysis_agent.py`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-CA-001 | Initialize with valid ANTHROPIC_API_KEY | Client created successfully | HIGH |
| UT-CA-002 | Initialize without API key | Graceful failure with clear error message | HIGH |
| UT-CA-003 | Generate market analysis prompt | Prompt includes price, indicators, context | MEDIUM |
| UT-CA-004 | Parse Claude response to signal structure | Valid signal JSON extracted | HIGH |
| UT-CA-005 | Handle Claude API errors (rate limit, timeout) | Retry with exponential backoff | HIGH |
| UT-CA-006 | Reasoning quality validation | Non-empty, coherent explanation | LOW |

**Test Data**:
- Mocked Claude API responses
- Various market conditions (bullish, bearish, neutral)
- Error scenarios (timeout, rate limit, invalid response)

**Automation**: `tests/unit/test_claude_agent.py`

---

### 1.2 Signal Aggregator Components

#### 1.2.1 Signal Reception & Validation (`aggregator/signal_aggregator.py`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-SA-001 | Receive signal with all required fields | Signal accepted, stored in DB | HIGH |
| UT-SA-002 | Reject signal with missing required field | HTTP 400 error, validation message | HIGH |
| UT-SA-003 | Reject signal with confidence out of range | HTTP 400 error, "confidence must be 0-1" | HIGH |
| UT-SA-004 | Reject signal with invalid signal_type | HTTP 400 error, "invalid signal_type" | HIGH |
| UT-SA-005 | Reject signal with unknown source | HTTP 400 error or auto-register source | MEDIUM |
| UT-SA-006 | Store signal metadata as JSONB | Metadata queryable in PostgreSQL | MEDIUM |
| UT-SA-007 | Add signal to in-memory buffer (pair:timeframe) | Buffer contains signal for consensus | HIGH |
| UT-SA-008 | Publish signal to Redis channel | Redis PUBLISH confirmed | HIGH |
| UT-SA-009 | Handle duplicate signals (same source, pair, time) | De-duplicate or update existing | MEDIUM |

**Test Data**:
```python
# Valid signals
valid_signal = {
    "source": "test_agent",
    "signal_type": "long",
    "pair": "BTC/USDT",
    "confidence": 0.8,
    "timeframe": "5m",
    "reasoning": "Test"
}

# Invalid signals
missing_field = {"source": "test", "pair": "BTC/USDT"}  # Missing signal_type
invalid_confidence = {**valid_signal, "confidence": 1.5}
invalid_type = {**valid_signal, "signal_type": "invalid"}
```

**Automation**: `tests/unit/test_signal_reception.py`

---

#### 1.2.2 Consensus Generation (`aggregator/signal_aggregator.py:200-370`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-CG-001 | Generate consensus with 2 agreeing signals | Consensus created, confidence averaged | HIGH |
| UT-CG-002 | Skip consensus with < 2 signals | No consensus generated | HIGH |
| UT-CG-003 | Skip consensus with expired signals (>15 min) | Expired signals excluded from consensus | HIGH |
| UT-CG-004 | Calculate weighted consensus (different weights) | Higher weight sources influence more | HIGH |
| UT-CG-005 | Detect conflict (>40% disagreement) | has_conflict=true, confidence reduced | HIGH |
| UT-CG-006 | Calculate quality score (diversity + agreement + perf) | Quality score 0.0-1.0 | HIGH |
| UT-CG-007 | Adaptive weight calculation (70% base + 30% perf) | Weights adjust based on success_rate | HIGH |
| UT-CG-008 | Consensus with mixed signal types (2 long, 1 short) | Majority type wins, conflict flagged | MEDIUM |
| UT-CG-009 | Store consensus in database | consensus_signals table updated | HIGH |
| UT-CG-010 | Publish consensus to Redis | PUBLISH to consensus:{pair}:{timeframe} | HIGH |

**Test Scenarios**:

```python
# Scenario 1: Perfect Agreement
signals = [
    {"source": "agent1", "type": "long", "conf": 0.8, "weight": 1.0},
    {"source": "agent2", "type": "long", "conf": 0.9, "weight": 1.1},
    {"source": "agent3", "type": "long", "conf": 0.85, "weight": 1.0}
]
# Expected: consensus=long, conf~0.85, quality>0.8, conflict=false

# Scenario 2: High Conflict
signals = [
    {"source": "agent1", "type": "long", "conf": 0.8, "weight": 1.0},
    {"source": "agent2", "type": "short", "conf": 0.9, "weight": 1.0}
]
# Expected: consensus=short (higher conf), conflict=true, quality<0.5

# Scenario 3: Adaptive Weight Impact
signals = [
    {"source": "good_agent", "type": "long", "conf": 0.7, "weight": 1.0, "success_rate": 0.8},
    {"source": "bad_agent", "type": "short", "conf": 0.9, "weight": 1.0, "success_rate": 0.3}
]
# Expected: good_agent weighted higher, consensus=long
```

**Automation**: `tests/unit/test_consensus_generation.py`

---

#### 1.2.3 Performance Tracking (`aggregator/signal_aggregator.py:512-589`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-PT-001 | Update performance with success=true | Success rate increases via EMA | HIGH |
| UT-PT-002 | Update performance with success=false | Success rate decreases via EMA | HIGH |
| UT-PT-003 | EMA calculation (alpha=0.2) | new_rate = 0.2*result + 0.8*old_rate | HIGH |
| UT-PT-004 | Store performance history in database | source_performance_history table updated | MEDIUM |
| UT-PT-005 | Retrieve source performance stats | Correct success_rate, total_signals returned | MEDIUM |
| UT-PT-006 | Handle performance update for non-existent consensus | Graceful error or skip | MEDIUM |
| UT-PT-007 | Performance affects next consensus weights | Adaptive weights reflect updated success_rate | HIGH |

**Test Data**:
```python
# Initial state
source = "test_agent"
initial_success_rate = 0.5
trade_results = [True, True, False, True, False]  # 60% success

# Expected after processing
# Result 1 (True): 0.2*1.0 + 0.8*0.5 = 0.6
# Result 2 (True): 0.2*1.0 + 0.8*0.6 = 0.68
# Result 3 (False): 0.2*0.0 + 0.8*0.68 = 0.544
# Result 4 (True): 0.2*1.0 + 0.8*0.544 = 0.6352
# Result 5 (False): 0.2*0.0 + 0.8*0.6352 = 0.50816
final_expected = 0.508
```

**Automation**: `tests/unit/test_performance_tracking.py`

---

### 1.3 Trading Strategy Components

#### 1.3.1 AISwarmStrategy - Signal Integration (`strategies/AISwarmStrategy.py`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-AS-001 | Fetch consensus from Redis | Signal object retrieved and parsed | HIGH |
| UT-AS-002 | Parse consensus metadata (quality, conflict) | quality_score and has_conflict extracted | HIGH |
| UT-AS-003 | Validate minimum confidence threshold (0.70) | Signals < 0.70 rejected | HIGH |
| UT-AS-004 | Validate minimum quality threshold (0.40) | Signals with quality < 0.40 rejected | HIGH |
| UT-AS-005 | Block entry when has_conflict=true | No entry signal generated | HIGH |
| UT-AS-006 | Market regime detection (ADX calculation) | Trending/ranging correctly identified | MEDIUM |
| UT-AS-007 | Volatility calculation (ATR percentile) | Volatility 0-100 range | MEDIUM |
| UT-AS-008 | Block entry when volatility > 50% | High volatility prevents entry | MEDIUM |
| UT-AS-009 | Volume validation (> 20 period average) | Low volume prevents entry | MEDIUM |
| UT-AS-010 | RSI range check (not overbought/oversold) | Extreme RSI prevents entry | MEDIUM |

**Test Data**:
```python
# Test consensus signals
high_quality_signal = {
    "signal_type": "long",
    "confidence": 0.85,
    "quality_score": 0.75,
    "has_conflict": False,
    "conflict_ratio": 0.1
}

low_quality_signal = {**high_quality_signal, "quality_score": 0.3}
conflict_signal = {**high_quality_signal, "has_conflict": True}
low_confidence_signal = {**high_quality_signal, "confidence": 0.65}
```

**Automation**: `tests/unit/test_aiswarm_strategy.py`

---

#### 1.3.2 AISwarmStrategy - Position Sizing (`strategies/AISwarmStrategy.py:333-389`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-PS-001 | Calculate confidence factor (conf=0.70) | Factor = 0.5 (minimum) | HIGH |
| UT-PS-002 | Calculate confidence factor (conf=1.0) | Factor = 1.0 (maximum) | HIGH |
| UT-PS-003 | Calculate quality factor (quality=0.5) | Factor = 0.5 (minimum) | HIGH |
| UT-PS-004 | Calculate quality factor (quality=1.0) | Factor = 1.0 (maximum) | HIGH |
| UT-PS-005 | Calculate conflict penalty (conflict_ratio=0) | Penalty = 1.0 (no penalty) | HIGH |
| UT-PS-006 | Calculate conflict penalty (conflict_ratio=1.0) | Penalty = 0.5 (max penalty) | HIGH |
| UT-PS-007 | Combined position sizing (perfect signal) | All factors = 1.0, full stake | HIGH |
| UT-PS-008 | Combined position sizing (poor signal) | Stake significantly reduced | HIGH |
| UT-PS-009 | Respect max stake amount from config | Never exceed configured maximum | HIGH |
| UT-PS-010 | Handle unlimited stake with tradable balance ratio | Stake = available_balance * ratio * factors | HIGH |

**Test Calculations**:
```python
# Test Case 1: Perfect Signal
confidence = 1.0  → conf_factor = 1.0
quality = 1.0     → quality_factor = 1.0
conflict = 0.0    → conflict_penalty = 1.0
volatility = 0.3  → vol_factor = 0.85
proposed_stake = $1000
final_stake = 1000 * 1.0 * 1.0 * 1.0 * 0.85 = $850

# Test Case 2: Poor Signal
confidence = 0.70  → conf_factor = 0.5
quality = 0.40     → quality_factor = 0.5
conflict = 0.4     → conflict_penalty = 0.8
proposed_stake = $1000
final_stake = 1000 * 0.5 * 0.5 * 0.8 * 0.85 = $170
```

**Automation**: `tests/unit/test_position_sizing.py`

---

#### 1.3.3 AISwarmStrategy - Leverage Calculation (`strategies/AISwarmStrategy.py:479-528`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-LC-001 | Force 1x leverage when has_conflict=true | leverage = 1.0 | HIGH |
| UT-LC-002 | Calculate base leverage (conf=0.70) | base_leverage = 1.0 | HIGH |
| UT-LC-003 | Calculate base leverage (conf=1.0) | base_leverage = 2.5 | HIGH |
| UT-LC-004 | Calculate quality bonus (quality=0.5) | bonus = 0.0 | MEDIUM |
| UT-LC-005 | Calculate quality bonus (quality=1.0) | bonus = 0.5 | MEDIUM |
| UT-LC-006 | Maximum leverage cap at 3.0x | Never exceed 3.0x | HIGH |
| UT-LC-007 | Perfect signal leverage | conf=1.0, quality=1.0 → 3.0x | HIGH |
| UT-LC-008 | Minimum signal leverage | conf=0.70, quality=0.5 → 1.0x | HIGH |

**Test Calculations**:
```python
# Test Case 1: Perfect Signal
confidence = 1.0, quality = 1.0, conflict = False
base = 1.0 + (1.0 - 0.7) / 0.3 * 1.5 = 2.5
bonus = (1.0 - 0.5) * 1.0 = 0.5
leverage = min(2.5 + 0.5, 3.0) = 3.0x

# Test Case 2: Conflict Signal
confidence = 0.9, quality = 0.8, conflict = True
leverage = 1.0x (forced)

# Test Case 3: Minimum Signal
confidence = 0.70, quality = 0.5, conflict = False
base = 1.0 + 0 = 1.0
bonus = 0.0
leverage = 1.0x
```

**Automation**: `tests/unit/test_leverage_calculation.py`

---

#### 1.3.4 NostalgiaForInfinityX7 Strategy (`strategies/NostalgiaForInfinityX7.py`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-NFI-001 | Load strategy without errors | Strategy initialized successfully | HIGH |
| UT-NFI-002 | Validate 800 startup candles requirement | Sufficient data loaded | HIGH |
| UT-NFI-003 | Populate indicators (all required indicators) | DataFrame contains all indicator columns | HIGH |
| UT-NFI-004 | Entry signal generation (various conditions) | Valid entry signals on appropriate conditions | MEDIUM |
| UT-NFI-005 | Exit signal generation | Exit signals generated correctly | MEDIUM |
| UT-NFI-006 | Position adjustment logic | DCA/pyramid positions work | LOW |
| UT-NFI-007 | Handle missing data gracefully | No crashes on data gaps | MEDIUM |

**Note**: NFI X7 is a complex 2.9MB strategy with extensive logic. Full unit testing requires deep analysis of all entry/exit conditions.

**Automation**: `tests/unit/test_nfi_strategy.py` (basic validation only)

---

### 1.4 Database Components

#### 1.4.1 PostgreSQL Schema & Operations

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-DB-001 | Create signal record | Record inserted with auto-generated ID | HIGH |
| UT-DB-002 | Create consensus record | Record with JSONB metadata stored | HIGH |
| UT-DB-003 | Create trade record | Trade linked to consensus_signal_id | HIGH |
| UT-DB-004 | Create source performance history | Performance record timestamped | HIGH |
| UT-DB-005 | Query signals by pair and timeframe | Correct filtering | MEDIUM |
| UT-DB-006 | Query signals with timestamp range | Correct date filtering | MEDIUM |
| UT-DB-007 | Query source performance analytics | Aggregate stats calculated correctly | MEDIUM |
| UT-DB-008 | JSONB metadata query (metadata->>'key') | JSON path queries work | MEDIUM |
| UT-DB-009 | Index performance on large datasets | Queries use indexes efficiently | LOW |
| UT-DB-010 | Handle constraint violations (duplicate IDs) | Proper error handling | MEDIUM |

**Test Data**:
- Insert 1000 signals across 10 pairs
- Insert 100 consensus records
- Insert 50 trades with various outcomes
- Query performance on large datasets

**Automation**: `tests/unit/test_database.py`

---

#### 1.4.2 Redis Pub/Sub Operations

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-RD-001 | PUBLISH signal to channel | Message published, subscribers notified | HIGH |
| UT-RD-002 | SUBSCRIBE to signal channel | Messages received in real-time | HIGH |
| UT-RD-003 | PUBLISH consensus to channel | Consensus message delivered | HIGH |
| UT-RD-004 | Multiple subscribers receive same message | All subscribers get message | MEDIUM |
| UT-RD-005 | Handle connection loss and reconnect | Auto-reconnect logic works | HIGH |
| UT-RD-006 | Message serialization/deserialization | JSON properly encoded/decoded | MEDIUM |
| UT-RD-007 | Channel naming convention | consensus:{pair}:{timeframe} format | LOW |

**Automation**: `tests/unit/test_redis.py`

---

### 1.5 API Components

#### 1.5.1 Signal Aggregator API (`aggregator/api.py`)

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| UT-API-001 | POST /signal with valid payload | HTTP 200/201, signal accepted | HIGH |
| UT-API-002 | POST /signal with invalid payload | HTTP 400, validation error | HIGH |
| UT-API-003 | GET /consensus/{pair}/{timeframe} | Latest consensus returned | HIGH |
| UT-API-004 | GET /consensus when none exists | HTTP 404 or empty response | MEDIUM |
| UT-API-005 | POST /performance/{consensus_id}?success=true | Performance updated | HIGH |
| UT-API-006 | GET /stats | Statistics JSON returned | MEDIUM |
| UT-API-007 | GET /health | Health check returns OK | HIGH |
| UT-API-008 | GET /docs | Swagger UI loads | LOW |
| UT-API-009 | CORS headers configured correctly | Cross-origin requests allowed | MEDIUM |
| UT-API-010 | Rate limiting (if implemented) | Too many requests returns 429 | LOW |

**Automation**: `tests/unit/test_api.py` (using FastAPI TestClient)

---

## Phase 2: Integration Testing

### 2.1 Agent → Aggregator Integration

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| IT-AA-001 | Mock agent submits signal → stored in DB | Signal in PostgreSQL signals table | HIGH |
| IT-AA-002 | Technical agent submits signal → Redis publish | PUBLISH event confirmed | HIGH |
| IT-AA-003 | Multiple agents submit signals → consensus generated | Consensus record created within 30s | HIGH |
| IT-AA-004 | Agent submits invalid signal → rejected | HTTP 400, signal not stored | MEDIUM |
| IT-AA-005 | Agent continues after aggregator restart | Signals queued and submitted when available | MEDIUM |

**Test Scenario**:
```
1. Start aggregator service
2. Start 3 mock agents with conflicting signals
3. Verify all 3 signals received and stored
4. Wait 30 seconds for consensus generation
5. Verify consensus created with conflict flag
6. Check Redis PUBLISH events
```

**Automation**: `tests/integration/test_agent_aggregator.py`

---

### 2.2 Aggregator → Strategy Integration

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| IT-AS-001 | Consensus published → strategy receives via Redis | Strategy logs "Received consensus" | HIGH |
| IT-AS-002 | High-quality consensus → entry signal generated | populate_entry_trend sets buy=1 | HIGH |
| IT-AS-003 | Low-quality consensus → entry signal blocked | buy column remains 0 | HIGH |
| IT-AS-004 | Conflict consensus → entry signal blocked | buy=0 despite high confidence | HIGH |
| IT-AS-005 | Exit consensus → exit signal generated | sell=1 for open positions | MEDIUM |
| IT-AS-006 | Multiple pairs → correct consensus routing | Each pair gets its own consensus | HIGH |

**Test Scenario**:
```
1. Start Redis, PostgreSQL, aggregator
2. Start Freqtrade with AISwarmStrategy in dry-run
3. Submit 3 high-quality long signals for BTC/USDT
4. Wait for consensus generation
5. Check strategy logs for "Entry conditions met"
6. Verify entry signal in strategy dataframe
```

**Automation**: `tests/integration/test_aggregator_strategy.py`

---

### 2.3 Strategy → Exchange Integration

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| IT-SE-001 | Entry signal → order placed on exchange (dry-run) | Virtual order created | HIGH |
| IT-SE-002 | Exit signal → position closed | Virtual position closed | HIGH |
| IT-SE-003 | Stop loss triggered → emergency exit | Position closed at stop loss | HIGH |
| IT-SE-004 | Trailing stop adjusts with profit | Stop price moves up | MEDIUM |
| IT-SE-005 | Max trade duration timeout → force exit | Position closed after 240 minutes | MEDIUM |
| IT-SE-006 | Insufficient balance → order rejected | Error logged, no trade opened | MEDIUM |
| IT-SE-007 | Exchange API error → retry logic | Order retried with exponential backoff | HIGH |

**Test Scenario**:
```
1. Start Freqtrade in dry-run mode
2. Submit high-quality long consensus
3. Wait for order placement
4. Verify trade in database
5. Submit exit consensus
6. Verify trade closed
```

**Automation**: `tests/integration/test_strategy_exchange.py`

---

### 2.4 Database → Monitoring Integration

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| IT-DM-001 | New signal stored → metrics updated | prometheus_signals_total increments | HIGH |
| IT-DM-002 | New consensus → metrics updated | prometheus_consensus_total increments | HIGH |
| IT-DM-003 | Trade closed → profit metrics updated | prometheus_trades_profit_total updated | HIGH |
| IT-DM-004 | Source performance updated → metrics reflect | prometheus_source_success_rate updated | MEDIUM |
| IT-DM-005 | Metrics exporter queries DB → data retrieved | Metrics contain accurate counts | HIGH |

**Test Scenario**:
```
1. Start PostgreSQL, Redis, metrics_exporter, Prometheus
2. Submit 10 signals
3. Query Prometheus for signals_total metric
4. Verify count = 10
5. Generate consensus
6. Verify consensus_total = 1
```

**Automation**: `tests/integration/test_database_monitoring.py`

---

### 2.5 Telegram Integration

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| IT-TG-001 | Trade entry → Telegram notification sent | Message received in chat | HIGH |
| IT-TG-002 | Trade exit → exit notification sent | Exit message with P&L | HIGH |
| IT-TG-003 | Conflict detected → alert sent | Conflict warning message | MEDIUM |
| IT-TG-004 | System startup → startup message | "Bot started" message | LOW |
| IT-TG-005 | /status command → bot responds | Status message with open trades | MEDIUM |
| IT-TG-006 | /performance command → stats sent | Performance summary | LOW |
| IT-TG-007 | Message formatting (HTML/Markdown) | Messages properly formatted | LOW |

**Test Results** (from previous testing):
- ✅ UT-TG-001: Bot token validation - PASSED
- ✅ UT-TG-002: Test message delivery - PASSED
- ✅ UT-TG-003: Entry notification - PASSED
- ✅ UT-TG-004: Exit notification - PASSED
- ✅ UT-TG-005: Conflict alert - PASSED
- ✅ UT-TG-006: Performance summary - PASSED
- ✅ UT-TG-007: System alert - PASSED

**Status**: FULLY TESTED AND VALIDATED

**Automation**: `tests/integration/test_telegram.py` (already exists: `test_telegram_trading_signals.py`)

---

### 2.6 End-to-End Signal Flow

**Test Cases**:

| Test ID | Test Case | Expected Result | Priority |
|---------|-----------|----------------|----------|
| IT-E2E-001 | Complete flow: Agent → Aggregator → Strategy → Trade | Trade executed successfully | HIGH |
| IT-E2E-002 | Performance feedback loop completes | Source weights updated after trade | HIGH |
| IT-E2E-003 | Multi-pair concurrent trading | Multiple pairs trade independently | HIGH |
| IT-E2E-004 | Conflict resolution prevents bad trades | Conflicting signals blocked | HIGH |
| IT-E2E-005 | Quality filtering prevents low-quality trades | Low quality signals ignored | HIGH |

**Test Scenario (E2E-001)**:
```
1. Start all services (docker-compose up -d)
2. Start 3 mock agents (agent1=long 0.8, agent2=long 0.9, agent3=long 0.75)
3. Verify signals received in aggregator (check logs)
4. Wait 30s for consensus generation
5. Verify consensus created (GET /consensus/BTC-USDT/5m)
6. Verify strategy receives consensus (check Freqtrade logs)
7. Verify entry signal generated (check strategy dataframe)
8. Verify order placed (check Freqtrade trades)
9. Submit exit signals
10. Verify trade closed
11. Submit performance feedback (POST /performance/{id}?success=true)
12. Verify source weights updated (GET /stats)
```

**Duration**: 5-10 minutes per test
**Automation**: `tests/integration/test_end_to_end.py`

---

## Phase 3: Functional Testing

### 3.1 Trading Workflows

#### 3.1.1 Long Entry Workflow

**Test ID**: FT-LE-001
**Description**: Complete long position entry and exit

**Steps**:
1. Submit 3 long signals (BTC/USDT, confidence 0.75-0.85, quality 0.7)
2. Wait for consensus generation (≤30s)
3. Verify consensus: type=long, confidence>0.70, quality>0.40, conflict=false
4. Verify strategy entry conditions met (volume, RSI, volatility OK)
5. Verify order placed (dry-run mode)
6. Verify position recorded in database
7. Verify Telegram notification sent
8. Monitor position for 10 minutes
9. Submit exit signals
10. Verify position closed
11. Verify P&L calculated
12. Verify Telegram exit notification

**Expected Results**:
- Position opened within 60 seconds of consensus
- All safety checks passed (quality, conflict, volatility, volume, RSI)
- Stake amount correctly calculated (with all factors)
- Leverage between 1.0x and 3.0x based on signal quality
- Position closed on exit consensus
- P&L tracked in database and Grafana

**Priority**: HIGH
**Automation**: `tests/functional/test_long_entry.py`

---

#### 3.1.2 Short Entry Workflow

**Test ID**: FT-SE-001
**Description**: Complete short position entry and exit

**Steps**:
1. Submit 3 short signals (ETH/USDT, confidence 0.75-0.85, quality 0.7)
2. Follow same steps as FT-LE-001 but for short position
3. Verify short-specific logic (reverse RSI thresholds if applicable)

**Expected Results**:
- Short position opened correctly
- Profit calculated correctly for short trades

**Priority**: HIGH
**Automation**: `tests/functional/test_short_entry.py`

---

#### 3.1.3 Conflict Detection Workflow

**Test ID**: FT-CD-001
**Description**: Verify conflicting signals prevent entry

**Steps**:
1. Submit 2 long signals (BTC/USDT, confidence 0.8)
2. Submit 2 short signals (BTC/USDT, confidence 0.8)
3. Wait for consensus generation
4. Verify consensus created with has_conflict=true
5. Verify strategy BLOCKS entry despite adequate confidence
6. Verify no order placed
7. Verify conflict alert sent to Telegram

**Expected Results**:
- Consensus generated with conflict_ratio = 0.5 (50%)
- has_conflict flag set to true
- Strategy does not open position
- Telegram alert: "⚠️ CONFLICT DETECTED"
- No trade recorded in database

**Priority**: HIGH
**Automation**: `tests/functional/test_conflict_detection.py`

---

#### 3.1.4 Quality Filtering Workflow

**Test ID**: FT-QF-001
**Description**: Verify low-quality signals are rejected

**Steps**:
1. Submit 2 signals (BTC/USDT, confidence 0.75) from same source (low diversity)
2. Wait for consensus generation
3. Verify consensus created but quality_score < 0.4
4. Verify strategy BLOCKS entry due to low quality
5. Verify no order placed

**Expected Results**:
- Consensus generated with quality < 0.4 (low diversity, same source)
- Strategy entry conditions NOT met (quality check fails)
- No trade opened
- Logs show "Quality score too low"

**Priority**: HIGH
**Automation**: `tests/functional/test_quality_filtering.py`

---

#### 3.1.5 Multi-Pair Trading

**Test ID**: FT-MP-001
**Description**: Verify independent trading across multiple pairs

**Steps**:
1. Submit signals for 5 pairs simultaneously:
   - BTC/USDT: 3 long signals (high quality)
   - ETH/USDT: 3 short signals (high quality)
   - SOL/USDT: 2 long + 2 short (conflict)
   - BNB/USDT: 2 long signals (low quality)
   - XRP/USDT: 3 long signals (high quality)
2. Wait for consensus generation for all pairs
3. Verify independent consensus for each pair
4. Verify correct entry decisions:
   - BTC: Enter long ✅
   - ETH: Enter short ✅
   - SOL: Block (conflict) ❌
   - BNB: Block (low quality) ❌
   - XRP: Enter long ✅
5. Verify max_open_trades respected (should open 3 trades max if limited)
6. Verify correct pair routing (no cross-contamination)

**Expected Results**:
- 5 independent consensus generated
- 3 trades opened (BTC long, ETH short, XRP long)
- 2 trades blocked (SOL conflict, BNB low quality)
- Each pair's signals isolated from others
- Max open trades setting respected

**Priority**: HIGH
**Automation**: `tests/functional/test_multi_pair.py`

---

#### 3.1.6 Stop Loss & Risk Management

**Test ID**: FT-SL-001
**Description**: Verify stop loss triggers correctly

**Steps**:
1. Open long position on BTC/USDT (dry-run)
2. Simulate price drop to trigger -3% stop loss
3. Verify position closed automatically
4. Verify loss recorded correctly
5. Verify Telegram notification sent

**Expected Results**:
- Stop loss triggered at -3%
- Position closed immediately
- Loss calculated: -3% of stake
- Telegram: "🛑 STOP LOSS - BTC/USDT -3.00%"
- Performance feedback sent to aggregator (success=false)

**Priority**: HIGH
**Automation**: `tests/functional/test_stop_loss.py` (requires price simulation)

---

#### 3.1.7 Trailing Stop Profit Protection

**Test ID**: FT-TS-001
**Description**: Verify trailing stop follows profit

**Steps**:
1. Open long position on ETH/USDT
2. Simulate price increase to +5% profit
3. Verify trailing stop activated (1% offset)
4. Simulate price retracement to +3.5%
5. Verify trailing stop triggered
6. Verify profit locked in at ~3.5%

**Expected Results**:
- Trailing stop activates at +1% profit
- Stop price adjusts as profit increases
- Position closed when price retraces 1% from peak
- Profit preserved: ~3.5% (not full 5%)

**Priority**: MEDIUM
**Automation**: `tests/functional/test_trailing_stop.py` (requires price simulation)

---

#### 3.1.8 Max Trade Duration Timeout

**Test ID**: FT-TD-001
**Description**: Verify trades close after 240 minutes

**Steps**:
1. Open position on SOL/USDT
2. Simulate time passage (240 minutes)
3. Verify position forcibly closed
4. Verify Telegram notification

**Expected Results**:
- Position auto-closed at 240 minutes
- P&L calculated at exit
- Telegram: "⏱️ MAX DURATION - SOL/USDT closed after 4h"

**Priority**: MEDIUM
**Automation**: `tests/functional/test_max_duration.py` (requires time simulation)

---

### 3.2 Adaptive Learning

#### 3.2.1 Performance Feedback Loop

**Test ID**: FT-PF-001
**Description**: Verify source weights adapt based on performance

**Initial State**:
```
agent1: base_weight=1.0, success_rate=0.5
agent2: base_weight=1.1, success_rate=0.5
```

**Steps**:
1. Submit signals from both agents (long BTC/USDT)
2. Generate consensus
3. Execute trade
4. Simulate trade success (+3% profit)
5. Submit performance feedback: `POST /performance/{consensus_id}?success=true`
6. Retrieve updated stats: `GET /stats`
7. Verify success_rate increased for both agents (EMA formula)
8. Repeat with trade failure for agent1 only
9. Verify agent1 success_rate decreased, agent2 unchanged

**Expected Results**:
```
After successful trade:
agent1: success_rate = 0.2*1.0 + 0.8*0.5 = 0.6
agent2: success_rate = 0.2*1.0 + 0.8*0.5 = 0.6

After agent1 failure:
agent1: success_rate = 0.2*0.0 + 0.8*0.6 = 0.48
agent2: success_rate = 0.6 (unchanged)

Next consensus weights:
agent1: 0.7*1.0 + 0.3*0.48*2 = 0.988
agent2: 0.7*1.1 + 0.3*0.6*2 = 1.13

agent2 now has higher influence
```

**Priority**: HIGH
**Automation**: `tests/functional/test_adaptive_learning.py`

---

#### 3.2.2 Source Degradation Handling

**Test ID**: FT-SD-001
**Description**: Verify poorly performing sources lose influence

**Steps**:
1. Initialize agent with success_rate=0.8 (good)
2. Process 10 consecutive failed trades from this agent
3. Track success_rate degradation via EMA
4. Verify agent's influence in consensus decreases
5. Verify consensus quality decreases when this agent contributes

**Expected Degradation**:
```
Start: 0.8
After 5 failures: ~0.4
After 10 failures: ~0.16
```

**Expected Behavior**:
- Agent's adaptive weight drops significantly
- Consensus relies less on this agent's signals
- Overall consensus confidence may decrease

**Priority**: MEDIUM
**Automation**: `tests/functional/test_source_degradation.py`

---

### 3.3 NFI Strategy Specific Tests

#### 3.3.1 NFI Strategy Basic Operation

**Test ID**: FT-NFI-001
**Description**: Verify NFI X7 strategy operates in paper trading

**Steps**:
1. Start Freqtrade with NFI config (freqtrade_nfi.json)
2. Verify 47 pairs loaded
3. Monitor for 30 minutes
4. Verify strategy indicators calculated
5. Verify trades executed (or reasons why not)
6. Check Telegram notifications

**Expected Results**:
- Bot starts successfully
- "Using resolved strategy NostalgiaForInfinityX7"
- "Telegram is enabled"
- "Whitelist with 47 pairs"
- Trades may or may not execute (depends on market conditions)
- No errors or crashes

**Priority**: HIGH
**Status**: CURRENTLY RUNNING (deployed Dec 5, 2025)
**Automation**: Manual monitoring + `tests/functional/test_nfi_operation.py`

---

#### 3.3.2 NFI Multi-Pair Performance

**Test ID**: FT-NFI-002
**Description**: Monitor NFI performance across 47 pairs over 24-48 hours

**Metrics to Track**:
- Total trades executed
- Win rate
- Average profit per trade
- Max drawdown
- Pairs that traded most frequently
- Pairs that never traded (and why)

**Expected Results**:
- Win rate > 50%
- Positive total P&L (in favorable market conditions)
- No single pair dominates (diversified trading)
- Reasonable trade frequency (not too aggressive)

**Priority**: HIGH
**Duration**: 24-48 hours
**Automation**: `tests/functional/test_nfi_performance.py` + Grafana monitoring

---

## Phase 4: User Acceptance Testing

### 4.1 Dashboard & Monitoring

#### 4.1.1 Grafana Dashboards

**Test ID**: UAT-GD-001
**Description**: Verify Grafana dashboards display correct data

**Dashboard 1: Swarm Overview** (`swarm_overview.json`)

**Test Steps**:
1. Access Grafana: http://localhost:3000
2. Login (admin / GrafanaAdmin2024!Secure)
3. Open "Swarm Overview" dashboard
4. Verify panels:
   - Total Signals Received (last 24h)
   - Consensus Generated (last 24h)
   - Average Quality Score
   - Conflict Ratio
   - Source Performance (by agent)
   - Signal Timeline (line chart)
   - Consensus Timeline
5. Submit test signals and verify dashboard updates in real-time

**Expected Results**:
- All panels load without errors
- Data updates within 15 seconds of new signals
- Charts render correctly
- Metrics match database counts

**Priority**: HIGH

---

**Dashboard 2: Trading Performance** (`trading_performance.json`)

**Test Steps**:
1. Open "Trading Performance" dashboard
2. Verify panels:
   - Total Trades
   - Win Rate
   - Total Profit/Loss
   - Current Drawdown
   - Open Positions
   - Trade History Table
   - Profit by Pair (bar chart)
   - Leverage Usage (gauge)
3. Execute test trade and verify dashboard updates

**Expected Results**:
- Real-time trade updates
- Accurate P&L calculations
- Drawdown tracking works
- Leverage gauge shows correct values (1.0x - 3.0x)

**Priority**: HIGH

---

#### 4.1.2 Prometheus Metrics

**Test ID**: UAT-PM-001
**Description**: Verify Prometheus metrics are collected

**Test Steps**:
1. Access Prometheus: http://localhost:9090
2. Query key metrics:
   - `swarm_signals_total` - Total signals by source
   - `swarm_consensus_total` - Total consensus generated
   - `swarm_consensus_quality` - Average quality score
   - `swarm_consensus_conflict_ratio` - Conflict percentage
   - `swarm_trades_total` - Total trades by pair
   - `swarm_trades_profit_total` - Cumulative profit
   - `swarm_source_success_rate` - Success rate by source
3. Verify metrics have recent timestamps (< 60s)
4. Verify metric labels (pair, source, signal_type)

**Expected Results**:
- All metrics queryable
- Data within last minute
- Correct labels and values
- No stale metrics

**Priority**: MEDIUM

---

### 4.2 Telegram Interface

#### 4.2.1 Telegram Commands

**Test ID**: UAT-TC-001
**Description**: Verify all Telegram commands work

**Commands to Test**:
```
/start - Bot introduction
/help - Command list
/status - Current bot status and open trades
/performance - Trading performance summary
/balance - Account balance
/daily - Daily profit summary
/trades - Recent trades list
/profit - Profit statistics
/stats - Signal aggregator statistics
/stop - Stop trading
/start - Resume trading
/forceexit <trade_id> - Force exit a specific trade
```

**Expected Results**:
- All commands respond within 3 seconds
- Responses are formatted correctly (HTML/Markdown)
- Data is accurate and up-to-date
- Error messages are clear and helpful

**Priority**: HIGH
**Status**: Partially tested (notifications verified, commands not yet tested)

---

#### 4.2.2 Notification Preferences

**Test ID**: UAT-NP-001
**Description**: Verify notification settings are respected

**Test Steps**:
1. Check current notification settings in config
2. Verify each notification type:
   - ✅ Entry notifications (enabled)
   - ✅ Exit notifications (enabled)
   - ✅ ROI exit (enabled)
   - ✅ Stop loss (enabled)
   - ✅ Trailing stop (enabled)
   - ✅ Custom exit (enabled)
   - ✅ Entry/exit cancellations (enabled)
   - ✅ Status updates (enabled)
   - ✅ Warnings (enabled)
   - ✅ Startup message (enabled)
3. Execute trades and verify notifications received
4. Disable specific notifications and verify they stop

**Expected Results**:
- Only enabled notifications are sent
- All enabled notifications are received
- No spam or duplicate notifications

**Priority**: MEDIUM
**Status**: Notifications TESTED (all types working)

---

### 4.3 FreqUI Web Interface

**Test ID**: UAT-FU-001
**Description**: Verify FreqUI web interface works (if enabled)

**Note**: Current NFI deployment does not expose FreqUI externally. This test applies if FreqUI is enabled in future.

**Test Steps** (if enabled):
1. Access FreqUI: http://localhost:3456 (or configured port)
2. Login with credentials
3. Verify dashboard displays:
   - Open trades
   - Closed trades
   - Performance chart
   - Pair performance
4. Test controls:
   - Force exit trade
   - Force entry (if enabled)
   - Reload configuration
   - Stop bot
5. Verify all controls work

**Priority**: LOW (not currently enabled for NFI deployment)

---

### 4.4 Configuration Management

#### 4.4.1 Strategy Configuration Updates

**Test ID**: UAT-SC-001
**Description**: Verify configuration changes apply correctly

**Test Steps**:
1. Stop Freqtrade
2. Modify `config/freqtrade_nfi.json`:
   - Change `max_open_trades` from 10 to 5
   - Change `tradable_balance_ratio` from 0.99 to 0.95
3. Restart Freqtrade
4. Verify new settings applied (check logs)
5. Verify max trades respected (try to open 6 trades)
6. Revert changes
7. Restart and verify original settings restored

**Expected Results**:
- Configuration reload successful
- New limits enforced immediately
- No trades lost or corrupted during reload
- Logs show "Config reloaded"

**Priority**: MEDIUM

---

#### 4.4.2 Pair List Management

**Test ID**: UAT-PL-001
**Description**: Verify pair list can be modified

**Test Steps**:
1. Note current pair count (47)
2. Stop Freqtrade
3. Modify `config/freqtrade_nfi.json`:
   - Remove 5 pairs from pair_whitelist
   - Add 3 new pairs
4. Restart Freqtrade
5. Verify new pair count (45)
6. Verify removed pairs not traded
7. Verify new pairs are monitored

**Expected Results**:
- Pair list updated: 47 → 45
- Removed pairs excluded
- New pairs included
- No errors during reload

**Priority**: MEDIUM

---

### 4.5 Operational Workflows

#### 4.5.1 System Startup Procedure

**Test ID**: UAT-SS-001
**Description**: Verify full system startup from cold state

**Procedure**:
```bash
# 1. Stop all services
docker-compose down

# 2. Start services in order
docker-compose up -d postgres redis
# Wait for health checks (30s)

docker-compose up -d signal_aggregator
# Wait for startup (10s)

docker-compose up -d prometheus grafana metrics_exporter
# Wait for startup (15s)

docker-compose up -d freqtrade
# Wait for strategy load (30s)

# 3. Verify all services healthy
./check_system.sh

# 4. Start agents
cd agents
python3 mock_testing_agent.py multi &
python3 technical_analysis_agent.py &
cd ..

# 5. Verify signal flow
curl http://localhost:8000/stats
```

**Expected Results**:
- All services start without errors
- Health checks pass
- Agents connect and submit signals
- Freqtrade loads strategy and starts trading
- Telegram startup notification received
- Total startup time < 2 minutes

**Priority**: HIGH

---

#### 4.5.2 Graceful Shutdown Procedure

**Test ID**: UAT-SD-001
**Description**: Verify graceful shutdown preserves data

**Procedure**:
```bash
# 1. Note current state
# - Open trades count
# - Signal buffer size
# - Consensus count

# 2. Stop agents gracefully
pkill -SIGTERM -f "python3.*agent.py"

# 3. Stop Freqtrade (closes open positions in live mode)
docker-compose stop freqtrade

# 4. Stop aggregator
docker-compose stop signal_aggregator

# 5. Stop monitoring
docker-compose stop prometheus grafana metrics_exporter

# 6. Stop infrastructure
docker-compose stop redis postgres

# 7. Verify data persisted
docker-compose up -d postgres
# Query database for trade history, signals, consensus

# 8. Full restart
docker-compose up -d

# 9. Verify state restored
# - Historical data intact
# - No data loss
# - Services resume normally
```

**Expected Results**:
- No data loss during shutdown
- All trades recorded in database
- Configuration preserved
- Metrics history retained
- Restart successful

**Priority**: HIGH

---

#### 4.5.3 Service Failure Recovery

**Test ID**: UAT-FR-001
**Description**: Verify system handles individual service failures

**Test Scenarios**:

**Scenario A: Redis Crash**
```bash
# 1. Kill Redis
docker-compose stop redis

# 2. Observe behavior
# - Aggregator logs connection errors
# - Freqtrade logs signal retrieval errors
# - System continues (degraded mode)

# 3. Restart Redis
docker-compose up -d redis

# 4. Verify recovery
# - Aggregator reconnects
# - Signal flow resumes
# - No data loss
```

**Scenario B: PostgreSQL Crash**
```bash
# 1. Kill PostgreSQL
docker-compose stop postgres

# 2. Observe behavior
# - Aggregator logs DB connection errors
# - Signals queued in memory (if implemented)
# - System continues (degraded mode)

# 3. Restart PostgreSQL
docker-compose up -d postgres

# 4. Verify recovery
# - Aggregator reconnects
# - Queued signals written
# - Data consistency maintained
```

**Scenario C: Aggregator Crash**
```bash
# 1. Kill aggregator
docker-compose stop signal_aggregator

# 2. Observe behavior
# - Agents log HTTP errors (retries)
# - Freqtrade uses last known consensus
# - No new consensus generated

# 3. Restart aggregator
docker-compose up -d signal_aggregator

# 4. Verify recovery
# - Agents reconnect
# - Signal flow resumes
# - Consensus generation resumes
```

**Expected Results**:
- System degrades gracefully (no crashes)
- Auto-recovery on service restart
- No permanent data loss
- Alerts fired (if configured)

**Priority**: HIGH

---

## Phase 5: System & Performance Testing

### 5.1 Load Testing

#### 5.1.1 High Signal Volume

**Test ID**: ST-HSV-001
**Description**: Test aggregator under high signal load

**Test Scenario**:
```python
# Load test parameters
num_agents = 20
signals_per_second = 10
duration_minutes = 30
total_signals = 20 * 10 * 60 * 30 = 360,000 signals
```

**Test Steps**:
1. Start 20 mock agents (10 long bias, 10 short bias)
2. Each agent submits 10 signals/second for 30 minutes
3. Monitor system metrics:
   - CPU usage
   - Memory usage
   - Database connections
   - Redis memory
   - API response times
   - Signal processing lag
4. Verify all signals processed
5. Verify consensus generation continues
6. Check for errors or dropped signals

**Expected Results**:
- All 360k signals received and stored
- API response time < 100ms (p95)
- Database write time < 50ms (p95)
- Consensus generation continues without delay
- No memory leaks
- CPU usage < 70%
- No errors or timeouts

**Priority**: MEDIUM
**Automation**: `tests/performance/test_high_signal_volume.py`

---

#### 5.1.2 Many Concurrent Trades

**Test ID**: ST-MCT-001
**Description**: Test Freqtrade with maximum concurrent trades

**Test Scenario**:
- max_open_trades = 10
- 50 pairs active
- High signal frequency → many entry opportunities

**Test Steps**:
1. Configure max_open_trades = 10
2. Submit high-quality signals for 15+ pairs simultaneously
3. Verify max 10 trades open at once
4. Monitor performance with 10 open trades
5. Verify trade management (exits, stop losses) works correctly
6. Check for race conditions or deadlocks

**Expected Results**:
- Max 10 trades respected
- Trade selection logic works (best opportunities)
- No race conditions
- All open trades managed correctly
- Performance remains acceptable

**Priority**: MEDIUM
**Automation**: `tests/performance/test_concurrent_trades.py`

---

### 5.2 Stress Testing

#### 5.2.1 Database Stress

**Test ID**: ST-DBS-001
**Description**: Test database under heavy load

**Test Scenario**:
```sql
-- Insert 1 million signals
-- Insert 100k consensus
-- Insert 10k trades
-- Complex queries on large datasets
```

**Test Steps**:
1. Populate database with large dataset (use script)
2. Run complex analytical queries
3. Monitor query performance
4. Verify indexes are used
5. Check for slow queries (> 1s)
6. Test concurrent read/write operations

**Expected Results**:
- Queries use indexes efficiently
- Query time < 100ms for simple queries
- Query time < 1s for complex aggregations
- No locks or deadlocks
- Database size manageable (< 10GB for 1M signals)

**Priority**: LOW
**Automation**: `tests/performance/test_database_stress.py`

---

#### 5.2.2 Redis Stress

**Test ID**: ST-RDS-001
**Description**: Test Redis under high pub/sub load

**Test Scenario**:
- 100 channels (100 pairs)
- 50 signals/second total
- 10 subscribers per channel

**Test Steps**:
1. Create 100 pub/sub channels
2. Start 10 subscribers per channel (1000 total)
3. Publish 50 messages/second for 10 minutes
4. Monitor Redis memory usage
5. Monitor message delivery lag
6. Check for dropped messages

**Expected Results**:
- All messages delivered to all subscribers
- Memory usage < 500MB
- Message delivery lag < 10ms
- No dropped messages
- Redis CPU < 50%

**Priority**: LOW
**Automation**: `tests/performance/test_redis_stress.py`

---

### 5.3 Endurance Testing

#### 5.3.1 72-Hour Continuous Operation

**Test ID**: ST-END-001
**Description**: Verify system stability over 72 hours

**Test Steps**:
1. Start full system (all services)
2. Start 5 agents submitting signals continuously
3. Monitor for 72 hours (3 days)
4. Check every 12 hours:
   - All services still running
   - No memory leaks
   - No error rate increases
   - Database size growth rate
   - Log file sizes
5. Verify system still responsive at end
6. Check for any degradation

**Metrics to Track**:
- Service uptime (should be 100%)
- Memory usage trend (should be flat, not growing)
- CPU usage (should be stable)
- Error rate (should be near zero)
- Database size (predictable growth)
- Response times (should not increase)

**Expected Results**:
- All services running for full 72 hours
- No restarts required
- No performance degradation
- Memory usage stable (no leaks)
- Error rate < 0.1%
- System responsive throughout

**Priority**: MEDIUM
**Duration**: 72 hours
**Automation**: Monitoring script with periodic checks

---

## Phase 6: Security & Safety Testing

### 6.1 Trading Safety

#### 6.1.1 Dry-Run Mode Validation

**Test ID**: SEC-DRY-001
**Description**: Verify dry-run mode never executes real trades

**Test Steps**:
1. Verify `dry_run: true` in all configs
2. Execute 100 test trades
3. Verify NO API calls to exchange order endpoints
4. Verify all trades are virtual
5. Verify balances are virtual
6. Attempt to switch to live mode (should require explicit config change)

**Expected Results**:
- Zero real orders placed
- All trades virtual only
- Balances not affected on real exchange
- Clear distinction between dry-run and live mode

**Priority**: CRITICAL

---

#### 6.1.2 Risk Limits Enforcement

**Test ID**: SEC-RISK-001
**Description**: Verify all risk limits are enforced

**Risk Limits to Test**:
- max_open_trades (10)
- tradable_balance_ratio (0.99 → max 99% of balance)
- stoploss (-3%)
- max_trade_duration (240 minutes)
- leverage cap (3.0x)
- minimum confidence (0.70)
- minimum quality (0.40)
- conflict blocking

**Test Steps**:
1. Attempt to exceed each limit
2. Verify limit enforced (trade blocked or limited)
3. Verify appropriate error messages
4. Verify limits apply across all strategies

**Expected Results**:
- All limits enforced strictly
- No way to bypass limits without config change
- Clear error messages when limits hit

**Priority**: CRITICAL

---

#### 6.1.3 Stop Loss Guarantee

**Test ID**: SEC-SL-001
**Description**: Verify stop loss ALWAYS triggers

**Test Steps**:
1. Open 10 test positions
2. Simulate price drops to trigger stop loss for each
3. Verify all positions closed at stop loss
4. Verify no position exceeds -3% loss (unless slippage)
5. Test stop loss with various market conditions (volatile, stable)

**Expected Results**:
- 100% stop loss trigger rate
- Max loss ≤ -3% (+ small slippage buffer)
- No runaway losses
- Immediate execution on trigger

**Priority**: CRITICAL

---

### 6.2 Data Security

#### 6.2.1 API Key Protection

**Test ID**: SEC-KEY-001
**Description**: Verify API keys are secured

**Test Steps**:
1. Check `.env` file permissions (should be 600)
2. Verify API keys not logged
3. Verify API keys not exposed in API responses
4. Verify API keys not in version control (.gitignore)
5. Test with invalid API keys (should fail gracefully)

**Expected Results**:
- API keys never exposed in logs or responses
- `.env` file has restricted permissions
- API keys in `.gitignore`
- Invalid keys result in clear error, not crash

**Priority**: HIGH

---

#### 6.2.2 Database Security

**Test ID**: SEC-DB-001
**Description**: Verify database access is secured

**Test Steps**:
1. Verify PostgreSQL password is strong
2. Verify database not exposed publicly (port 5434 localhost only)
3. Attempt external connection (should fail)
4. Verify user permissions (least privilege)
5. Check for SQL injection vulnerabilities in aggregator API

**Expected Results**:
- Database accessible only from localhost or Docker network
- Strong password enforced
- No SQL injection vulnerabilities
- Appropriate user permissions

**Priority**: HIGH

---

#### 6.2.3 Telegram Bot Security

**Test ID**: SEC-TG-001
**Description**: Verify Telegram bot is secured

**Test Steps**:
1. Verify bot token stored securely (in .env)
2. Verify chat_id validation (only configured chat receives messages)
3. Attempt to send commands from different chat_id
4. Verify sensitive data not leaked in messages (API keys, passwords)

**Expected Results**:
- Bot responds only to configured chat_id
- Unauthorized users cannot control bot
- No sensitive data in Telegram messages

**Priority**: HIGH

---

### 6.3 System Resilience

#### 6.3.1 Crash Recovery

**Test ID**: SEC-CR-001
**Description**: Verify system recovers from crashes

**Test Steps**:
1. Open 5 trades
2. Kill Freqtrade process abruptly (`docker kill`)
3. Restart Freqtrade
4. Verify open trades recovered
5. Verify trade management continues
6. Repeat for other services (aggregator, redis, postgres)

**Expected Results**:
- All open trades recovered
- State restored correctly
- No data corruption
- Trading resumes normally

**Priority**: HIGH

---

#### 6.3.2 Network Disruption

**Test ID**: SEC-NET-001
**Description**: Verify system handles network issues

**Test Steps**:
1. Block network access to Binance API (firewall rule)
2. Observe system behavior (should retry, log errors)
3. Restore network access
4. Verify system recovers automatically
5. Verify no data loss

**Expected Results**:
- System retries failed requests (exponential backoff)
- Errors logged clearly
- Auto-recovery on network restore
- No trades executed during network disruption

**Priority**: MEDIUM

---

## Test Execution Schedule

### Week 1: Unit & Integration Testing

**Days 1-3: Unit Testing**
- Run all unit tests for agents, aggregator, strategy, database
- Fix any failures
- Achieve ≥80% code coverage

**Days 4-5: Integration Testing**
- Test component integrations
- End-to-end signal flow
- Database and monitoring integration

**Weekend: Telegram & API Testing**
- Test all Telegram commands and notifications
- Validate API endpoints
- Verify documentation (Swagger)

---

### Week 2: Functional & UAT

**Days 1-3: Functional Testing**
- Long/short entry workflows
- Conflict detection
- Quality filtering
- Multi-pair trading
- Risk management

**Days 4-5: User Acceptance Testing**
- Grafana dashboards
- Prometheus metrics
- Configuration management
- Operational workflows

**Weekend: NFI Strategy Testing**
- Monitor NFI strategy for 48 hours
- Collect performance data
- Analyze results

---

### Week 3: Performance & Security

**Days 1-2: Load & Stress Testing**
- High signal volume test
- Concurrent trades test
- Database stress test

**Days 3-4: Endurance Testing**
- Start 72-hour test (runs through weekend)

**Day 5: Security Testing**
- Risk limits
- API key protection
- Database security

**Weekend: Monitor endurance test**

---

### Week 4: Final Validation & Documentation

**Days 1-2: Bug Fixes**
- Fix any issues from previous weeks
- Re-run failed tests

**Days 3-4: Regression Testing**
- Re-run critical tests
- Verify fixes didn't break anything

**Day 5: Test Report & Sign-Off**
- Compile test results
- Create final test report
- Get user sign-off

---

## Success Criteria & Metrics

### Unit Testing
- ✅ ≥80% code coverage
- ✅ All unit tests passing
- ✅ Zero critical bugs

### Integration Testing
- ✅ All integrations working
- ✅ End-to-end flow successful
- ✅ Zero data loss

### Functional Testing
- ✅ All workflows complete successfully
- ✅ Conflict detection blocks trades
- ✅ Quality filtering works
- ✅ Risk limits enforced
- ✅ Adaptive learning updates weights

### User Acceptance Testing
- ✅ Dashboards display correct data
- ✅ All Telegram commands work
- ✅ Configuration changes apply
- ✅ System startup/shutdown procedures work

### Performance Testing
- ✅ API response time < 100ms (p95)
- ✅ Database query time < 50ms (p95)
- ✅ No memory leaks over 72 hours
- ✅ CPU usage < 70% under load
- ✅ System handles 360k signals without errors

### Security Testing
- ✅ Dry-run mode prevents real trades
- ✅ All risk limits enforced
- ✅ Stop loss triggers 100% of time
- ✅ API keys secured
- ✅ Database access restricted
- ✅ System recovers from crashes

---

## Test Reporting & Documentation

### Test Execution Reports

After each test phase, create a report:

**Template**:
```markdown
# Test Execution Report - [Phase Name]

**Date**: YYYY-MM-DD
**Tester**: [Name]
**Duration**: X hours/days

## Summary
- Total tests: X
- Passed: Y
- Failed: Z
- Blocked: W
- Pass rate: Y/X %

## Test Results

### [Test ID]
- **Status**: PASS/FAIL/BLOCKED
- **Execution time**: Xms/s
- **Notes**: Any observations
- **Evidence**: Screenshot/log excerpt

## Issues Found
1. [Issue description] - Severity: CRITICAL/HIGH/MEDIUM/LOW
2. ...

## Recommendations
1. ...

## Next Steps
1. ...
```

### Test Artifacts

Store all test artifacts in `/tests/results/`:
```
tests/results/
├── unit/
│   ├── test_mock_agent_results.xml (JUnit format)
│   ├── coverage_report.html
│   └── logs/
├── integration/
│   ├── test_e2e_results.xml
│   └── logs/
├── functional/
│   ├── test_long_entry_results.xml
│   └── screenshots/
├── uat/
│   ├── grafana_screenshots/
│   └── telegram_test_messages/
├── performance/
│   ├── load_test_results.csv
│   ├── metrics_during_test.json
│   └── graphs/
└── security/
    ├── security_audit.pdf
    └── vulnerability_scan.txt
```

### Final Test Report

At end of all testing (Week 4), create comprehensive report:

**File**: `FINAL_TEST_REPORT.md`

**Contents**:
1. Executive Summary
2. Test Scope & Coverage
3. Test Results by Phase
4. Issues Found & Resolved
5. Outstanding Issues
6. Performance Metrics
7. Security Audit Results
8. Recommendations
9. Sign-Off

---

## Test Automation

### Automation Tools

**Python Testing Framework**:
```bash
# Install dependencies
pip install pytest pytest-asyncio pytest-cov requests_mock

# Project structure
tests/
├── conftest.py          # Shared fixtures
├── unit/
│   ├── test_mock_agent.py
│   ├── test_technical_agent.py
│   ├── test_signal_reception.py
│   ├── test_consensus_generation.py
│   ├── test_performance_tracking.py
│   ├── test_aiswarm_strategy.py
│   ├── test_position_sizing.py
│   └── test_leverage_calculation.py
├── integration/
│   ├── test_agent_aggregator.py
│   ├── test_aggregator_strategy.py
│   ├── test_end_to_end.py
│   └── test_telegram.py
├── functional/
│   ├── test_long_entry.py
│   ├── test_short_entry.py
│   ├── test_conflict_detection.py
│   ├── test_quality_filtering.py
│   ├── test_multi_pair.py
│   └── test_adaptive_learning.py
└── performance/
    ├── test_high_signal_volume.py
    ├── test_concurrent_trades.py
    └── test_database_stress.py
```

### Running Tests

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/unit/test_mock_agent.py

# Run with coverage
pytest --cov=aggregator --cov=agents tests/

# Run only high priority tests
pytest -m high_priority tests/

# Generate HTML coverage report
pytest --cov=aggregator --cov-report=html tests/

# Run tests in parallel (faster)
pytest -n 4 tests/
```

### Continuous Testing

**GitHub Actions** (if using Git):
```yaml
# .github/workflows/test.yml
name: Automated Tests

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.11
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run tests
        run: pytest --cov=. tests/
      - name: Upload coverage
        uses: codecov/codecov-action@v2
```

---

## Appendix: Test Data Sets

### Mock Signals

**File**: `tests/test_data/mock_signals.json`

```json
{
  "high_quality_long": {
    "source": "test_agent_1",
    "signal_type": "long",
    "pair": "BTC/USDT",
    "confidence": 0.85,
    "timeframe": "5m",
    "metadata": {"quality": 0.75},
    "reasoning": "Strong bullish signal"
  },
  "low_quality_long": {
    "source": "test_agent_2",
    "signal_type": "long",
    "pair": "BTC/USDT",
    "confidence": 0.72,
    "timeframe": "5m",
    "metadata": {"quality": 0.35},
    "reasoning": "Weak bullish signal"
  },
  "conflicting_short": {
    "source": "test_agent_3",
    "signal_type": "short",
    "pair": "BTC/USDT",
    "confidence": 0.80,
    "timeframe": "5m",
    "metadata": {"quality": 0.60},
    "reasoning": "Bearish signal"
  }
}
```

### Historical OHLCV Data

**File**: `tests/test_data/btc_usdt_5m_30d.csv`

Download from Binance and store for backtesting:
```bash
# Script to download test data
python3 tests/scripts/download_test_data.py \
  --pair BTC/USDT \
  --timeframe 5m \
  --days 30 \
  --output tests/test_data/
```

---

## Next Steps After Testing

Once all testing phases are complete and tests pass:

### Phase 1: Production Preparation (if going live)
1. Review all test results
2. Fix any outstanding issues
3. Get user sign-off on test report
4. Create production configuration (live mode)
5. Set up production monitoring and alerts

### Phase 2: Gradual Deployment
1. Start with dry-run mode (already running)
2. Monitor for 7 days minimum
3. Analyze performance and behavior
4. If satisfactory, create live config with SMALL stake
5. Deploy live with 1-2 pairs only
6. Monitor closely for 48 hours
7. Gradually increase pairs and stake if successful

### Phase 3: AI Agent Integration
1. Add more agents (Claude-based, sentiment analysis, etc.)
2. Monitor adaptive learning
3. Optimize source weights based on real results
4. Add more strategies (BigZ04, BigZ07, etc.)
5. Implement AI strategy selection

### Phase 4: Continuous Improvement
1. Regular backtesting of new strategies
2. Parameter optimization based on market conditions
3. Add new features based on performance data
4. Scale up if profitable

---

## Summary

This comprehensive testing plan covers:
- ✅ **6 testing phases**: Unit, Integration, Functional, UAT, Performance, Security
- ✅ **130+ test cases** across all components
- ✅ **4-week execution schedule** with clear milestones
- ✅ **Automated test framework** with pytest
- ✅ **Clear success criteria** for each phase
- ✅ **Risk-focused approach** (safety first, profit second)
- ✅ **Full coverage** of every project phase from inception to current state

**Current Status**:
- Telegram integration: ✅ FULLY TESTED (7/7 tests passed)
- NFI deployment: ✅ RUNNING in paper trading mode
- System infrastructure: ✅ All services healthy

**Recommended Next Steps**:
1. Begin Week 1: Unit Testing (create test files)
2. Set up pytest framework
3. Run existing tests (Telegram, system health)
4. Proceed with schedule

---

**Document Version**: 1.0
**Last Updated**: December 5, 2025
**Status**: Ready for Execution
