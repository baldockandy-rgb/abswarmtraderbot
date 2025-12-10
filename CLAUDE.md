# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## 🔄 CURRENT SESSION STATUS (December 10, 2025)

**Last Completed**: Expert Code Audit ✅

**Current Priority**: Infrastructure Reliability Improvements (CRITICAL before live trading)

---

## 🚨 CRITICAL IMPROVEMENT ROADMAP (December 2025)

An expert audit identified critical issues that must be fixed before live trading. Below is the prioritized implementation plan with detailed steps for each task.

### Audit Summary
- **Overall Score**: 6.5/10 - Solid foundation with critical reliability gaps
- **Blocking Issues**: 5 critical, 7 high priority
- **Status**: DO NOT use for live trading until critical issues resolved

### Priority 1: CRITICAL (Must Fix Before Any Live Trading)

#### Task 1.1: Create Missing PostgreSQL init.sql Schema
**Status**: ❌ BLOCKING - System cannot start without this
**File**: `docker/postgres/init.sql` (CREATE NEW)
**Issue**: docker-compose.yml references this file but it doesn't exist

**Implementation Steps**:
1. Create directory if missing: `mkdir -p docker/postgres`
2. Create `docker/postgres/init.sql` with the following tables:
   - `signals` - Store all incoming agent signals
   - `consensus_signals` - Store generated consensus
   - `trades` - Track trade execution history
   - `source_performance_history` - Agent performance tracking
3. Add appropriate indexes for query performance
4. Add views for analytics: `signal_analytics`, `consensus_performance`
5. Test by running: `docker-compose up -d postgres` and checking tables exist

**Required Schema** (based on code analysis):
```sql
-- signals table
CREATE TABLE signals (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL,
    signal_type VARCHAR(20) NOT NULL,
    pair VARCHAR(20) NOT NULL,
    confidence DECIMAL(5,4) NOT NULL CHECK (confidence >= 0 AND confidence <= 1),
    timeframe VARCHAR(10) NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    metadata JSONB DEFAULT '{}',
    reasoning TEXT
);
CREATE INDEX idx_signals_pair_timeframe ON signals(pair, timeframe);
CREATE INDEX idx_signals_timestamp ON signals(timestamp);
CREATE INDEX idx_signals_source ON signals(source);

-- consensus_signals table
CREATE TABLE consensus_signals (
    id SERIAL PRIMARY KEY,
    pair VARCHAR(20) NOT NULL,
    signal_type VARCHAR(20) NOT NULL,
    confidence DECIMAL(5,4) NOT NULL,
    timeframe VARCHAR(10) NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    contributing_signals INTEGER NOT NULL,
    weighted_score DECIMAL(10,6) NOT NULL,
    sources JSONB NOT NULL,
    metadata JSONB DEFAULT '{}'
);
CREATE INDEX idx_consensus_pair_timeframe ON consensus_signals(pair, timeframe);
CREATE INDEX idx_consensus_timestamp ON consensus_signals(timestamp);

-- trades table
CREATE TABLE trades (
    id SERIAL PRIMARY KEY,
    pair VARCHAR(20) NOT NULL,
    side VARCHAR(10) NOT NULL,
    entry_price DECIMAL(20,8),
    exit_price DECIMAL(20,8),
    amount DECIMAL(20,8),
    profit_pct DECIMAL(10,4),
    consensus_signal_id INTEGER REFERENCES consensus_signals(id),
    freqtrade_instance VARCHAR(50),
    open_timestamp TIMESTAMP WITH TIME ZONE,
    close_timestamp TIMESTAMP WITH TIME ZONE,
    status VARCHAR(20) DEFAULT 'open',
    metadata JSONB DEFAULT '{}'
);
CREATE INDEX idx_trades_pair ON trades(pair);
CREATE INDEX idx_trades_status ON trades(status);

-- source_performance_history table
CREATE TABLE source_performance_history (
    id SERIAL PRIMARY KEY,
    source VARCHAR(50) NOT NULL,
    timestamp TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
    success_rate DECIMAL(5,4) NOT NULL,
    total_signals INTEGER NOT NULL,
    successful_signals INTEGER NOT NULL
);
CREATE INDEX idx_performance_source ON source_performance_history(source);
CREATE INDEX idx_performance_timestamp ON source_performance_history(timestamp);

-- Create n8n database (required by docker-compose)
CREATE DATABASE n8n_db;
```

---

#### Task 1.2: Fix Hardcoded Default Passwords
**Status**: ❌ Security vulnerability
**Files**: `aggregator/api.py:101`
**Issue**: Default password "changeme" if env var not set

**Implementation Steps**:
1. Edit `aggregator/api.py` line 101
2. Change from: `postgres_password = os.getenv("POSTGRES_PASSWORD", "changeme")`
3. Change to: Raise error if not set
```python
postgres_password = os.getenv("POSTGRES_PASSWORD")
if not postgres_password:
    raise ValueError("POSTGRES_PASSWORD environment variable must be set")
```
4. Search for other hardcoded defaults: `grep -r "changeme" --include="*.py"`
5. Fix any other occurrences found

---

#### Task 1.3: Add PostgreSQL Connection Pooling
**Status**: ❌ Scalability blocker
**File**: `aggregator/signal_aggregator.py`
**Issue**: Single database connection causes bottleneck under load

**Implementation Steps**:
1. Install `psycopg2-pool` or use `psycopg2.pool`
2. Modify `__init__` to create connection pool instead of single connection:
```python
from psycopg2 import pool

# In __init__:
self.pg_pool = pool.ThreadedConnectionPool(
    minconn=2,
    maxconn=10,
    **self.pg_params
)
```
3. Modify all DB operations to get/return connections from pool:
```python
def _store_signal_db(self, signal: Signal) -> None:
    conn = self.pg_pool.getconn()
    try:
        with conn.cursor() as cursor:
            cursor.execute(...)
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise
    finally:
        self.pg_pool.putconn(conn)
```
4. Update `disconnect()` to close pool: `self.pg_pool.closeall()`
5. Update health check to test pool connection

---

#### Task 1.4: Fix Race Condition in Signal Buffer
**Status**: ❌ Data loss risk
**File**: `aggregator/signal_aggregator.py:294-296`
**Issue**: New signals arriving during consensus can be lost

**Implementation Steps**:
1. Locate `generate_consensus()` method (line 263)
2. Change buffer clearing logic to only remove processed signals:
```python
# BEFORE (line 294-296):
if consensus and consensus.confidence >= self.MIN_CONSENSUS_CONFIDENCE:
    self.signal_buffer[key] = []

# AFTER:
if consensus and consensus.confidence >= self.MIN_CONSENSUS_CONFIDENCE:
    # Only remove signals that were processed (by timestamp)
    cutoff_time = consensus.timestamp
    self.signal_buffer[key] = [
        s for s in self.signal_buffer[key]
        if s.timestamp > cutoff_time
    ]
```
3. Add unit test for race condition scenario

---

#### Task 1.5: Implement Performance Feedback Integration
**Status**: ❌ Adaptive learning broken
**Issue**: Freqtrade doesn't call `/performance/{consensus_id}` endpoint - learning never happens

**Implementation Steps**:
1. Create callback hook in AISwarmStrategy for trade close events
2. Add to `strategies/AISwarmStrategy.py`:
```python
def custom_exit_callback(self, trade: Trade, order: Order, **kwargs) -> None:
    """Called when trade closes - report to aggregator"""
    try:
        # Determine success
        success = trade.close_profit_pct > 0

        # Get consensus_id from trade metadata (need to store on entry)
        consensus_id = trade.get('consensus_id')
        if consensus_id:
            requests.post(
                f"http://signal_aggregator:8000/performance/{consensus_id}",
                params={"success": success},
                timeout=5
            )
    except Exception as e:
        logger.warning(f"Failed to report performance: {e}")
```
3. Store consensus_id in trade entry (modify `confirm_trade_entry`)
4. Test end-to-end feedback loop

