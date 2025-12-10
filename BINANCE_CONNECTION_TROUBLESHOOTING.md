# Binance API Connection Troubleshooting Guide

## Problem Description

Freqtrade cannot connect to Binance API endpoints to load market data. This prevents the trading bot from starting.

## Quick Diagnosis

Run these commands to diagnose:

```bash
# 1. Check if Binance API is reachable from host
curl -s "https://api.binance.com/api/v3/ping" | python3 -m json.tool
# Expected: {}

# 2. Check Freqtrade logs
docker-compose logs --tail=50 freqtrade | grep -E "ERROR|WARNING|operational"

# 3. Check if it's a temporary issue
# Wait 15-30 minutes and check again
```

## Common Causes & Solutions

### 1. Temporary Binance API Issues

**Symptoms**:
- Intermittent "ExchangeNotAvailable" errors
- Connection timeouts
- Works sometimes, fails other times

**Solution**:
- **Wait 15-30 minutes** - Binance API issues often resolve automatically
- Check Binance status: https://www.binance.com/en/support/announcement
- Monitor logs: `docker-compose logs -f freqtrade`

**Likelihood**: HIGH (most common cause)

### 2. Network/Firewall Blocking

**Symptoms**:
- Consistent failures across all Binance endpoints
- Host can connect, Docker container cannot

**Diagnosis**:
```bash
# Check firewall status
sudo ufw status

# Check if Docker can reach internet
docker exec swarm_freqtrade wget -O- https://api.binance.com/api/v3/ping 2>&1

# Check DNS resolution
docker exec swarm_freqtrade getent hosts api.binance.com
```

**Solutions**:
```bash
# Allow Docker network through firewall
sudo ufw allow from 172.16.0.0/12 to any

# Restart Docker daemon
sudo systemctl restart docker

# Restart Freqtrade
docker-compose restart freqtrade
```

**Likelihood**: MEDIUM

### 3. Rate Limiting

**Symptoms**:
- Works initially, then fails
- "429 Too Many Requests" in logs
- Gradual degradation

**Solution**:
✅ Already implemented in config:
- Rate limiting enabled: 500ms between requests
- Timeout increased to 30 seconds

**Additional Actions**:
```bash
# Wait 15 minutes for rate limit to reset
# Then restart
docker-compose restart freqtrade
```

**Likelihood**: LOW (config already has rate limiting)

### 4. Regional Restrictions

**Symptoms**:
- Consistently fails from specific regions
- Works with VPN/proxy
- Specific endpoints blocked

**Diagnosis**:
```bash
# Check which endpoints fail
curl -v "https://api.binance.com/api/v3/ping" 2>&1 | grep "< HTTP"
curl -v "https://fapi.binance.com/fapi/v1/ping" 2>&1 | grep "< HTTP"
curl -v "https://dapi.binance.com/dapi/v1/ping" 2>&1 | grep "< HTTP"
```

**Solutions**:
1. Use VPN service
2. Switch to spot trading (uses api.binance.com only)
3. Consider alternative exchange

**Likelihood**: LOW (but possible in some regions)

### 5. Docker Network Configuration

**Symptoms**:
- Other services work fine
- Only Freqtrade has issues
- DNS resolution fails in container

**Diagnosis**:
```bash
# Check Docker network
docker network inspect abswarmtraderbot_swarm_network

# Check container connectivity
docker exec swarm_freqtrade cat /etc/resolv.conf
```

**Solutions**:
```bash
# Recreate network
docker-compose down
docker network prune -f
docker-compose up -d

# Or use host network (less isolated)
# Edit docker-compose.yml - change freqtrade network_mode to "host"
```

**Likelihood**: LOW

## Step-by-Step Troubleshooting Process

### Step 1: Wait and Monitor (15-30 minutes)
This resolves 70% of Binance connection issues.

```bash
# Monitor logs
watch -n 30 'docker-compose logs --tail=10 freqtrade | grep -E "operational|ERROR"'
```

If successful, you'll see:
```
freqtrade - INFO - Bot is operational
```

### Step 2: Verify External Connectivity

```bash
# Test from host
curl -s "https://api.binance.com/api/v3/time" | python3 -m json.tool

# Should show Binance server time
```

If this fails → Binance is down or your internet is blocked

### Step 3: Check Docker Network

```bash
# Test basic connectivity from container
docker exec swarm_freqtrade wget -O- https://google.com 2>&1 | head -5

# Test Binance specifically
docker exec swarm_freqtrade wget -O- https://api.binance.com/api/v3/ping 2>&1
```

