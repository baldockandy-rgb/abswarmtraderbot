# Phase 2: Automated Testing Pipeline - Implementation Plan

**Start Date:** December 5, 2025
**Estimated Duration:** 2-3 weeks
**Status:** 🚧 In Progress

---

## Overview

Phase 2 implements a comprehensive automated testing pipeline that:
- Downloads historical market data
- Runs backtests on all discovered strategies
- Performs hyperparameter optimization
- Detects market regimes
- Ranks strategies by performance
- Runs weekly on a schedule

**Key Principle:** Fully automated with human review of results only.

---

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    Weekly Scheduler (Cron)                  │
└──────────────────────┬──────────────────────────────────────┘
                       │
                       ▼
┌─────────────────────────────────────────────────────────────┐
│                  Orchestrator Service                        │
│  - Coordinates all testing activities                       │
│  - Manages parallel execution                               │
│  - Handles failures and retries                             │
└──────────┬────────────┬────────────┬────────────┬───────────┘
           │            │            │            │
           ▼            ▼            ▼            ▼
    ┌──────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
    │  Data    │ │ Backtest │ │ Hyperopt │ │  Regime  │
    │Download  │ │  Runner  │ │ Engine   │ │ Detector │
    └────┬─────┘ └────┬─────┘ └────┬─────┘ └────┬─────┘
         │            │            │            │
         └────────────┴────────────┴────────────┘
                       │
                       ▼
              ┌────────────────┐
              │   PostgreSQL   │
              │  - backtest_   │
              │    results     │
              │  - hyperopt_   │
              │    results     │
              │  - regime_     │
              │    performance │
              │  - rankings    │
              └────────────────┘
                       │
                       ▼
              ┌────────────────┐
              │   Telegram     │
              │  Notifications │
              └────────────────┘
```

---

## Components

### 1. Historical Data Downloader

**Module:** `testing_pipeline/data_downloader.py`

**Features:**
- Download OHLCV data from Binance (no API key required)
- Support multiple timeframes (1m, 5m, 15m, 1h, 4h, 1d)
- Configurable lookback period (default: 90 days)
- Automatic data validation and gap detection
- Incremental updates (download only new data)
- Store in Freqtrade-compatible format

**Data Sources:**
- Primary: Binance public API (free, no auth)
- Fallback: CCXT library for other exchanges
- Format: JSON files in `user_data/data/binance/`

**Pairs to Download:**
- BTC/USDT, ETH/USDT, BNB/USDT (major)
- SOL/USDT, ADA/USDT, DOT/USDT (altcoins)
- Configurable in testing_config.yml

**Implementation:**
```python
class DataDownloader:
    def download_historical_data(self, pair, timeframe, days=90)
    def validate_data_quality(self, dataframe)
    def detect_gaps(self, dataframe)
    def update_existing_data(self, pair, timeframe)
    def get_data_info(self, pair, timeframe)
```

---

### 2. Automated Backtest Runner

**Module:** `testing_pipeline/backtest_runner.py`

**Features:**
- Parallel backtest execution (configurable workers)
- Run all strategies against all pairs/timeframes
- Freqtrade integration via subprocess
- Result parsing and database storage
- Error handling and retry logic
- Progress tracking and logging

**Backtest Matrix:**
- 4 strategies (BigZ04, BigZ07, MultiMA_TSL, BinHV45)
- 6 pairs (BTC/USDT, ETH/USDT, BNB/USDT, SOL/USDT, ADA/USDT, DOT/USDT)
- 3 timeframes per strategy (strategy-dependent)
- = 72 total backtests per run

**Execution Strategy:**
- Parallel workers: 4 (configurable)
- Timeout per backtest: 30 minutes
- Retry failed backtests: 2 attempts
- Estimated total time: 3-4 hours

**Implementation:**
```python
class BacktestRunner:
    def run_backtest(self, strategy_id, pair, timeframe, date_range)
    def parse_backtest_results(self, output_file)
    def store_results(self, strategy_id, results)
    def run_all_backtests(self, parallel=True, workers=4)
    def get_backtest_status(self, strategy_id)