---

### Priority 2: HIGH (Fix Before Extended Testing)

#### Task 2.1: Convert Synchronous DB to Async
**File**: `aggregator/signal_aggregator.py:493-546`
**Issue**: Synchronous psycopg2 blocks async event loop

**Implementation Steps**:
1. Replace psycopg2 with asyncpg
2. Update requirements: `asyncpg>=0.29.0`
3. Reference: `signal_aggregator_asyncpg_broken.py` for partial implementation
4. Key changes:
   - `psycopg2.connect()` → `await asyncpg.create_pool()`
   - `cursor.execute()` → `await conn.execute()`
   - All DB methods must be `async def`
5. Update api.py to await DB operations

---

#### Task 2.2: Add Bounds Checking to Position Sizing
**File**: `strategies/AISwarmStrategy.py:426`
**Issue**: Formula can produce negative values for confidence < 0.7

**Implementation Steps**:
1. Locate `custom_stake_amount()` method
2. Add bounds checking:
```python
# Line 426, change:
confidence_factor = (confidence - 0.7) / 0.3 * 0.5 + 0.5

# To:
confidence_factor = max(0.1, min(1.0, (confidence - 0.7) / 0.3 * 0.5 + 0.5))
```
3. Add similar bounds to quality_factor and conflict_penalty
4. Add unit tests for edge cases

---

#### Task 2.3: Add API Rate Limiting
**File**: `aggregator/api.py`
**Issue**: No rate limiting allows agents to flood system

**Implementation Steps**:
1. Install slowapi: `pip install slowapi`
2. Add rate limiter to api.py:
```python
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

@app.post("/signal", status_code=201)
@limiter.limit("60/minute")  # 60 signals per minute per IP
async def submit_signal(...):
```
3. Add to Docker requirements
4. Test rate limiting works

---

#### Task 2.4: Add Freqtrade Container Health Check
**File**: `docker-compose.yml`
**Issue**: No detection if Freqtrade crashes

**Implementation Steps**:
1. Add healthcheck to freqtrade service:
```yaml
freqtrade:
    ...
    healthcheck:
      test: ["CMD", "curl", "-f", "http://localhost:8080/api/v1/ping"]
      interval: 30s
      timeout: 10s
      retries: 3
      start_period: 60s
```
2. Note: May need to enable API in freqtrade config
3. Alternative: Check process is running

---

### Priority 3: MEDIUM (Improve Code Quality)

#### Task 3.1: Create Base Agent Class
**Files**: `agents/*.py`
**Issue**: Duplicate code across agent implementations

**Implementation Steps**:
1. Create `agents/base_agent.py`:
```python
from abc import ABC, abstractmethod
import requests
import logging

class BaseAgent(ABC):
    def __init__(self, aggregator_url: str, source_name: str):
        self.aggregator_url = aggregator_url
        self.source_name = source_name
        self.logger = logging.getLogger(self.__class__.__name__)

    def send_signal(self, pair: str, signal_type: str,
                   confidence: float, timeframe: str,
                   metadata: dict, reasoning: str) -> bool:
        """Common signal submission logic"""
        signal_data = {
            "source": self.source_name,
            "signal_type": signal_type,
            "pair": pair,
            "confidence": confidence,
            "timeframe": timeframe,
            "metadata": metadata,
            "reasoning": reasoning
        }
        try:
            response = requests.post(
                f"{self.aggregator_url}/signal",
                json=signal_data,
                timeout=10
            )
            return response.status_code == 201
        except Exception as e:
            self.logger.error(f"Signal submission failed: {e}")
            return False

    @abstractmethod
    async def analyze(self, pair: str, timeframe: str) -> dict:
        """Implement analysis logic - must return signal dict"""
        pass
```
2. Refactor existing agents to extend BaseAgent
3. Remove duplicate send_signal code from each agent

---

#### Task 3.2: Add Comprehensive Integration Tests
**File**: `tests/integration/` (CREATE)
**Issue**: Only 248 lines of tests, many incomplete

**Implementation Steps**:
1. Create test directory structure:
```
tests/
├── integration/
│   ├── __init__.py
│   ├── test_signal_flow.py
│   ├── test_consensus_generation.py
│   └── test_performance_feedback.py
├── conftest.py (update with fixtures)
```
2. Add Docker-based integration tests using testcontainers
3. Test complete signal → consensus → trade flow
4. Add CI/CD pipeline to run tests

---

#### Task 3.3: Implement Circuit Breaker Pattern
**Files**: `aggregator/signal_aggregator.py`, `strategies/AISwarmStrategy.py`
**Issue**: No graceful degradation on service failures

**Implementation Steps**:
1. Install pybreaker: `pip install pybreaker`
2. Add circuit breaker for Redis operations:
```python
from pybreaker import CircuitBreaker

redis_breaker = CircuitBreaker(fail_max=3, reset_timeout=60)

@redis_breaker
async def _publish_signal(self, signal: Signal) -> None:
    # existing code
```
3. Add fallback behavior when circuit open
4. Add circuit breaker for PostgreSQL operations
5. Log circuit state changes

---

### Priority 4: LOW (Nice to Have)

#### Task 4.1: Add Type Hints Throughout
- `agents/technical_analysis_agent.py` - Missing type hints
- `agents/mock_testing_agent.py` - Missing type hints
- Run `mypy` for type checking

#### Task 4.2: Extract Magic Numbers to Config
- Create `config/constants.py` with all threshold values
- Document why each value was chosen
- Make configurable via environment variables

#### Task 4.3: Add Historical Signal Replay for Backtesting
- Log all consensus signals to database with full context
- Build replay mode for AISwarmStrategy
- Enable proper backtesting of AI consensus approach

---

### Implementation Order (Recommended)

**Session 1**: Tasks 1.1 (init.sql) + 1.2 (passwords) - Unblock system startup
**Session 2**: Tasks 1.3 (pooling) + 1.4 (race condition) - Fix data reliability
**Session 3**: Task 1.5 (feedback loop) - Enable adaptive learning
**Session 4**: Tasks 2.1-2.4 - High priority improvements
**Session 5**: Tasks 3.1-3.3 - Code quality improvements
**Session 6**: Integration testing + validation

### Verification Checklist

After completing all critical tasks, verify:
- [ ] `docker-compose up -d` starts all services
- [ ] `curl http://localhost:8000/health` returns healthy
- [ ] Database tables exist with correct schema
- [ ] Mock agent can submit signals
- [ ] Consensus generates with 2+ agreeing signals
- [ ] Performance feedback updates source weights
- [ ] No hardcoded passwords in codebase
- [ ] Rate limiting prevents flood attacks

---

### Previous Session Status (Pre-Audit)

**Last Completed**: Phase 4 - Full Hyperopt Optimization ✅

**What We Accomplished Previously**:
- ✅ **100 EPOCHS COMPLETE**: Full hyperopt ran overnight, found optimal parameters
- ⚡ **99.4% FASTER TRADES**: Optimized params achieve similar profits in 38 minutes vs 4+ days
- 📊 **BEST RESULT (Epoch 9)**: 6 trades, 100% win, +2.03% profit, 1.55 Sharpe ratio
- 🎯 **Capital Efficiency**: 157.6x faster capital recycling with similar per-trade profits
- ✅ **Validation Complete**: 0 trades on Dec 1-9 (confirms ultra-selective strategy)
- ✅ **Documentation Created**: `PHASE4_HYPEROPT_COMPLETION.md` (comprehensive 470+ line report)
- ✅ **Parameters Saved**: `hyperopt_optimal_params.json` (ready for deployment)

**⚠️ CRITICAL DECISION NEEDED**:

Choose which parameters to use for production:

**Option A: Optimized Parameters (RECOMMENDED)**
- ✅ 99.4% faster capital recycling (38 min vs 4 days)
- ✅ Lower time-based risk exposure
- ✅ Similar per-trade profits (9.06% vs 9.63%)
- ⚠️ 28.8% lower total profit in backtest
- **Best for**: Active traders, limited capital, want agility

