# Automation Framework

**Status**: ✅ **PRODUCTION READY**

Comprehensive automation framework for AI Swarm Trading Bot with weekly backtesting, monthly hyperopt optimization, and multi-channel alerting.

---

## 🚀 Quick Start

### 1. Install Automated Tasks

```bash
cd /home/amdb/Desktop/abswarmtraderbot/automation
./setup_cron.sh
```

This installs:
- **Weekly Backtest**: Every Monday at 2:00 AM
- **Monthly Hyperopt**: 1st of each month at 3:00 AM

### 2. Manual Execution

**Run Weekly Backtest**:
```bash
python3 pipelines/weekly_backtest.py
```

**Run Monthly Hyperopt**:
```bash
python3 pipelines/monthly_hyperopt.py          # Manual approval
python3 pipelines/monthly_hyperopt.py --auto-apply  # Auto-apply if improved
```

### 3. View Results

**Latest Reports**:
```bash
# Weekly backtest reports
ls -lt reports/generated/backtest_report_*.html | head -5

# Monthly hyperopt reports
ls -lt reports/generated/hyperopt_report_*.html | head -5

# Open latest in browser
xdg-open $(ls -t reports/generated/backtest_report_*.html | head -1)
```

**Logs**:
```bash
# Real-time weekly log
tail -f reports/weekly_backtest.log

# Real-time monthly log
tail -f reports/monthly_hyperopt.log

# Cron execution logs
tail -f reports/weekly_backtest_cron.log
tail -f reports/monthly_hyperopt_cron.log
```

**Archives**:
```bash
# View all archived results
ls -lt archive/

# View specific result (JSON)
cat archive/backtest_20251210_140000.json | jq

# Last 5 weekly results
ls -lt archive/backtest_*.json | head -5

# Last 5 monthly hyperopt results
ls -lt archive/hyperopt_*.json | head -5
```

---

## 📋 What's Included

### Core Modules (`core/`)

| Module | Purpose |
|--------|---------|
| `logger.py` | Centralized logging with rotation |
| `data_manager.py` | Historical data download & validation |
| `backtest_engine.py` | Backtest execution & analysis |
| `parameter_manager.py` | Hyperopt & parameter management |
| `backtest_runner.py` | High-level backtest interface |
| `report_generator.py` | HTML report generation |
| `alerter.py` | Multi-channel notifications |

### Automation Pipelines (`pipelines/`)

| Pipeline | Schedule | Duration | Purpose |
|----------|----------|----------|---------|
| `weekly_backtest.py` | Mon 2 AM | 5-10 min | Validate strategy performance |
| `monthly_hyperopt.py` | 1st @ 3 AM | 2-4 hours | Optimize parameters |

### Infrastructure

| File | Purpose |
|------|---------|
| `setup_cron.sh` | Install cron jobs |
| `config/automation.yml` | Configuration (optional) |
| `reports/` | HTML reports & logs |
| `archive/` | Historical results (JSON + HTML) |

---

## ⚙️ Configuration

### Default Settings

The system uses sensible defaults if `config/automation.yml` doesn't exist:

```yaml
strategy: NostalgiaForInfinityX7
pairs:
  - BNB/USDT:USDT
  - XRP/USDT:USDT
  - DOGE/USDT:USDT
  - LINK/USDT:USDT
  - AVAX/USDT:USDT
  - ADA/USDT:USDT
  - DOT/USDT:USDT
timeframes: [5m, 15m, 1h, 4h, 1d]
```

### Custom Configuration

Create `config/automation.yml` to customize:

```yaml
# Strategy & Pairs
strategy: YourStrategyName
pairs:
  - BTC/USDT:USDT
  - ETH/USDT:USDT

# Alert Thresholds
thresholds:
  min_win_rate: 45.0            # Below triggers warning
  min_profit_pct: -5.0          # Below triggers error
  max_drawdown_pct: 15.0        # Above triggers warning

# Hyperopt Settings
hyperopt:
  epochs: 100
  spaces: [roi, stoploss, trailing]
  loss_function: SharpeHyperOptLoss
  min_improvement_pct: 10.0     # Min improvement to apply

# Notifications (optional)
notifications:
  telegram:
    enabled: true
    bot_token: "YOUR_BOT_TOKEN"
    chat_id: "YOUR_CHAT_ID"

  email:
    enabled: true
    smtp_server: smtp.gmail.com
    smtp_port: 587
    username: "your@email.com"
    password: "your_app_password"
    from_address: "your@email.com"
    to_addresses:
      - "recipient@email.com"
```

---

## 🔔 Alert System

### Alert Levels

| Level | Channels | Trigger Example |
|-------|----------|-----------------|
| **INFO** | Log only | Routine operations |
| **SUCCESS** | Console + Log + Telegram | Backtest complete |
| **WARNING** | Console + Log + Telegram + Email | Win rate < 45% |
| **ERROR** | Console + Log + Telegram + Email | Negative profit |
| **CRITICAL** | All channels | Pipeline failure |

### Enable Notifications