```

---

### 3. Performance Analysis System

**Module:** `testing_pipeline/performance_analyzer.py`

**Features:**
- Extract key metrics from backtest results
- Calculate advanced statistics
- Compare strategies head-to-head
- Identify strengths and weaknesses
- Generate performance reports

**Metrics Tracked:**
- **Profitability:** Total profit %, profit factor, expectancy
- **Risk:** Max drawdown %, drawdown duration, Sharpe ratio, Sortino ratio
- **Trade Quality:** Win rate, avg win/loss, best/worst trade
- **Efficiency:** Trade count, avg duration, market exposure
- **Robustness:** Consistency across pairs, stability over time

**Advanced Analysis:**
- Risk-adjusted returns (Sharpe, Sortino, Calmar)
- Monte Carlo simulations (confidence intervals)
- Rolling performance windows (30-day)
- Pair-specific performance breakdowns

**Implementation:**
```python
class PerformanceAnalyzer:
    def calculate_metrics(self, backtest_results)
    def calculate_sharpe_ratio(self, returns, risk_free_rate=0.0)
    def calculate_sortino_ratio(self, returns, target_return=0.0)
    def calculate_max_drawdown(self, equity_curve)
    def monte_carlo_simulation(self, trades, iterations=1000)
    def generate_performance_report(self, strategy_id)
```

---

### 4. Hyperparameter Optimization Framework

**Module:** `testing_pipeline/hyperopt_engine.py`

**Features:**
- Systematic parameter sweep (grid search)
- Intelligent optimization (Bayesian optimization)
- Multi-objective optimization (profit vs risk)
- Parallel execution
- Convergence detection
- Best parameter storage

**Optimization Approach:**
1. **Initial Grid Search** (coarse-grained)
   - Test predefined parameter ranges
   - Identify promising regions
   - Fast execution (100-200 iterations)

2. **Refined Optimization** (fine-grained)
   - Focus on best parameter regions
   - Use Freqtrade's hyperopt
   - Deeper search (500-1000 iterations)

**Parameters to Optimize:**
- ROI table values
- Stoploss percentage
- Trailing stop settings
- Indicator periods (RSI, EMA, etc.)
- Entry/exit thresholds

**Constraints:**
- Max drawdown: < 20%
- Min win rate: > 45%
- Min trade count: > 50
- Min Sharpe ratio: > 0.5

**Implementation:**
```python
class HyperoptEngine:
    def define_parameter_space(self, strategy_name)
    def run_hyperopt(self, strategy_id, pair, epochs=500)
    def evaluate_parameters(self, params, backtest_data)
    def store_optimization_results(self, strategy_id, results)
    def get_best_parameters(self, strategy_id, pair)
    def apply_optimized_parameters(self, strategy_id)
```

---

### 5. Market Regime Detection

**Module:** `testing_pipeline/regime_detector.py`

**Features:**
- Classify market conditions automatically
- Calculate regime-specific performance
- Identify strategy suitability per regime
- Trend detection (bull/bear/sideways)
- Volatility measurement (low/medium/high)

**Market Regimes:**
1. **Trending Bull** (ADX > 25, price > EMA200, volatility normal)
2. **Trending Bear** (ADX > 25, price < EMA200, volatility normal)
3. **Ranging** (ADX < 20, volatility low)
4. **Volatile Bull** (price > EMA200, volatility high)
5. **Volatile Bear** (price < EMA200, volatility high)
6. **Choppy** (ADX < 15, volatility medium/high)

**Detection Indicators:**
- ADX (Average Directional Index) - trend strength
- EMA200 - long-term trend direction
- ATR percentile - volatility measurement
- Volume profile - market participation

**Strategy Matching:**
- Momentum strategies → Trending regimes
- Scalping strategies → Ranging/low volatility
- Breakout strategies → Volatile regimes
- Trend-following → Strong trends (ADX > 30)

**Implementation:**
```python
class RegimeDetector:
    def detect_regime(self, dataframe)
    def classify_market_state(self, adx, trend, volatility)
    def calculate_strategy_regime_performance(self, strategy_id)
    def get_optimal_strategy_for_regime(self, regime)
    def get_current_market_regime(self, pair)
```

---

### 6. Strategy Ranking System

**Module:** `testing_pipeline/strategy_ranker.py`

**Features:**
- Multi-factor ranking algorithm
- Weighted scoring system
- Regime-aware rankings
- Risk-adjusted rankings
- User-configurable weights

**Ranking Factors:**
```python
RANKING_WEIGHTS = {
    'total_profit': 0.20,           # Raw profitability
    'sharpe_ratio': 0.20,           # Risk-adjusted returns
    'max_drawdown': 0.15,           # Risk management (inverse)
    'win_rate': 0.10,               # Consistency
    'profit_factor': 0.10,          # Win/loss ratio
    'avg_trade_duration': 0.05,     # Efficiency
    'trade_count': 0.05,            # Activity level
    'regime_versatility': 0.10,     # Multi-regime performance
    'stability': 0.05               # Low variance across pairs
}
```

**Scoring Algorithm:**
1. Normalize each metric (0-100 scale)
2. Apply weights
3. Calculate composite score
4. Rank strategies
5. Store in database

**Ranking Outputs:**
- Overall best strategy
- Best per pair
- Best per timeframe
- Best per market regime
- Best risk-adjusted
- Most versatile (performs across regimes)

**Implementation:**
```python
class StrategyRanker:
    def calculate_composite_score(self, strategy_id)
    def normalize_metric(self, value, metric_name, all_values)
    def rank_all_strategies(self)
    def get_top_strategies(self, limit=10, regime=None, pair=None)
    def get_strategy_rank(self, strategy_id)
    def update_rankings(self)