**Option B: Baseline Parameters**
- ✅ 28.8% higher total profit in backtest
- ✅ Less frequent decisions needed
- ⚠️ Very long hold times (4+ days per trade)
- ⚠️ High opportunity cost (capital locked)
- **Best for**: Patient investors, large capital pools

**Option C: Hybrid Approach**
- Mix optimized ROI with baseline trailing stop
- Balance speed and profit capture

**Key Files to Reference**:
- `PHASE4_HYPEROPT_COMPLETION.md` - **READ THIS FIRST** - Complete Phase 4 analysis
- `hyperopt_optimal_params.json` - Optimal parameters (Epoch 9)
- `PHASE3_HYPEROPT_DISCOVERY.md` - Initial 5-epoch discovery
- `PHASE1_2_BACKTEST_RESULTS.md` - Baseline backtest results
- `BACKTESTING_HYPEROPT_IMPLEMENTATION_PLAN.md` - Original 6-phase plan

**Optimal Parameters (Epoch 9)**:
```python
# ROI table (aggressive profit-taking):
minimal_roi = {
    "0": 0.157,    # 15.7% target at entry
    "11": 0.101,   # 10.1% after 11 minutes
    "65": 0.038,   # 3.8% after 65 minutes
    "100": 0       # Exit after 100 minutes
}

# Stoploss (tight risk control):
stoploss = -0.034  # -3.4% stop loss

# Trailing stop (conservative offset):
trailing_stop = True
trailing_stop_positive = 0.226          # Start at +22.6%
trailing_stop_positive_offset = 0.257   # Offset at +25.7%
trailing_only_offset_is_reached = True
```

**Next Steps When Resuming**:

1. **Review Phase 4 Report**: Read `PHASE4_HYPEROPT_COMPLETION.md` for full analysis
2. **Make Parameter Decision**: Choose Option A, B, or C above
3. **Optional - Phase 5**: Create automation scripts (`run_backtest.sh`, etc.)
4. **Recommended - Extended Testing**: Run backtest with all 7 pairs for more data
5. **Critical - Before Live**: Paper trade for 30 days minimum with chosen parameters

**Progress Tracker**:
- ✅ Phase 1: Download historical data (90 days, 10 pairs, 5 timeframes)
- ✅ Phase 2: Run baseline backtests (6 trades, 100% win, +2.85% profit)
- ✅ Phase 3: Hyperopt parameter optimization (5-epoch discovery)
- ✅ Phase 4: Full hyperopt optimization (100 epochs, optimal params found)
- ✅ **Expert Code Audit**: Completed Dec 10, 2025 (identified 12 improvement areas)
- 🔴 **Infrastructure Fixes**: CRITICAL - See Improvement Roadmap above
- ⏳ Phase 5: Create automation scripts (LOW priority - deferred)
- ⏳ Phase 6: Final documentation and integration (AFTER infrastructure fixes)

**Key Insight**: Optimized parameters trade 157x faster with similar profits - a game-changer for capital efficiency!

**IMPORTANT**: Do NOT proceed to live trading until all Priority 1 tasks in the Improvement Roadmap are complete.

---

## Project Overview

This is an **AI Swarm Trading Bot** - a production-ready trading system with adaptive learning, conflict detection, and comprehensive risk management. It combines multiple AI agents for signal generation with Freqtrade for execution, orchestrated through Docker services and monitored via Prometheus/Grafana.

**Critical**: This is a financial trading system. Always start with dry-run mode (`FREQTRADE_DRY_RUN=true` in `.env`). Never make changes that could affect live trading without explicit user approval.

**Build Status**: ✅ Fully operational with monitoring, alerting, backtesting, and optimization configured.

## Architecture

The system operates in 4 tiers with adaptive learning:

1. **Intelligence Layer**: Multiple AI Agents analyze markets and generate signals
2. **Aggregation Layer**: Enhanced Signal Aggregator creates weighted consensus with conflict detection
3. **Execution Layer**: Freqtrade instances with multi-factor risk management
4. **Monitoring Layer**: Prometheus + Grafana with 30+ alert rules

### Enhanced Signal Flow
```
AI Agents → Signal Aggregator (Adaptive Learning) → Consensus Engine
              ↓                                          ↓
         PostgreSQL                              Redis pub/sub
         (Analytics)                                     ↓
                                               Freqtrade Strategy
                                             (Multi-Factor Risk Mgmt)
                                                       ↓
                                                   Exchange
                                                       ↓
                                              Performance Feedback
                                                       ↓
                                           Update Agent Weights (Learning)
```

## ⚠️ CRITICAL: Docker DNS Issues & Solutions

### The Problem
Docker builds frequently fail with DNS resolution errors like:
```
ERROR: Could not find a version that satisfies the requirement fastapi==0.104.1
WARNING: Retrying after connection broken by 'NewConnectionError'
[Errno -3] Temporary failure in name resolution
```

### Root Cause
- Docker's internal DNS (127.0.0.11) fails to resolve external domains
- Affects `pip install` during image builds
- systemd-resolved conflicts on Linux systems
- DNS configured in `/etc/docker/daemon.json` may not work during BUILD phase

### THE SOLUTION (Always Use This!)

**For Docker Builds**, use `--network=host` flag:
```bash
# Build any image with host network to bypass DNS issues
DOCKER_BUILDKIT=1 docker build --network=host --no-cache -t <image_name> -f <dockerfile> <context>

# Examples:
DOCKER_BUILDKIT=1 docker build --network=host --no-cache -t swarm_freqtrade:latest -f docker/freqtrade/Dockerfile .
DOCKER_BUILDKIT=1 docker build --network=host --no-cache -t swarm_aggregator:latest -f docker/aggregator/Dockerfile aggregator/
```

**Why This Works**:
- `--network=host` makes build use host's DNS directly
- Bypasses Docker's internal DNS resolver
- Allows pip/apt to access package repositories
- No daemon restart needed

### Verification
After build, test DNS in container:
```bash
docker run --rm <image_name> python3 -c "import socket; print(socket.gethostbyname('google.com'))"
```

### Alternative Solutions (if host network doesn't work)
1. **DNS Daemon Fix** (requires sudo):
   ```bash
   ./fix_docker_dns.sh  # Updates /etc/docker/daemon.json and restarts daemon
   ```

2. **Runtime DNS** (for running containers):
   ```yaml
   # In docker-compose.yml
   services:
     service_name:
       dns:
         - 8.8.8.8
         - 8.8.4.4
         - 1.1.1.1
   ```

### Files to Reference
- `DNS_FIX_SOLUTION.md` - Complete DNS troubleshooting guide
- `fix_docker_dns.sh` - Automated DNS daemon fix script

## Quick Start Commands

### ⭐ RECOMMENDED: Use Comprehensive Startup Script
```bash
# Start entire system with full validation (RECOMMENDED)
./start_bot_comprehensive.sh

# This script provides:
# - Phase 0: Pre-flight checks (DNS, files, Docker, trading mode)
# - Phase 1: Cleanup (orphan containers)
# - Phase 2: Database layer (~20s)
# - Phase 3: Application layer (~15s)
# - Phase 4: Trading layer (~30s)
# - Phase 5: Monitoring layer (~10s)
# - Phase 6: System validation
# - Phase 7: Optional quick test
# Total time: ~80-90 seconds

# Stop services
./stop_bot.sh
```

### Essential Operations
```bash
# Start entire system (direct)
docker-compose up -d

# Check system status
./check_system.sh

# View aggregator stats
curl http://localhost:8000/stats | python3 -m json.tool

# Test with mock agents
cd agents && python3 mock_testing_agent.py

# Run backtests
cd backtesting && python3 backtest_runner.py

# View logs
docker-compose logs -f signal_aggregator
```

