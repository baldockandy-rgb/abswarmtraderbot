# AI Swarm Trading Bot - Backtesting & Optimization

This directory contains tools for backtesting and optimizing the AI Swarm Trading Strategy.

## 📁 Files

- **backtest_runner.py** - Main backtesting script
- **parameter_optimizer.py** - Automated parameter optimization
- **backtest_config.json** - Configuration for backtesting
- **data/** - Historical price data (downloaded)
- **results/** - Backtest and optimization results
- **reports/** - Generated charts and analysis

## 🚀 Quick Start

### 1. Download Historical Data

```bash
cd backtesting
python3 backtest_runner.py
```

This will automatically download 30 days of historical data for configured pairs.

### 2. Run a Simple Backtest

```python
from backtest_runner import BacktestRunner

runner = BacktestRunner()

# Download data
runner.download_historical_data(
    pairs=["BTC/USDT", "ETH/USDT"],
    timeframe="5m",
    days=30
)

# Run backtest
results = runner.run_backtest(
    pairs=["BTC/USDT", "ETH/USDT"],
    timeframe="5m",
    stake_amount=100.0,
    max_open_trades=3
)

print(results)
```

### 3. Run Parameter Optimization

```bash
python3 parameter_optimizer.py
```

This will test multiple parameter combinations and identify optimal settings.

## 📊 Understanding Results

### Key Metrics

- **Total Profit %**: Overall profit/loss percentage
- **Win Rate**: Percentage of winning trades
- **Sharpe Ratio**: Risk-adjusted returns (higher is better)
- **Max Drawdown**: Largest peak-to-trough decline
- **Avg Trade Duration**: Average time in position
- **Profit Factor**: Gross profits / Gross losses

### Result Interpretation

**Good Performance:**
- Total Profit > 5%
- Win Rate > 50%
- Sharpe Ratio > 1.0
- Max Drawdown < 15%

**Warning Signs:**
- Win Rate < 45%
- Max Drawdown > 20%
- Sharpe Ratio < 0.5
- Very few trades (<10)

## 🔧 Advanced Usage

### Custom Timerange

```python
# Test specific date range
results = runner.run_backtest(
    pairs=["BTC/USDT"],
    timerange="20240101-20240131",  # January 2024
    timeframe="5m"
)
```

### Different Timeframes

```python
# Test on 15-minute candles
results = runner.run_backtest(
    pairs=["BTC/USDT"],
    timeframe="15m",
    days=60
)
```

### Multiple Pairs

```python
pairs = [
    "BTC/USDT", "ETH/USDT", "SOL/USDT",
    "BNB/USDT", "XRP/USDT", "ADA/USDT"
]

results = runner.run_backtest(
    pairs=pairs,
    max_open_trades=5,
    stake_amount=100.0
)
```

## 🎯 Optimization

### Parameter Grid

The optimizer tests combinations of:

**Signal Aggregator:**
- `min_consensus_confidence`: 0.60 - 0.75
- `min_agreeing_signals`: 2 - 4
- `conflict_threshold`: 0.3 - 0.5

**Strategy:**
- `min_signal_quality`: 0.3 - 0.5
- `max_volatility_pct`: 30 - 60

**Risk Management:**
- `stake_multiplier`: 0.5 - 1.0
- `max_leverage`: 1.0 - 3.0

### Running Optimization

```python
from parameter_optimizer import ParameterOptimizer

optimizer = ParameterOptimizer()

# Run sweep
results_df = optimizer.run_parameter_sweep(
    pairs=["BTC/USDT", "ETH/USDT"],
    timeframe="5m",
    max_tests=20
)

# Analyze results
analysis = optimizer.analyze_results(results_df)

# Get optimal config
optimal = optimizer.generate_optimal_config(analysis)
```

## 📈 Visualization

### Generate Trade Plots

```python
# After running backtest
runner.generate_backtest_report(
    results_file="./backtest_results_20240115.json",
    output_dir="./reports"
)
```

This creates:
- Entry/exit points on price chart
- Profit/loss distribution
- Trade duration histogram
- Cumulative returns curve

## ⚠️ Important Notes

### Backtest Limitations

1. **No Guarantee of Future Performance**: Past results ≠ future results
2. **Slippage Not Simulated**: Real trading has more slippage
3. **No Signal Replay**: Cannot replay actual AI signals from past
4. **Market Conditions Change**: Strategies that worked may stop working

### Best Practices

1. **Use Recent Data**: Test on last 30-90 days
2. **Multiple Timeframes**: Test on 5m, 15m, 1h
3. **Different Market Conditions**: Include bull, bear, and ranging markets
4. **Walk-Forward Testing**: Test on out-of-sample data
5. **Conservative Estimates**: Reduce backtest profits by 30-50%

### Signal Simulation

Since the strategy relies on AI agent signals, backtesting has limitations:

- **Without Real Signals**: Tests rely on technical indicators only
- **For Realistic Testing**: Need to replay actual historical signals
- **Recommendation**: Use short recent periods where you have real signal history

## 🔄 Workflow

### Recommended Testing Workflow

1. **Download Data**: Last 30 days, 5m timeframe
2. **Initial Backtest**: Default parameters
3. **Parameter Sweep**: Test variations (20-50 combinations)
4. **Analyze Results**: Identify best parameters
5. **Validation Test**: Test optimal config on different time period
6. **Paper Trade**: Test in real-time with dry-run
7. **Live Deploy**: Start with small amounts

### Example Complete Workflow

```bash
# 1. Download data
python3 backtest_runner.py

# 2. Run optimization
python3 parameter_optimizer.py

# 3. Check results
cd results
cat optimal_config_YYYYMMDD.json

# 4. Update strategy with optimal parameters
# Edit strategies/AISwarmStrategy.py

# 5. Test in paper trading mode
# Set FREQTRADE_DRY_RUN=true in .env
docker-compose restart freqtrade_aggressive

# 6. Monitor for 24-48 hours
# Check Grafana dashboards

# 7. Go live with small stake
# Update .env and restart
```

## 📊 Result Analysis

### Viewing Results

```bash
# Latest backtest results
ls -lt results/*.csv | head -1

# View in pandas
python3 -c "import pandas as pd; df = pd.read_csv('results/parameter_sweep_*.csv'); print(df.describe())"
```

### Comparing Configurations

```python
import pandas as pd

df = pd.read_csv('results/parameter_sweep_20240115.csv')

# Sort by profit
best_by_profit = df.nlargest(10, 'total_profit_pct')
print(best_by_profit)

# Sort by Sharpe ratio
best_by_sharpe = df.nlargest(10, 'sharpe_ratio')
print(best_by_sharpe)

# Find consistent performers (high profit AND high Sharpe)
df['composite_score'] = df['total_profit_pct'] * 0.6 + df['sharpe_ratio'] * 0.4
best_overall = df.nlargest(10, 'composite_score')
print(best_overall)
```

## 🎓 Tips for Success

1. **Start Conservative**: Use lower leverage and fewer pairs
2. **Test Extensively**: Don't trust a single backtest
3. **Understand Metrics**: Know what each metric means
4. **Be Skeptical**: If it looks too good, it probably is
5. **Monitor Live**: Backtest ≠ live performance
6. **Keep Records**: Save all results for comparison
7. **Iterate Often**: Re-optimize monthly

## 🆘 Troubleshooting

### "No data available"
```bash
# Manually download data
freqtrade download-data --exchange binance --pairs BTC/USDT ETH/USDT --timeframes 5m --days 30
```

### "Strategy not found"
```bash
# Check strategy path
ls -la ../strategies/AISwarmStrategy.py

# Verify PYTHONPATH
export PYTHONPATH="${PYTHONPATH}:../strategies"
```

### "Insufficient data"
- Increase `days` parameter
- Check exchange has historical data
- Try different pairs

## 📚 Further Reading

- [Freqtrade Backtesting Docs](https://www.freqtrade.io/en/stable/backtesting/)
- [Hyperopt Documentation](https://www.freqtrade.io/en/stable/hyperopt/)
- [Strategy Optimization Guide](https://www.freqtrade.io/en/stable/strategy-optimization/)