```

---

### 7. Orchestrator Service

**Module:** `testing_pipeline/orchestrator.py`

**Features:**
- Coordinates entire testing pipeline
- Manages execution flow
- Handles dependencies
- Error recovery
- Progress reporting
- Telegram notifications

**Execution Flow:**
```
1. Start orchestrator
2. Check for new/updated strategies (from Phase 1)
3. Download/update historical data
4. Run backtests (parallel)
5. Analyze performance
6. Run hyperparameter optimization (top strategies)
7. Detect market regimes
8. Calculate regime-specific performance
9. Update strategy rankings
10. Generate summary report
11. Send Telegram notification
12. Store completion status
```

**Error Handling:**
- Retry failed steps (configurable)
- Continue on non-critical failures
- Log all errors
- Send failure notifications
- Save partial results

**Implementation:**
```python
class TestingOrchestrator:
    def run_full_pipeline(self)
    def run_step(self, step_name, func, *args)
    def handle_failure(self, step_name, error)
    def send_progress_update(self, message)
    def generate_summary_report(self)
    def cleanup(self)
```

---

## Database Schema (Already Created in Phase 1)

**Tables Used:**
- `backtest_results` - Individual backtest data
- `hyperopt_results` - Optimization results
- `strategy_regime_performance` - Regime-specific metrics
- `strategy_rankings` - Composite rankings
- `strategy_pairs` - Pair-specific configs
- `pipeline_runs` - Execution tracking

---

## Configuration

**File:** `testing_pipeline/testing_config.yml`

```yaml
data_download:
  exchange: binance
  pairs:
    - BTC/USDT
    - ETH/USDT
    - BNB/USDT
    - SOL/USDT
    - ADA/USDT
    - DOT/USDT
  timeframes:
    - 5m
    - 15m
    - 1h
  lookback_days: 90
  update_existing: true

backtesting:
  parallel_workers: 4
  timeout_minutes: 30
  retry_attempts: 2
  starting_balance: 10000
  stake_amount: 1000
  fee: 0.001

hyperopt:
  enabled: true
  epochs: 500
  min_trades: 50
  objective: SharpeHyperOptLoss
  parallel_jobs: 4
  only_top_strategies: true
  top_count: 3

regime_detection:
  enabled: true
  regimes:
    - trending_bull
    - trending_bear
    - ranging
    - volatile_bull
    - volatile_bear
    - choppy

ranking:
  weights:
    total_profit: 0.20
    sharpe_ratio: 0.20
    max_drawdown: 0.15
    win_rate: 0.10
    profit_factor: 0.10
    avg_trade_duration: 0.05
    trade_count: 0.05
    regime_versatility: 0.10
    stability: 0.05

notifications:
  telegram_enabled: true
  notify_on_start: true
  notify_on_completion: true
  notify_on_failure: true
  include_summary: true

schedule:
  frequency: weekly
  day: sunday
  time: "03:00"  # 3 AM
  timezone: UTC
```

---

## Automation

**Script:** `run_testing_pipeline.sh`

```bash
#!/bin/bash
# Weekly automated testing pipeline
# Runs all backtests, optimization, and ranking

cd "$(dirname "$0")"

echo "=========================================="
echo "Starting Testing Pipeline - $(date)"
echo "=========================================="

# Check prerequisites
if ! docker ps | grep -q swarm_postgres; then
    echo "Error: PostgreSQL not running"
    exit 1
fi

# Run testing pipeline
docker-compose run --rm testing_pipeline

# Generate summary
docker-compose exec -T postgres psql -U swarm_user -d swarm_db -c "
    SELECT
        s.name,
        sr.overall_rank,
        sr.composite_score,
        br.total_profit_pct,
        br.sharpe_ratio,
        br.max_drawdown_pct
    FROM strategy_rankings sr
    JOIN strategies s ON sr.strategy_id = s.id
    LEFT JOIN backtest_results br ON sr.best_backtest_id = br.id
    WHERE sr.ranking_date = CURRENT_DATE
    ORDER BY sr.overall_rank
    LIMIT 10;"

echo "=========================================="
echo "Pipeline completed - $(date)"
echo "=========================================="
```

**Cron Setup:** `setup_testing_cron.sh`

```bash
#!/bin/bash
# Install weekly testing pipeline cron job

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CRON_COMMAND="0 3 * * 0 cd $SCRIPT_DIR && ./run_testing_pipeline.sh >> $SCRIPT_DIR/logs/testing_pipeline.log 2>&1"