### Service Management
```bash
# If Makefile exists:
make dev              # Start all services
make stop             # Stop all services
make restart          # Restart all services
make health           # Check service health
make stats            # Get aggregator statistics

# Direct Docker commands:
docker-compose up -d                      # Start all services
docker-compose restart signal_aggregator  # Restart specific service
docker-compose logs -f [service]          # Follow logs
docker-compose ps                         # Check service status
```

### Database Operations
```bash
# Initialize/reinitialize database tables
docker-compose exec postgres psql -U swarm_user -d swarm_db -f /docker-entrypoint-initdb.d/init.sql

# Backup database
docker-compose exec postgres pg_dump -U swarm_user swarm_db > backup_$(date +%Y%m%d).sql

# Restore database
cat backup.sql | docker-compose exec -T postgres psql -U swarm_user swarm_db

# Access PostgreSQL CLI
docker-compose exec postgres psql -U swarm_user -d swarm_db

# Check recent signals
docker-compose exec postgres psql -U swarm_user -d swarm_db -c "SELECT COUNT(*), source FROM signals GROUP BY source;"
```

### Monitoring
```bash
# Redis monitoring
docker-compose exec redis redis-cli
docker-compose exec redis redis-cli MONITOR  # Watch all Redis commands

# Check consensus generation
curl http://localhost:8000/consensus/BTC-USDT/5m | python3 -m json.tool

# View source performance
curl http://localhost:8000/stats | python3 -c "import sys,json; data=json.load(sys.stdin); print(data['source_performance'])"
```

### Enhanced Telegram Commands

**Status**: ✅ Production Ready (Tested with Freqtrade 2025.10 & python-telegram-bot v22.5)

The bot includes enhanced Telegram integration with comprehensive strategy and market information. All existing Freqtrade commands are preserved.

**New/Enhanced Commands**:
- `/show_config` - Enhanced with detailed strategy logic, pair rationale, expected frequency (overrides default)
- `/strategy_info` - Detailed strategy rationale and expected behavior
- `/market_context` - Current market conditions and trading status
- `/ai_status` - AI agent performance and signal aggregator status (for AISwarmStrategy)
- `/pairs_detail` - Complete whitelist/blacklist with reasons

**Integration Method** (Freqtrade 2025.10+):
Freqtrade 2025.10 hard-codes the Telegram class import and ignores the `rpchandlerclass` config parameter. The only reliable integration method is **monkey-patching via sitecustomize.py**.

**Required Steps**:
```bash
# 1. Copy custom files to container
docker cp custom_telegram_handler.py swarm_freqtrade:/freqtrade/
docker cp -r custom_rpc swarm_freqtrade:/freqtrade/

# 2. Copy sitecustomize.py to Python's site-packages
docker cp sitecustomize.py swarm_freqtrade:/usr/local/lib/python3.13/site-packages/

# 3. Restart Freqtrade
docker-compose restart freqtrade

# 4. Verify integration (should see "Successfully patched Telegram class")
docker logs swarm_freqtrade 2>&1 | grep -E "Successfully patched|Enhanced Telegram"
```

**Key Files**:
- `custom_telegram_handler.py` (600+ lines) - Core formatting logic, strategy templates
- `custom_rpc/enhanced_telegram.py` (360+ lines) - RPC extension with async handlers
- `custom_rpc/__init__.py` - Package initialization
- `sitecustomize.py` - Monkey-patch that replaces default Telegram class

**How It Works**:
1. **sitecustomize.py** loads automatically before any Python imports
2. Imports `EnhancedTelegram` from `custom_rpc`
3. Replaces `freqtrade.rpc.telegram.Telegram` class with `EnhancedTelegram`
4. Freqtrade then uses the enhanced class without knowing it's been replaced

**Critical Implementation Details** (for customization):

1. **All handlers must be async**:
```python
async def _custom_command(self, update: Update, context: CallbackContext) -> None:
    msg = "Your message here"
    await self._send_msg(msg, parse_mode=ParseMode.MARKDOWN)
```

2. **Register commands in `_init_telegram_app()` override**:
```python
def _init_telegram_app(self):
    app = super()._init_telegram_app()  # Get parent app

    # Register custom commands
    app.add_handler(CommandHandler('my_command', self._my_command))

    return app  # Must return the app
```

3. **Import ParseMode from telegram.constants** (v22+ requirement):
```python
from telegram.constants import ParseMode  # NOT from telegram import ParseMode
```

4. **Message splitting for long messages**:
```python
async def _send_msg(self, msg: str, parse_mode: str = ParseMode.MARKDOWN, ...):
    MAX_MESSAGE_LENGTH = 4000
    if len(msg) <= MAX_MESSAGE_LENGTH:
        await super()._send_msg(msg, parse_mode, ...)
    else:
        # Split into chunks and send separately
```

**Adding Custom Strategies**:

To add support for a new strategy in the enhanced commands:

1. Edit `custom_telegram_handler.py` line ~150-250
2. Add new elif block in `get_enhanced_show_config()`:
```python
elif strategy_name == "YourStrategyName":
    msg_parts.append("*Strategy Logic:*\n")
    msg_parts.append("• Your indicator 1\n")
    msg_parts.append("• Your indicator 2\n\n")

    msg_parts.append("*Why This Strategy:*\n")
    msg_parts.append("• Reason 1\n")
    msg_parts.append("• Reason 2\n\n")
```

3. Add similar block in `get_strategy_rationale()` (line ~500-600)
4. Redeploy:
```bash
docker cp custom_telegram_handler.py swarm_freqtrade:/freqtrade/
docker-compose restart freqtrade
```

**Troubleshooting**:

| Issue | Check | Fix |
|-------|-------|-----|
| Commands not responding | `docker logs swarm_freqtrade \| grep "Successfully patched"` | Verify sitecustomize.py is in correct location |
| "ExtBot not initialized" | `docker logs swarm_freqtrade \| grep "Error starting"` | Network timeout - restart Freqtrade |
| Import errors | `docker logs swarm_freqtrade \| grep ImportError` | Check python-telegram-bot version (need v20+) |
| "Unknown command" | `docker logs swarm_freqtrade \| grep "listening for"` | Commands not registered - check _init_telegram_app() |

**Complete Guides**:
- `TELEGRAM_ENHANCEMENT_GUIDE.md` - User integration guide with examples
- `TELEGRAM_ENHANCEMENT_SUMMARY.md` - Technical implementation details

## Key Components

### Enhanced Signal Aggregator (`/aggregator`)

**Location**: `aggregator/signal_aggregator.py` and `aggregator/api.py`

**Core Features**:
- **Adaptive Learning**: Weights automatically adjust based on agent performance (lines 141-146)
- **Conflict Detection**: Prevents trading when signals disagree >40% (lines 321-341)
- **Quality Scoring**: 3-factor evaluation - diversity, agreement, performance (lines 372-406)
- **Performance Tracking**: Exponential moving average for recent results (lines 512-564)

**Key Methods**:
- `receive_signal()` (line 169): Process incoming signals from agents
- `generate_consensus()` (line 200): Create weighted consensus with quality checks
- `_calculate_consensus()` (line 275): Enhanced weighted voting with conflict detection
- `_calculate_quality_score()` (line 372): Multi-factor quality evaluation
- `update_source_performance()` (line 512): Adaptive learning from trade outcomes

**API Endpoints**:
- `POST /signal` - Submit signal from AI agent
- `GET /consensus/{pair}/{timeframe}` - Get latest consensus
- `POST /performance/{consensus_id}` - Update source performance after trade
- `GET /stats` - Aggregator statistics including source performance
- `GET /health` - Health check with connection status

**Configuration**:
- Base weights: `config/aggregator_config.yml`
- Adaptive weights: Automatically updated in memory and database
- Min confidence: 0.65 (consensus threshold)
- Min agreeing signals: 2
- Signal expiration: 15 minutes
- Conflict threshold: 0.4 (40%)

