# AI Swarm Trading Bot - Quick Start Guide

## 🚀 Get Started in 5 Minutes

### Prerequisites Installed ✅
- Docker & Docker Compose
- Python 3.11
- All services configured and ready

---

## 📋 Essential Commands

### Start the Trading Bot
```bash
# Start all services
docker-compose up -d

# Check everything is running
docker-compose ps

# View logs
docker-compose logs -f signal_aggregator
```

### Run Test Agents
```bash
# Quick test with mock agents (no API keys needed)
cd agents
python3 mock_testing_agent.py

# Multi-agent test
python3 mock_testing_agent.py multi

# Real market data technical analysis
python3 technical_analysis_agent.py
```

### Monitor Performance
```bash
# Check aggregator stats
curl http://localhost:8000/stats | python3 -m json.tool

# View consensus signals
curl http://localhost:8000/consensus/BTC-USDT/5m | python3 -m json.tool

# Check system health
curl http://localhost:8000/health
```

### Access Dashboards
- **Grafana**: http://localhost:3000 (admin / GrafanaAdmin2024!Secure)
- **Prometheus**: http://localhost:9090
- **API Docs**: http://localhost:8000/docs

---

## 🧪 Testing Before Going Live

### 1. Test Signal Flow (5 minutes)
```bash
# Terminal 1: Watch aggregator logs
docker-compose logs -f signal_aggregator

# Terminal 2: Send test signals
cd agents && python3 mock_testing_agent.py
```

**Expected Output:**
- ✅ Signals received and stored
- ✅ Consensus generated every 30 seconds
- ✅ Quality scores calculated
- ✅ No conflicts for good signals

### 2. Run Backtest (15 minutes)
```bash
cd backtesting

# Download historical data and run backtest
python3 backtest_runner.py
```

**Check Results:**
- Win rate > 50%
- Max drawdown < 15%
- Positive total profit

### 3. Paper Trade (24 hours)
```bash
# Verify dry-run mode is enabled
grep FREQTRADE_DRY_RUN .env
# Should show: FREQTRADE_DRY_RUN=true

# Start Freqtrade
docker-compose up -d freqtrade_aggressive

# Monitor for 24 hours
docker-compose logs -f freqtrade_aggressive
```

---

## 🎯 Going Live (When Ready)

### Safety Checklist
- [ ] Tested in dry-run for 24+ hours
- [ ] Backtests show consistent profits
- [ ] Exchange API keys ready (trading only, NO withdrawal)
- [ ] Started with SMALL amounts
- [ ] Grafana dashboards configured
- [ ] Alert notifications set up
- [ ] Stop-loss limits understood

### Steps to Go Live
```bash
# 1. Stop services
docker-compose down

# 2. Update .env
nano .env
# Set: FREQTRADE_DRY_RUN=false
# Add: EXCHANGE_API_KEY=your_key
# Add: EXCHANGE_API_SECRET=your_secret

# 3. Set conservative limits
# Edit config/freqtrade_aggressive.json:
# - "stake_amount": 10  (start small!)
# - "max_open_trades": 2
# - "stoploss": -0.02 (2% hard stop)

# 4. Restart
docker-compose up -d

# 5. Monitor closely
watch -n 5 'curl -s http://localhost:8000/stats'
```

---

## 📊 Common Workflows

### Daily Monitoring
```bash
# Morning check
curl http://localhost:8000/stats | python3 -m json.tool
docker-compose ps
docker-compose logs freqtrade_aggressive | grep -E "(BUY|SELL|PROFIT)"

# View Grafana dashboards
# Open http://localhost:3000
```

### Adding New AI Agents
```bash
# 1. Create agent file
cp agents/example_market_analysis_agent.py agents/my_new_agent.py

# 2. Edit and implement your logic
nano agents/my_new_agent.py

# 3. Add source to aggregator config
nano aggregator/signal_aggregator.py
# Add to SignalSource enum: MY_NEW_AGENT = "my_new_agent"

# 4. Set weight in config
nano config/aggregator_config.yml
# Add: my_new_agent: 1.0

# 5. Run agent
python3 agents/my_new_agent.py
```

### Checking Performance
```bash
# Get source performance stats
curl http://localhost:8000/stats | python3 -c "
import sys, json
data = json.load(sys.stdin)
for source, perf in data['source_performance'].items():
    print(f'{source}: {perf[\"success_rate\"]*100:.1f}% win rate ({perf[\"successful_signals\"]}/{perf[\"total_signals\"]})')
"

# View recent consensus
docker-compose exec postgres psql -U swarm_user -d swarm_db -c "
SELECT pair, signal_type, confidence, contributing_signals, timestamp
FROM consensus_signals
ORDER BY timestamp DESC
LIMIT 10;
"
```