If fails → Docker network issue (see Solution #5 above)

### Step 4: Restart Services

```bash
# Soft restart
docker-compose restart freqtrade

# Wait 2 minutes
sleep 120

# Check logs
docker-compose logs --tail=20 freqtrade
```

### Step 5: Full System Restart

```bash
# Stop all services
docker-compose down

# Wait 30 seconds
sleep 30

# Start all services
docker-compose up -d

# Monitor startup
docker-compose logs -f freqtrade
```

### Step 6: Try Spot Trading Mode

If futures endpoints fail, try spot trading:

Edit `config/freqtrade_aggressive.json`:
```json
{
    "trading_mode": "spot",  // Change from "futures"
    // Remove "margin_mode": "isolated",
    "exchange": {
        "name": "binance",
        // Update pair format (remove :USDT suffix)
        "pair_whitelist": [
            "BTC/USDT",    // Instead of "BTC/USDT:USDT"
            "ETH/USDT",
            "SOL/USDT"
        ]
    }
}
```

Then restart:
```bash
docker-compose restart freqtrade
```

### Step 7: Use Alternative Data Source (Advanced)

If Binance API is consistently unavailable:

1. **Use dry-run with simulated data**:
   - Freqtrade can run without live data in dry-run
   - Configure static test data

2. **Switch to another exchange**:
   - Edit config to use Kraken, KuCoin, etc.
   - Requires API keys for those exchanges

3. **Use proxy service**:
   - Configure HTTP proxy in Docker
   - Route traffic through VPN

## Configuration Reference

### Current Timeout Settings (Already Applied)

`config/freqtrade_aggressive.json` and `config/freqtrade_conservative.json`:

```json
{
    "exchange": {
        "name": "binance",
        "ccxt_config": {
            "enableRateLimit": true,
            "rateLimit": 500,        // 500ms between requests
            "timeout": 30000         // 30 second timeout
        },
        "ccxt_async_config": {
            "enableRateLimit": true,
            "rateLimit": 500,
            "timeout": 30000
        }
    }
}
```

### Alternative Configurations

**For slower connections**:
```json
{
    "ccxt_config": {
        "enableRateLimit": true,
        "rateLimit": 1000,       // Slower: 1 second between requests
        "timeout": 60000         // Longer: 60 second timeout
    }
}
```

**For faster connections** (use with caution):
```json
{
    "ccxt_config": {
        "enableRateLimit": true,
        "rateLimit": 200,        // Faster: 200ms between requests
        "timeout": 20000         // Shorter: 20 second timeout
    }
}
```

## Monitoring Success

When the issue is resolved, you'll see:

```bash
docker-compose logs freqtrade | tail -20
```

Should show:
```
freqtrade - INFO - Using Exchange "Binance"
freqtrade - INFO - Starting worker...
freqtrade - INFO - Bot is operational
```

And:
```bash
curl http://localhost:3456/api/v1/show_config
```

Should return bot configuration (not an error).

## Prevention

To minimize future occurrences:

1. **Monitor Binance status**: Subscribe to status updates
2. **Use stable internet**: Wired connection preferred over WiFi
3. **Keep configs updated**: Timeout and rate limit settings
4. **Regular restarts**: `docker-compose restart freqtrade` weekly
5. **Log monitoring**: Set up alerts for connection failures

## When to Escalate

Contact support or investigate deeper if:

- Issue persists for > 2 hours
- All troubleshooting steps fail
- Other exchanges also fail
- System firewall/network is confirmed working
- Binance status shows no issues

## Testing Without Trading

While diagnosing, you can test other components:

```bash
# Test signal aggregation
cd agents && python3 mock_testing_agent.py multi

# Check aggregator stats
curl http://localhost:8000/stats | python3 -m json.tool

# View monitoring
# Open http://localhost:3000 (Grafana)
```

This verifies the rest of the system works while Freqtrade issue is being resolved.

## Emergency Workaround

If you need to test the system immediately:

1. **Use mock data**: Create a test strategy that doesn't require live data
2. **Paper trading mode**: Freqtrade can run with simulated prices
3. **Alternative exchange**: Switch to an exchange with better API reliability

## Success Criteria

✅ Issue is resolved when:
- Freqtrade logs show "Bot is operational"
- No "ExchangeNotAvailable" errors
- API endpoint returns valid responses
- Trades can be placed (in dry-run mode)

---

**Last Updated**: 2025-12-03
**Issue Status**: Under investigation
**Expected Resolution**: Automatic (15-30 minutes) or configuration adjustment needed