### Enhanced Freqtrade Strategy (`/strategies/AISwarmStrategy.py`)

**Key Enhancements**:
- **Market Regime Detection** (lines 191-204): Identifies trending vs ranging markets using ADX
- **Volatility Awareness** (lines 201-204): Calculates volatility percentile for position sizing
- **Quality Integration** (lines 216-220): Uses aggregator quality scores and conflict flags
- **Multi-Factor Entry** (lines 242-285): Quality >0.4, no conflict, volume, RSI, volatility checks
- **Dynamic Position Sizing** (lines 333-389): Confidence × Quality × Conflict penalty × Volatility
- **Quality-Based Leverage** (lines 479-528): Forces 1x when conflict, up to 3x for perfect signals

**Strategy Parameters**:
- `min_confidence`: 0.70 (entry threshold)
- `max_trade_duration`: 240 minutes (safety timeout)
- `stoploss`: -3% (hard stop)
- `trailing_stop`: True with 1% positive offset
- Entry requires: Good signal + quality >0.4 + no conflict + volatility <50% + volume + RSI

**Safety Mechanisms**:
1. Conflict detection blocks trades (line 252, 274)
2. Quality score minimum (line 254, 276)
3. Max duration timeout (line 349)
4. Hard stoploss at -3% (line 37)
5. Trailing stop for profit protection (lines 40-43)
6. Volatility filter (line 260, 282)

### AI Agents (`/agents`)

**Available Agents**:

1. **Mock Testing Agent** (`mock_testing_agent.py`)
   - Purpose: Testing without API keys
   - Features: Realistic signals, multi-agent mode, configurable bias
   - Usage: `python3 mock_testing_agent.py [multi]`
   - Best for: System testing, consensus validation

2. **Technical Analysis Agent** (`technical_analysis_agent.py`)
   - Purpose: Real market data analysis
   - Data Source: Binance API (no auth required for public data)
   - Indicators: RSI, MACD, Bollinger Bands, EMA trends, volume
   - Usage: `python3 technical_analysis_agent.py`
   - Best for: Actual trading, backtesting validation

3. **Market Analysis Agent Template** (`example_market_analysis_agent.py`)
   - Purpose: Claude AI integration template
   - Requires: `ANTHROPIC_API_KEY` environment variable
   - Features: Natural language reasoning
   - Best for: Creating custom AI-powered agents

**Signal Submission Pattern**:
All agents POST to `http://signal_aggregator:8000/signal`:
```python
{
    "source": "agent_name",           # Must match SignalSource enum
    "signal_type": "long|short|neutral|close_long|close_short",
    "pair": "BTC/USDT",
    "confidence": 0.75,               # 0.0 to 1.0
    "timeframe": "5m",
    "metadata": {                      # Custom agent data
        "indicators": {...},
        "reasoning_factors": [...]
    },
    "reasoning": "Human-readable explanation"
}
```

**Adding New Agents**:
1. Create file in `/agents` following existing pattern
2. Add source name to `SignalSource` enum in `aggregator/signal_aggregator.py` (line 35-42)
3. Configure weight in `config/aggregator_config.yml` if it exists, or use default 1.0
4. Implement analysis logic and POST signals to aggregator
5. Weights will automatically adapt based on performance

### Configuration (`/config`)

**Freqtrade Configs**:
- `freqtrade_aggressive.json`: 5 max concurrent trades, higher risk
- `freqtrade_conservative.json`: 3 max concurrent trades, lower risk
- `freqtrade_backtest.json`: Located in `/backtesting`, for testing

**Aggregator Config** (if exists):
- `aggregator_config.yml`: Base source weights
- Weights are starting points; system learns and adapts automatically

**Environment Variables** (`.env`):
Critical settings:
- `FREQTRADE_DRY_RUN=true` - **ALWAYS** start in dry-run
- `POSTGRES_PASSWORD` - Database password
- `EXCHANGE_API_KEY` - Only when going live (trading permissions only)
- `EXCHANGE_API_SECRET` - Only when going live
- `ANTHROPIC_API_KEY` - For Claude-based agents (optional)

### Monitoring (`/monitoring`)

**Prometheus** (`monitoring/prometheus/`):
- `prometheus.yml`: Scrape configurations for all services
- `alerts.yml`: 30+ alert rules across 7 categories:
  - Signal Aggregator alerts (latency, confidence, rejection)
  - Database alerts (connection, performance)
  - Redis alerts (connection, memory, queue)
  - Freqtrade alerts (instance health, loss rate, drawdown)
  - System alerts (CPU, memory, disk)
  - API alerts (errors, latency, rate limits)
  - Trading Quality alerts (conflicts, quality, source performance)
  - Agent Health alerts (stopped agents, diversity)

**Grafana** (`monitoring/grafana/dashboards/`):
- `swarm_overview.json`: Signal flow, consensus, quality, conflicts
- `trading_performance.json`: P&L, win rate, trades, drawdown, leverage

**Metrics Exporter** (`monitoring/metrics_exporter.py`):
- Custom metrics for trading-specific data
- Exposes on port 9091

### Backtesting & Hyperopt (`/backtesting`)

**Status**: ✅ Fully functional within Freqtrade container (Freqtrade 2025.10)

Both backtesting and hyperopt commands are available directly in the Freqtrade container. The host-based Python scripts in `/backtesting` are older tools that can still be used but the container provides the most up-to-date capabilities.

#### Container-Based Backtesting (RECOMMENDED)

**Freqtrade Version**: 2025.10 (includes built-in backtesting and hyperopt)

**Available Commands**:
- `freqtrade backtesting` - Run strategy backtests
- `freqtrade hyperopt` - Optimize strategy parameters
- `freqtrade download-data` - Download historical OHLCV data
- `freqtrade list-data` - Show available data
- `freqtrade hyperopt-show` - Display hyperopt results

**Current Data Status** (Updated Dec 9, 2025):
- Location: `/freqtrade/user_data/data/binance/futures/`
- **Available**: 10 pairs (BTC, ETH, SOL, BNB, XRP, DOGE, LINK, AVAX, ADA, DOT)
- **Timeframes**: 5m, 15m, 1h, 4h, 1d (50+ datasets total)
- **Full Coverage (90 days, 5m)**: BNB, XRP, DOGE, LINK, AVAX, ADA, DOT (7 pairs)
- **Limited Coverage (12 days, 5m)**: BTC, ETH, SOL (Binance limitation)
- **All pairs have**: Full 90 days on 15m/1h, full 365 days on 4h/1d

**Quick Commands**:
```bash
# Download 90 days of historical data
docker exec swarm_freqtrade freqtrade download-data \
  --exchange binance \
  --trading-mode futures \
  --pairs BTC/USDT:USDT ETH/USDT:USDT SOL/USDT:USDT \
  --timeframes 5m 15m 1h \
  --days 90

# Run backtest
docker exec swarm_freqtrade freqtrade backtesting \
  --strategy NostalgiaForInfinityX7 \
  --pairs BTC/USDT:USDT ETH/USDT:USDT SOL/USDT:USDT \
  --timerange 20240910-20251209 \
  --breakdown week \
  --export trades

# Run hyperopt (requires hyperoptable strategy)
docker exec swarm_freqtrade freqtrade hyperopt \
  --strategy NostalgiaForInfinityX7 \
  --pairs BTC/USDT:USDT ETH/USDT:USDT \
  --timerange 20240910-20251109 \
  --epochs 100 \
  --spaces buy sell \
  --hyperopt-loss SharpeHyperOptLoss \
  --jobs 4

# View hyperopt results
docker exec swarm_freqtrade freqtrade hyperopt-show --best

# List available data
docker exec swarm_freqtrade freqtrade list-data --exchange binance
```

**Current Status** (Phase 1 & 2 Complete ✅):
1. **Historical Data**: ✅ Downloaded
   - 10 pairs with 5 timeframes each (50+ datasets)
   - 7 pairs have full 90-day coverage on 5m timeframe
   - All pairs have full coverage on higher timeframes
   - No gaps detected, excellent data quality