### Optimization
```bash
cd backtesting

# Run parameter optimization
python3 parameter_optimizer.py

# Check results
ls -lt results/*.csv | head -1

# Apply optimal parameters
cat results/optimal_config_*.json
# Manually update strategy parameters
```

---

## 🆘 Troubleshooting

### Services Won't Start
```bash
# Check logs
docker-compose logs

# Restart specific service
docker-compose restart signal_aggregator

# Rebuild if needed
docker-compose build --no-cache signal_aggregator
docker-compose up -d
```

### No Signals Being Generated
```bash
# Check aggregator is running
curl http://localhost:8000/health

# Verify Redis connection
docker-compose exec redis redis-cli ping
# Should return: PONG

# Check if agents are running
ps aux | grep "python.*agent"

# View aggregator logs
docker-compose logs -f signal_aggregator
```

### Database Issues
```bash
# Reinitialize database tables
docker-compose exec postgres psql -U swarm_user -d swarm_db -f /docker-entrypoint-initdb.d/init.sql

# Backup database
docker-compose exec postgres pg_dump -U swarm_user swarm_db > backup_$(date +%Y%m%d).sql

# Restore database
cat backup_20240115.sql | docker-compose exec -T postgres psql -U swarm_user swarm_db
```

### Low Quality Signals
```bash
# Check conflict ratio
curl http://localhost:8000/stats | grep -i conflict

# Review source weights
cat config/aggregator_config.yml

# Check recent consensus quality
curl http://localhost:8000/consensus/BTC-USDT/5m | grep quality_score
```

---

## 📈 Performance Metrics

### What to Monitor

**Critical Metrics:**
- **Total P&L**: Should trend upward
- **Win Rate**: Aim for >50%
- **Max Drawdown**: Keep under 15%
- **Signal Quality**: Above 0.5
- **Conflict Rate**: Below 30%

**Warning Signs:**
- Win rate drops below 45%
- Drawdown exceeds 20%
- Quality scores consistently below 0.4
- Conflict ratio above 50%
- Single agent dominates (>70% of signals)

**Action Thresholds:**
- **Pause trading** if drawdown > 15%
- **Reduce position size** if win rate < 48%
- **Disable agent** if success rate < 30%
- **Check for bugs** if no signals for 30+ min

---

## 🔐 Security Best Practices

1. **API Keys**
   - Never commit to git
   - Use API keys with trading-only permissions
   - Enable IP whitelisting on exchange
   - Rotate keys monthly

2. **Secrets Management**
   - Keep `.env` file permissions: `chmod 600 .env`
   - Never share database passwords
   - Use different passwords for each service

3. **Monitoring**
   - Set up alerts for large losses
   - Monitor for unusual activity
   - Log all trading decisions
   - Regular security audits

---

## 📚 Key Files Reference

```
├── .env                          # Environment configuration
├── docker-compose.yml            # Service orchestration
├── config/
│   ├── aggregator_config.yml    # Consensus weights
│   ├── freqtrade_aggressive.json # Aggressive trading config
│   └── freqtrade_conservative.json # Conservative trading config
├── aggregator/
│   ├── api.py                    # REST API
│   └── signal_aggregator.py     # Consensus engine
├── strategies/
│   └── AISwarmStrategy.py        # Trading strategy
├── agents/
│   ├── mock_testing_agent.py    # Test agent
│   └── technical_analysis_agent.py # Real market agent
├── monitoring/
│   ├── prometheus/              # Metrics collection
│   └── grafana/                 # Dashboards
└── backtesting/
    ├── backtest_runner.py        # Backtest tool
    └── parameter_optimizer.py    # Optimization tool
```

---

## 🎓 Learning Resources

- **Freqtrade Docs**: https://www.freqtrade.io/en/stable/
- **Project CLAUDE.md**: Detailed architecture guide
- **Monitoring README**: `monitoring/README.md`
- **Backtesting Guide**: `backtesting/README.md`

---

## ⚡ Pro Tips

1. **Start Small**: Use minimum stake amounts
2. **Test Thoroughly**: 72+ hours paper trading minimum
3. **Monitor Closely**: Check multiple times daily when starting
4. **Be Patient**: Don't expect profits immediately
5. **Keep Learning**: Review trades, adjust strategy
6. **Stay Disciplined**: Follow your rules, don't overtrade
7. **Risk Management**: Never risk more than you can afford to lose

---

## 🎯 Success Metrics (First Month)

**Realistic Goals:**
- Total profit: 5-10%
- Win rate: 50-55%
- Max drawdown: <10%
- Trades executed: 50-100
- Average trade duration: 2-4 hours

**Excellent Performance:**
- Total profit: >15%
- Win rate: >60%
- Sharpe ratio: >1.5
- Max drawdown: <8%

---

**Remember**: This is a sophisticated trading system. Take time to understand it before risking real money. When in doubt, stay in dry-run mode! 🛡️