**Telegram** (recommended):
1. Create bot via [@BotFather](https://t.me/botfather)
2. Get bot token (e.g., `123456:ABC-DEF...`)
3. Get chat ID (send message to bot, then visit `https://api.telegram.org/bot<TOKEN>/getUpdates`)
4. Add to `config/automation.yml`

**Email** (Gmail example):
1. Enable 2FA on Gmail account
2. Generate App Password (Account → Security → App Passwords)
3. Add credentials to `config/automation.yml`

---

## 📊 Weekly Backtest Pipeline

### What It Does

1. ✅ Downloads last 7 days of data
2. ✅ Runs backtest on configured pairs
3. ✅ Generates professional HTML report
4. ✅ Compares with previous week
5. ✅ Sends alerts if performance degraded
6. ✅ Archives results (keeps last 12 weeks)

### When It Runs

**Cron**: Every Monday at 2:00 AM

**Manual**:
```bash
python3 pipelines/weekly_backtest.py
```

### Output

- **Report**: `reports/generated/backtest_report_YYYYMMDD_HHMMSS.html`
- **JSON**: `archive/backtest_YYYYMMDD_HHMMSS.json`
- **Log**: `reports/weekly_backtest.log`

### Alert Triggers

- ✅ **Always**: Success notification with metrics
- ⚠️ Win rate < 45%
- ⚠️ Total profit < -5%
- ⚠️ Max drawdown > 15%
- ⚠️ Performance worse than previous week

---

## 🔧 Monthly Hyperopt Pipeline

### What It Does

1. ✅ Downloads 90 days of data
2. ✅ Runs hyperopt (100 epochs on 83 days)
3. ✅ Extracts optimal parameters
4. ✅ Validates on out-of-sample data (last 7 days)
5. ✅ Compares baseline vs optimized
6. ✅ Applies if improved (with approval)
7. ✅ Generates HTML report
8. ✅ Archives results (keeps last 6 months)

### When It Runs

**Cron**: 1st of each month at 3:00 AM

**Manual**:
```bash
# Manual approval mode (safe)
python3 pipelines/monthly_hyperopt.py

# Auto-apply mode (use with caution)
python3 pipelines/monthly_hyperopt.py --auto-apply
```

### Output

- **Report**: `reports/generated/hyperopt_report_YYYYMMDD_HHMMSS.html`
- **JSON**: `archive/hyperopt_YYYYMMDD_HHMMSS.json`
- **Log**: `reports/monthly_hyperopt.log`

### Improvement Criteria

Parameters are only applied if:
- ✅ Profit improved by ≥10%
- ✅ Drawdown increased by ≤5%

### Alert Triggers

- ✅ **Improved**: Success notification with metrics
- ⚠️ **No Improvement**: Warning with comparison
- ❌ **Failed**: Critical alert with error

---

## 🛠️ Troubleshooting

### Pipeline Not Running

**Check cron is installed**:
```bash
crontab -l
```

**Check logs**:
```bash
tail -f reports/weekly_backtest_cron.log
tail -f /var/log/syslog | grep CRON
```

**Re-install cron**:
```bash
./setup_cron.sh
```

### Data Download Fails

**Check Freqtrade container**:
```bash
docker ps | grep swarm_freqtrade
docker logs swarm_freqtrade
```

**Test manually**:
```bash
docker exec swarm_freqtrade freqtrade download-data \
  --exchange binance --trading-mode futures \
  --pairs BTC/USDT:USDT --timeframes 5m --days 1
```

### Backtest Fails

**List available strategies**:
```bash
docker exec swarm_freqtrade freqtrade list-strategies
```

**Check strategy errors**:
```bash
docker exec swarm_freqtrade freqtrade backtesting \
  --strategy NostalgiaForInfinityX7 --pairs BTC/USDT:USDT \
  --timerange 20251203-20251210
```

### No Alerts Received

**Test Telegram**:
```bash
curl -X POST "https://api.telegram.org/bot<TOKEN>/sendMessage" \
  -d "chat_id=<CHAT_ID>&text=Test message"
```

**Check config**:
```bash
cat config/automation.yml
```

---

## 📚 Documentation

- **Complete Details**: `PHASE5_AUTOMATION_COMPLETE.md`
- **Main Project**: `../CLAUDE.md`
- **Backtest Plan**: `../BACKTESTING_HYPEROPT_IMPLEMENTATION_PLAN.md`
- **Phase 3 Results**: `../PHASE3_HYPEROPT_DISCOVERY.md`

---

## 🎯 Best Practices

### 1. Monitor Initially

For the first month:
- ✅ Check logs after each run
- ✅ Review reports weekly
- ✅ Verify alerts are working
- ✅ Validate parameter changes

### 2. Review Archives

Monthly:
- ✅ Compare performance trends
- ✅ Identify degradation patterns
- ✅ Adjust thresholds if needed
- ✅ Clean very old archives (>1 year)

### 3. Parameter Changes

Before applying:
- ✅ Review hyperopt results
- ✅ Check validation metrics
- ✅ Compare with baseline
- ✅ Understand what changed

### 4. Alert Tuning

Adjust thresholds based on:
- ✅ Your risk tolerance
- ✅ Strategy characteristics
- ✅ Market conditions
- ✅ Alert fatigue

---

## 📞 Support

### Issues

Report issues at: [GitHub Issues](https://github.com/anthropics/claude-code/issues)

### Common Commands

```bash
# View active cron jobs
crontab -l

# Edit cron jobs
crontab -e

# Remove all cron jobs (CAUTION!)
crontab -r

# Test weekly pipeline
python3 pipelines/weekly_backtest.py

# Test monthly pipeline (won't apply)
python3 pipelines/monthly_hyperopt.py

# View recent logs
tail -100 reports/weekly_backtest.log

# Clean old archives
find archive/ -name "backtest_*.json" -mtime +90 -delete

# Check disk usage
du -sh reports/ archive/
```

---

## 🎉 Summary

**What You Get**:
- ✅ Fully automated weekly performance validation
- ✅ Monthly parameter optimization with validation
- ✅ Professional HTML reports
- ✅ Multi-channel alerts (Telegram, Email)
- ✅ Complete audit trail
- ✅ Week-over-week and month-over-month tracking

**Total Setup Time**: < 5 minutes

**Maintenance**: None (runs automatically)

**Value**: Continuous strategy validation and optimization

---

**Automation Framework**: 🟢 **OPERATIONAL**

*Last Updated: December 10, 2025*