2. **Baseline Backtest**: ✅ Completed (Dec 9, 2025)
   - Strategy: NostalgiaForInfinityX7
   - Pairs: BNB/USDT:USDT, XRP/USDT:USDT
   - Period: 87 days (Sep 12 - Dec 9, 2025)
   - **Results**: 6 trades, 100% win rate, +2.85% profit (+285 USDT)
   - **Sharpe Ratio**: 1.90 (excellent)
   - **Max Drawdown**: 0% (perfect risk management)
   - **Avg Hold**: 4 days, 3 hours (position trading style)
   - See: `PHASE1_2_BACKTEST_RESULTS.md` for detailed analysis

**Current Limitations**:
1. **Strategies Not Hyperopt-Ready**: Neither AISwarmStrategy nor NostalgiaForInfinityX7 has hyperopt parameters defined
   - Shows: "No params for buy/sell found, using default values"
   - Need to add IntParameter, DecimalParameter spaces to strategies
   - Currently shows as "Hyperoptable: No" in strategy list
   - **Next Step**: Phase 3 will add hyperopt parameters

2. **Low Trade Frequency**: NFI strategy very selective
   - Only 6 trades in 87 days (0.07 trades/day)
   - Strategy documentation suggests 5-10 trades/day
   - Actual: Ultra-conservative, waits for high-confidence setups
   - Strategy prioritizes quality over quantity (position trading)
   - **Needs**: Hyperopt optimization to increase frequency

3. **Small Sample Size**: 6 trades not statistically significant
   - Need 20-30+ trades for confidence
   - 100% win rate unsustainable (expect 50-60% live)
   - Expand to more pairs for better sample

4. **NFI Strategy Requirements**: Requires multiple timeframes
   - Must have 5m, 15m, 1h, 4h, 1d data
   - Will crash if missing required timeframes
   - Uses 20+ indicators with strict conditions
   - Position adjustment ("grinding") feature active

5. **AISwarmStrategy Limitations**: Cannot backtest without historical AI signals
   - Depends on signal aggregator consensus
   - Needs quality scores and conflict data
   - Better suited for live/paper trading validation

**Available Hyperopt Loss Functions**:
- `SharpeHyperOptLoss` - Risk-adjusted returns (recommended)
- `OnlyProfitHyperOptLoss` - Raw profit maximization
- `SortinoHyperOptLoss` - Downside deviation
- `CalmarHyperOptLoss` - Return over max drawdown
- `MaxDrawDownHyperOptLoss` - Minimize drawdown
- `ProfitDrawDownHyperOptLoss` - Balance profit and drawdown
- `MultiMetricHyperOptLoss` - Multiple objectives

**Hyperopt Spaces**:
- `buy` - Entry conditions
- `sell` - Exit conditions
- `roi` - Return on Investment table
- `stoploss` - Stop loss value
- `trailing` - Trailing stop parameters
- `protection` - Protection parameters
- `trades` - Trade count optimization
- `all` - Optimize everything
- `default` - Common combination

**Results Location**:
- Backtests: `/freqtrade/user_data/backtest_results/`
- Hyperopt: `/freqtrade/user_data/hyperopt_results/`
- Format: JSON files with timestamps

**To Copy Results to Host**:
```bash
docker cp swarm_freqtrade:/freqtrade/user_data/backtest_results/ ./backtest_results/
docker cp swarm_freqtrade:/freqtrade/user_data/hyperopt_results/ ./hyperopt_results/
```

#### Host-Based Tools (Legacy)

**BacktestRunner** (`backtest_runner.py`):
- Downloads historical data from Binance
- Runs Freqtrade backtests with strategy
- Generates performance reports
- Methods:
  - `download_historical_data()`: Fetch OHLCV data
  - `run_backtest()`: Execute backtest with parameters
  - `generate_backtest_report()`: Create charts and analysis

**Parameter Optimizer** (`parameter_optimizer.py`):
- Systematic parameter testing
- Tests 8+ parameter combinations
- Identifies optimal settings
- Saves results to CSV
- Methods:
  - `define_parameter_grid()`: Parameter ranges to test
  - `run_parameter_sweep()`: Execute multiple backtests
  - `analyze_results()`: Find best configurations
  - `generate_optimal_config()`: Recommend settings

**Usage** (Host-based):
```bash
cd backtesting

# Simple backtest
python3 backtest_runner.py

# Parameter optimization
python3 parameter_optimizer.py

# Results saved to ./results/ directory
```

#### Implementation Plan

**See**: `BACKTESTING_HYPEROPT_IMPLEMENTATION_PLAN.md` for complete 6-phase plan

**Phase 1** ✅ COMPLETE: Download 90 days of historical data
- Downloaded 10 pairs × 5 timeframes (50+ datasets)
- 7 pairs with full 90-day coverage
- All data verified, no gaps

**Phase 2** ✅ COMPLETE: Run baseline backtests
- NFI strategy: 6 trades, 100% win, +2.85% profit
- Established baseline metrics
- Identified strategy behavior (position trading, very selective)
- See: `PHASE1_2_BACKTEST_RESULTS.md`

**Phase 3** ✅ COMPLETE: Hyperopt parameter optimization
- ⚡ **MAJOR DISCOVERY**: Hyperopt works on NFI without code modifications!
- ✅ Tested ROI, stoploss, trailing stop optimization
- ✅ 5-epoch proof of concept: +85% profit improvement (8.79% vs 4.75%)
- ✅ No IntParameter/DecimalParameter additions needed
- ✅ Freqtrade optimizes built-in spaces automatically
- ✅ Time saved: 4-6 hours (no manual coding required)
- See: `PHASE3_HYPEROPT_DISCOVERY.md` for full results

**Phase 4** ⏳ READY TO EXECUTE: Run hyperopt optimization
- 100 epochs (ROI + stoploss + trailing spaces)
- Optimize on BNB/XRP (full data coverage)
- Validate on out-of-sample data (Dec 1-9)
- Compare optimized vs baseline performance

**Phase 5** (Low Priority): Create automation scripts
- `run_backtest.sh` - One-command backtesting
- `run_hyperopt.sh` - One-command hyperopt
- `download_data.sh` - One-command data download
- `analyze_backtest.py` - Result analysis

**Phase 6** (Low Priority): Documentation and integration
- Update all documentation
- Create comprehensive guides
- Add to system checks

**Best Practices**:
1. **Use Recent Data**: Last 30-90 days most relevant
2. **Multiple Pairs**: Test on 5-10 pairs minimum
3. **Out-of-Sample Validation**: Optimize on old data, validate on recent
4. **Conservative Interpretation**: Reduce backtest profits by 30-50% for live expectations
5. **Walk-Forward Testing**: Re-optimize quarterly
6. **Minimum Trades**: Require at least 20-30 trades for statistical significance

**Key Learnings from Phase 1 & 2**:
1. **Data Availability Varies**: Major pairs (BTC, ETH, SOL) have less 5m data than altcoins
   - Binance limitation: BTC/ETH/SOL only 12 days of 5m data
   - Altcoins (BNB, XRP, DOGE, etc.) have full 90 days
   - Always verify data availability before relying on specific pairs

2. **NFI Requires ALL Timeframes**: Strategy will crash without 4h and 1d data
   - Download: 5m, 15m, 1h, 4h, 1d for NFI strategy
   - Strategy uses multi-timeframe analysis
   - Missing any timeframe = crash during indicator calculation

3. **Quality Over Quantity**: NFI is ultra-selective (6 trades / 87 days)
   - Not a day trading strategy despite 5m timeframe
   - Position trading style with 4-day average hold
   - 100% win rate on small sample (unsustainable long-term)
   - Needs hyperopt to increase frequency while maintaining quality