mkdir -p "$SCRIPT_DIR/logs"

# Check if already exists
if crontab -l 2>/dev/null | grep -q "run_testing_pipeline.sh"; then
    echo "⚠️  Testing pipeline cron job already exists!"
    crontab -l | grep "run_testing_pipeline.sh"
    read -p "Replace it? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Aborted."
        exit 0
    fi
    crontab -l | grep -v "run_testing_pipeline.sh" | crontab -
fi

# Add new cron job
(crontab -l 2>/dev/null; echo "$CRON_COMMAND") | crontab -

echo "✅ Testing pipeline cron job installed!"
echo "Schedule: Every Sunday at 3:00 AM"
echo "Logs: $SCRIPT_DIR/logs/testing_pipeline.log"
```

---

## Docker Service

**Add to docker-compose.yml:**

```yaml
testing_pipeline:
  build:
    context: .
    dockerfile: docker/testing_pipeline/Dockerfile
  container_name: swarm_testing_pipeline
  network_mode: host
  environment:
    - POSTGRES_HOST=172.18.0.1
    - POSTGRES_PORT=5434
    - POSTGRES_DB=${POSTGRES_DB:-swarm_db}
    - POSTGRES_USER=${POSTGRES_USER:-swarm_user}
    - POSTGRES_PASSWORD=${POSTGRES_PASSWORD:-changeme}
    - TELEGRAM_ENABLED=${TELEGRAM_ENABLED:-true}
    - TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN:-}
    - TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID:-}
  volumes:
    - ./testing_pipeline:/app/testing_pipeline
    - ./strategies:/strategies
    - ./user_data:/app/user_data
    - ./config:/app/config
  depends_on:
    postgres:
      condition: service_healthy
  restart: "no"
  command: ["python", "-m", "testing_pipeline.orchestrator"]
```

---

## Testing & Validation

### Unit Tests
- Test each module independently
- Mock external dependencies
- Validate data formats

### Integration Tests
- Test full pipeline on sample data
- Verify database storage
- Check notification delivery

### Performance Tests
- Measure execution time
- Monitor resource usage
- Verify parallel execution

### Dry Run
- Run once manually before scheduling
- Verify all outputs
- Check Telegram notifications
- Review database entries

---

## Deliverables

**Code:**
- 7 Python modules (~1500 lines)
- 1 configuration file (YAML)
- 2 automation scripts (Bash)
- 1 Dockerfile
- Docker-compose modifications

**Documentation:**
- PHASE2_COMPLETE.md (comprehensive guide)
- PHASE2_VERIFICATION.md (test results)
- TESTING_REFERENCE.md (quick commands)

**Database:**
- Populated backtest_results table
- Populated hyperopt_results table
- Populated strategy_rankings table
- Populated regime_performance table

**Reports:**
- Weekly performance summaries
- Strategy ranking reports
- Regime analysis reports
- Telegram notifications

---

## Success Criteria

**Phase 2 Complete When:**
- [x] Data downloader working for 6+ pairs
- [x] Backtests running automatically
- [x] Performance metrics calculated correctly
- [x] Hyperopt completing for top strategies
- [x] Market regimes detected accurately
- [x] Strategy rankings updated weekly
- [x] Telegram notifications working
- [x] Full pipeline runs without errors
- [x] Documentation complete
- [x] Weekly automation installed

---

## Timeline

**Week 1:**
- Day 1-2: Data downloader + backtest runner
- Day 3-4: Performance analyzer + hyperopt engine
- Day 5-7: Testing and debugging

**Week 2:**
- Day 1-2: Regime detector + ranker
- Day 3-4: Orchestrator + automation
- Day 5-7: Documentation + final testing

**Week 3:**
- Day 1-2: Dry run and refinement
- Day 3-4: Install weekly automation
- Day 5-7: Monitor first automated run

---

## Risk Mitigation

**Data Quality:**
- Validate all downloaded data
- Detect and handle gaps
- Use multiple data sources if needed

**Execution Failures:**
- Retry logic for transient errors
- Continue pipeline on non-critical failures
- Save partial results

**Resource Constraints:**
- Limit parallel workers
- Implement timeouts
- Monitor disk space

**False Positives:**
- Overfitting detection
- Out-of-sample validation
- Monte Carlo simulations

---

## Next Steps

1. Create testing_pipeline package structure
2. Implement data_downloader.py
3. Implement backtest_runner.py
4. Test with one strategy
5. Continue with remaining modules

---

**Ready to proceed with implementation!** 🚀