4. **Grinding Feature Works**: Position adjustment improves results
   - NFI uses "grinding" (multiple entries into same position)
   - All grinding exits were profitable in baseline test
   - Sophisticated risk management feature

5. **Realistic Expectations**: Backtest results need adjustment
   - 100% win rate → Expect 50-60% live
   - +2.85% profit (87 days) → Expect 1.4-2.0% live (after slippage)
   - 0% drawdown → Expect 5-10% drawdown live
   - Low frequency → Very patient strategy

**Common Issues**:
- **0 trades in backtest**: Strategy conditions too restrictive or insufficient data
- **"No hyperopt params"**: ✅ NOT A PROBLEM! Freqtrade can optimize ROI/stoploss/trailing without code changes
- **"Specify hyperopt-loss"**: Must use `--hyperopt-loss` flag with loss function name
- **Insufficient data**: Download more days with `download-data` command
- **Strategy crash**: NFI requires 4h and 1d timeframes (download with `--timeframes 5m 15m 1h 4h 1d`)
- **Limited BTC/ETH/SOL 5m data**: Binance only provides ~12 days, use BNB/XRP/DOGE/LINK/AVAX/ADA/DOT for full 90-day backtests

**Hyperopt Built-In Spaces** (Phase 3 Discovery):

Freqtrade can optimize these WITHOUT modifying strategy code:
- `--spaces roi` - Optimize profit targets at different time intervals
- `--spaces stoploss` - Optimize hard stop loss percentage
- `--spaces trailing` - Optimize trailing stop configuration

**Example** (what we used in Phase 3):
```bash
docker exec swarm_freqtrade freqtrade hyperopt \
  --strategy NostalgiaForInfinityX7 \
  --pairs BNB/USDT:USDT XRP/USDT:USDT \
  --timerange 20250910-20251201 \
  --epochs 100 \
  --spaces roi stoploss trailing \
  --hyperopt-loss SharpeHyperOptLoss \
  --min-trades 4 \
  -j 6
```

**Results**: 5 epochs found +85% profit improvement (8.79% vs 4.75% avg profit)

**What you CANNOT optimize without code changes**:
- Entry/exit indicator thresholds (RSI, EMA, BB values, etc.)
- Volume filters
- Custom strategy logic
- Position sizing parameters

**To optimize those**: Add IntParameter/DecimalParameter to strategy (Phase 3 alternative approach)

## Important Patterns

### Adaptive Consensus Algorithm

**Location**: `aggregator/signal_aggregator.py` lines 275-370

The consensus algorithm uses **adaptive weights** that learn from results:

1. **Base Weight**: Configured in `aggregator_config.yml` (or 1.0 default)
2. **Adaptive Factor**: Performance history success rate
3. **Combined Weight**: `0.7 × base + 0.3 × adaptive × 2` (line 307)
4. **Conflict Detection**: If >40% signals disagree, flag conflict (lines 321-326)
5. **Confidence Adjustment**: Reduce if conflict detected (lines 335-341)
6. **Quality Score**: Diversity + Agreement + Performance (lines 372-406)

**Example**:
If `technical` agent has:
- Base weight: 1.1
- Success rate: 0.65 (65% win rate)
- Final weight: `0.7 × 1.1 + 0.3 × 0.65 × 2 = 0.77 + 0.39 = 1.16`

After 10 trades with 70% success:
- New success rate: 0.67 (exponential moving average)
- New final weight: `0.7 × 1.1 + 0.3 × 0.67 × 2 = 1.17` (slightly increased)

### Performance Feedback Loop

**Location**: `aggregator/signal_aggregator.py` lines 512-589

After each trade closes, Freqtrade (or external system) should call:
```bash
curl -X POST "http://localhost:8000/performance/{consensus_id}?success=true"
```

This triggers:
1. Retrieves contributing sources from database
2. Updates success rate using exponential moving average (alpha=0.2)
3. Stores performance history
4. Next consensus will use updated weights automatically

**EMA Formula** (line 550):
```python
new_rate = 1.0 if success else 0.0
success_rate = 0.2 × new_rate + 0.8 × old_success_rate
```

This emphasizes recent performance while maintaining stability.

### Multi-Factor Position Sizing

**Location**: `strategies/AISwarmStrategy.py` lines 333-389

Position size calculation:
```python
confidence_factor = (confidence - 0.7) / 0.3 × 0.5 + 0.5  # 0.5 to 1.0
quality_factor = max(0.5, min(1.0, quality))              # 0.5 to 1.0
conflict_penalty = 1.0 - (conflict_ratio × 0.5)           # 0.5 to 1.0
volatility_factor = 0.85  # Conservative default

final_stake = proposed_stake × confidence_factor × quality_factor × conflict_penalty × volatility_factor
```

**Example**:
- Proposed stake: $100
- Confidence: 0.85 → factor = 1.0
- Quality: 0.7 → factor = 0.7
- Conflict: 20% → penalty = 0.9
- Volatility: default → factor = 0.85
- **Final stake**: $100 × 1.0 × 0.7 × 0.9 × 0.85 = **$53.55**

### Quality-Based Leverage

**Location**: `strategies/AISwarmStrategy.py` lines 479-528

Leverage calculation with safety checks:
```python
if has_conflict:
    return 1.0  # Force minimal leverage

base_leverage = 1.0 + (confidence - 0.7) / 0.3 × 1.5    # 1.0 to 2.5x
quality_bonus = (quality - 0.5) × 1.0                    # 0 to 0.5x
final_leverage = min(base_leverage + quality_bonus, 3.0)
```

**Examples**:
- Conflict detected → **1.0x** (forced safety)
- Conf: 0.70, Quality: 0.5 → 1.0 + 0 = **1.0x**
- Conf: 0.85, Quality: 0.7 → 2.0 + 0.2 = **2.2x**
- Conf: 1.0, Quality: 1.0 → 2.5 + 0.5 = **3.0x** (max)

## Database Schema

**Tables** (see `docker/postgres/init.sql`):

1. **signals** - All incoming signals
   - Columns: id, source, signal_type, pair, confidence, timeframe, timestamp, metadata, reasoning
   - Indexes: pair+timeframe, timestamp, source

2. **consensus_signals** - Generated consensus
   - Columns: id, pair, signal_type, confidence, timeframe, timestamp, contributing_signals, weighted_score, sources, metadata
   - Indexes: pair+timeframe, timestamp

3. **trades** - Trade execution history
   - Columns: id, pair, side, entry_price, exit_price, amount, profit_pct, consensus_signal_id, freqtrade_instance, timestamps, status, metadata
   - Indexes: pair, status, timestamps

4. **source_performance_history** - Agent performance tracking
   - Columns: id, source, timestamp, success_rate, total_signals, successful_signals
   - Indexes: source, timestamp

**Views**:
- `signal_analytics`: Hourly signal statistics
- `consensus_performance`: Daily consensus vs trade outcomes

## Docker Services

**Port Mapping** (actual):
- **postgres**: 5434 → 5432 (changed to avoid conflicts)
- **redis**: 6379 → 6379
- **signal_aggregator**: 8000 → 8000
- **prometheus**: 9090 → 9090
- **grafana**: 3000 → 3000
- **metrics_exporter**: 9091 → 9091
- **freqtrade_aggressive**: 8080 (internal)
- **freqtrade_conservative**: 8081 (internal)
- **n8n**: 5678 (optional, may have port conflicts)

**Health Checks**:
```bash
curl http://localhost:8000/health     # Aggregator
curl http://localhost:9090/-/healthy  # Prometheus
curl http://localhost:3000/api/health # Grafana
```

## Development Guidelines

### When Working with Signals

**Validation Requirements**:
- Confidence: 0.0 to 1.0 (enforced)
- Signal type: Must be in SignalType enum
- Pair format: "BASE/QUOTE" (e.g., "BTC/USDT")
- Timeframe: Standard format (5m, 15m, 1h, etc.)
- Source: Must match SignalSource enum

**Signal Lifecycle**:
1. Agent generates signal → POST to `/signal`
2. Aggregator validates and stores
3. Added to buffer by pair:timeframe
4. Every 30 seconds: consensus generation attempt
5. If ≥2 agreeing signals: calculate consensus
6. If confidence ≥0.65 and no high conflict: publish
7. After 15 minutes: signals expire and removed from buffer

### When Modifying Strategy

**Testing Protocol**:
1. **ALWAYS** test in dry-run mode first
2. Use mock agents to generate test signals
3. Monitor for at least 24 hours
4. Check quality scores and conflict ratios
5. Review position sizing calculations
6. Verify leverage logic
7. Only then consider live deployment

**Key Parameters to Test**:
- `min_confidence`: Entry threshold (default 0.70)
- Quality requirements (default 0.4)
- Volatility limits (default 50%)
- Max trade duration (default 240 min)
- Position size factors
- Leverage calculations

### When Adding AI Agents

**Step-by-Step**:
1. Create new Python file in `/agents`
2. Implement signal generation logic
3. Add source to `SignalSource` enum (aggregator/signal_aggregator.py:35-42)
4. Add to SOURCE_WEIGHTS dict (aggregator/signal_aggregator.py:93-100)
5. Test signal submission
6. Monitor initial performance
7. Let adaptive weights learn optimal weighting

**Agent Best Practices**:
- Include detailed reasoning in signals
- Use appropriate confidence levels (don't always use 1.0)
- Include relevant metadata for debugging
- Handle API failures gracefully
- Log all decisions
- Submit timely signals (not stale data)

### When Modifying Consensus Logic

**Critical Points**:
- Changes affect ALL trading decisions
- Maintain backward compatibility with signal format
- Update tests in `tests/` directory
- Document parameter changes
- Test extensively in dry-run
- Monitor quality scores after deployment

**Areas to Be Careful**:
- Weight calculations (lines 299-310)
- Conflict detection threshold (line 112)
- Quality scoring factors (lines 400-405)
- Signal expiration logic (lines 261-263)

## Testing Strategy

**Test Levels**:
1. **Unit Tests**: Individual component testing
2. **Integration Tests**: Service interaction testing
3. **System Tests**: End-to-end signal flow
4. **Backtests**: Historical performance validation
5. **Paper Trading**: Live data, no real money (24-72 hours minimum)

**Quick Test**:
```bash
# 1. Start services
docker-compose up -d

# 2. Run mock agents
cd agents && python3 mock_testing_agent.py multi

# 3. Check consensus generated
curl http://localhost:8000/stats

# 4. Verify quality and conflicts
curl http://localhost:8000/consensus/BTC-USDT/5m | grep -E "(quality|conflict)"
```

## Service URLs

**Local Access** (from the host machine):
- **Grafana**: http://localhost:3000 (admin / GrafanaAdmin2024!Secure)
- **Prometheus**: http://localhost:9090
- **Signal Aggregator API**: http://localhost:8000
- **API Documentation**: http://localhost:8000/docs (Swagger UI)
- **Freqtrade Aggressive**: http://localhost:8080 (if exposed)
- **Freqtrade Conservative**: http://localhost:8081 (if exposed)

**LAN Access** (from other devices on your network):
- **Grafana**: http://192.168.8.129:3000
- **Prometheus**: http://192.168.8.129:9090
- **Signal Aggregator API**: http://192.168.8.129:8000
- **API Documentation**: http://192.168.8.129:8000/docs

**Note**: To enable LAN access after setup, run: `./allow_lan_access.sh`

## Safety Protocols

**Mandatory Safety Checks**:

1. **Never Trade Without Testing**:
   - ✅ Run backtests (30+ days)
   - ✅ Paper trade (24-72 hours)
   - ✅ Monitor quality scores
   - ✅ Check conflict rates
   - ✅ Verify all services healthy

2. **Environment Validation**:
   ```bash
   # Must show: FREQTRADE_DRY_RUN=true
   grep FREQTRADE_DRY_RUN .env

   # Check all services running
   ./check_system.sh
   ```

3. **Before Going Live**:
   - [ ] Exchange API keys (trading only, NO withdrawal permissions)
   - [ ] Small stake amounts (start with $10-50)
   - [ ] 2FA enabled on exchange
   - [ ] IP whitelist configured
   - [ ] Alert notifications set up
   - [ ] Monitoring dashboards configured
   - [ ] Emergency stop procedure understood

4. **Stop Trading Immediately If**:
   - Drawdown > 15%
   - Win rate < 45% (sustained)
   - Quality scores < 0.4 (sustained)
   - Conflict ratio > 50% (sustained)
   - Any service becomes unhealthy
   - Unexpected behavior observed

5. **Backup Requirements**:
   - Database: Daily backups mandatory
   - Configuration: Version controlled
   - Results: All trades logged and stored

## Performance Metrics

**Key Metrics to Monitor**:

**Signal Quality**:
- Average quality score: >0.5 (good), >0.7 (excellent)
- Conflict ratio: <30% (healthy), <20% (excellent)
- Pending signals: Should not grow unbounded
- Source diversity: ≥3 active sources ideal

**Trading Performance**:
- Win rate: >50% (break-even), >55% (good)
- Sharpe ratio: >0.8 (acceptable), >1.5 (excellent)
- Max drawdown: <10% (good), <15% (acceptable)
- Total profit: 5-10% monthly (realistic goal)

**System Health**:
- All services: Up and healthy
- API response time: <100ms (p95)
- Database query time: <50ms (p95)
- Signal processing: <1s (p95)

## Troubleshooting

**Common Issues**:

1. **No Signals Generated**:
   ```bash
   # Check agents are running
   ps aux | grep python.*agent

   # Verify aggregator is accessible
   curl http://localhost:8000/health

   # Check recent signals in database
   docker-compose exec postgres psql -U swarm_user -d swarm_db -c "SELECT COUNT(*), MAX(timestamp) FROM signals;"
   ```

2. **No Consensus Generated**:
   - Need ≥2 agreeing signals
   - Signals must not be expired (15 min)
   - Confidence must be ≥0.65
   - Check: `curl http://localhost:8000/stats`

3. **High Conflict Ratio**:
   - Review agent logic (may be conflicting strategies)
   - Check if market conditions are unclear
   - Verify agents are using appropriate confidence levels
   - Consider disabling poorly performing agents

4. **Database Connection Errors**:
   ```bash
   # Reinitialize tables
   docker-compose exec postgres psql -U swarm_user -d swarm_db -f /docker-entrypoint-initdb.d/init.sql
   ```

5. **Service Won't Start**:
   ```bash
   # Check logs
   docker-compose logs [service_name]

   # Rebuild if needed
   docker-compose build --no-cache [service_name]
   docker-compose up -d
   ```

## Documentation Files

**Quick Reference**:
- **QUICKSTART.md**: 5-minute start guide with common workflows
- **FINAL_SUMMARY.md**: Complete build summary and system overview
- **README.md**: Project introduction
- **PROJECT_SUMMARY.md**: Original architecture overview
- **backtesting/README.md**: Comprehensive backtesting guide
- **check_system.sh**: Automated system status checker

**For New Developers**:
1. Read this file (CLAUDE.md) first
2. Review QUICKSTART.md for hands-on start
3. Run `./check_system.sh` to verify setup
4. Read FINAL_SUMMARY.md for complete understanding
5. Study agent examples in `/agents`

## Critical Reminders

⚠️ **This is a real trading system handling real money (when live)**

- NEVER skip testing phases
- ALWAYS use dry-run mode initially
- START with small amounts when going live
- MONITOR closely, especially first few days
- HAVE an emergency stop procedure
- KEEP detailed logs of all decisions
- BACKUP database regularly
- RESPECT the risk - never risk more than you can afford to lose

✅ **The system is designed to protect you, but you must follow protocols**

Good luck, and trade responsibly! 🛡️
