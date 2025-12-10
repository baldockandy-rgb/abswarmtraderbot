# AI SWARM TRADING BOT - COMPREHENSIVE START SCRIPT

**Created**: December 5, 2025
**Based On**: Full dry-run testing and system verification

---

## 📄 NEW SCRIPT: `start_bot_comprehensive.sh`

This is an enhanced startup script that includes all lessons learned from comprehensive system testing and validation.

### ✨ KEY FEATURES

#### 1. **Phased Startup with Timing**
Based on actual testing, the script uses realistic wait times for each service layer:
- Database Layer (PostgreSQL + Redis): ~20 seconds
- Application Layer (Signal Aggregator): ~15 seconds
- Trading Layer (Freqtrade): ~30 seconds
- Monitoring Layer (Prometheus + Grafana): ~10 seconds

#### 2. **Comprehensive Pre-Flight Checks**
- ✅ Validates .env file exists
- ✅ Checks docker-compose.yml present
- ✅ Verifies Docker is running
- ✅ **Checks Docker DNS configuration** (NEW!)
- ✅ Validates trading mode (dry-run vs live)

#### 3. **Automatic Cleanup**
- Detects and removes orphan containers
- Stops any running services cleanly
- Prepares environment for fresh start

#### 4. **Layered Service Startup**
Services start in dependency order:
1. **Database Layer**: PostgreSQL + Redis first
2. **Application Layer**: Signal Aggregator (depends on databases)
3. **Trading Layer**: Freqtrade (depends on aggregator)
4. **Monitoring Layer**: Prometheus, Grafana, Metrics (parallel)

#### 5. **Health Validation at Each Layer**
- PostgreSQL: `pg_isready` check
- Redis: `PING` test
- Signal Aggregator: HTTP health endpoint
- Freqtrade: Log analysis for "operational" status
- Prometheus: Health endpoint check
- Grafana: API health check

#### 6. **DNS Configuration Awareness**
Checks for Docker DNS configuration and warns if not set:
- Verifies `/etc/docker/daemon.json` exists
- Checks if DNS servers are configured
- Provides guidance if DNS issues detected
- References CLAUDE.md for detailed troubleshooting

#### 7. **Post-Startup Validation**
- Database table count verification
- Signal aggregator stats check
- Service status summary

#### 8. **Optional Quick Dry-Run Test**
- Optionally runs mock agent for 30 seconds
- Verifies signal generation
- Confirms end-to-end flow

#### 9. **Visual Progress Indicators**
- Color-coded output (success/warning/error)
- Progress bars for wait times
- Clear section headers
- Timing information displayed

#### 10. **Comprehensive Summary**
- Service status overview
- Access URLs for all services
- Trading configuration display
- Quick command reference

---

## 🎯 TIMING BENCHMARKS

Based on actual testing:

| Phase | Service(s) | Time | Reason |
|-------|-----------|------|--------|
| Database Init | PostgreSQL + Redis | 20s | Schema loading, memory allocation |
| Aggregator | Signal Aggregator | 15s | Python startup, DB connections |
| Trading | Freqtrade | 30s | Strategy loading, exchange connection |
| Monitoring | Prometheus + Grafana | 10s | Config loading, scrape init |
| Health Checks | Between checks | 5s | Allow services to stabilize |

**Total cold start**: ~80-90 seconds for full stack

---

## 🔧 USAGE

### Basic Startup
```bash
./start_bot_comprehensive.sh
```

### What Happens
1. Shows startup wizard with phased approach
2. Validates all prerequisites
3. Checks DNS configuration
4. Cleans up orphan containers
5. Starts services in correct order
6. Validates each layer
7. Optionally runs quick test
8. Displays comprehensive summary

### Interactive Prompts
- **Live Trading Confirmation**: Must type "YES" if dry-run is disabled
- **Quick Test**: Y/n to run 30-second signal generation test

---

## 📋 PRE-REQUISITES

### Required Files
- `.env` - Environment configuration
- `docker-compose.yml` - Service definitions
- `agents/mock_testing_agent.py` - For quick test (optional)

### Required Services
- Docker running and accessible
- Sufficient system resources (4GB RAM minimum)
- Ports available: 8000, 9090, 3000, 5434, 6379, 9091

### Optional (Recommended)
- `/etc/docker/daemon.json` with DNS configuration
- Pre-built images (to avoid build time)

---

## ⚠️ DNS CONFIGURATION

The script checks for DNS configuration because Docker builds often fail without it.

### What It Checks
```bash
# Looks for DNS config in daemon.json
/etc/docker/daemon.json:
{
  "dns": ["8.8.8.8", "8.8.4.4", "1.1.1.1"]
}
```

### If DNS Not Configured
- Script warns but continues
- Services will start (using pre-built images)
- **Builds may fail** if images need rebuilding
- Solution provided in output: Use `--network=host` for builds

### How to Fix DNS
See `CLAUDE.md` lines 38-97 for complete DNS troubleshooting guide.

---

## 🆚 COMPARISON WITH OTHER SCRIPTS

| Feature | Original start_bot.sh | start_bot_improved.sh | start_bot_comprehensive.sh |
|---------|----------------------|----------------------|---------------------------|
| Pre-flight checks | Basic | Good | Comprehensive |
| Orphan cleanup | ❌ | ✅ | ✅ |
| DNS check | ❌ | ❌ | ✅ |
| Phased startup | ❌ | ❌ | ✅ |
| Timing info | ❌ | ❌ | ✅ |
| Layer validation | ❌ | Basic | Comprehensive |
| Progress bars | ❌ | ❌ | ✅ |
| Quick dry-run test | ❌ | ❌ | ✅ |
| Post-startup validation | ❌ | ❌ | ✅ |

---

## 📊 VALIDATION STEPS INCLUDED

### Database Layer
- PostgreSQL readiness check
- Redis ping test
- Table count verification

### Application Layer
- Signal Aggregator health endpoint
- API accessibility test
- Stats retrieval

### Trading Layer
- Freqtrade log analysis
- Strategy version detection
- Operational status confirmation

### Monitoring Layer
- Prometheus health check
- Grafana API test
- Metrics exporter verification

---

## 🚀 WHAT'S NEXT

After running this script:

1. **Monitor Initial Behavior**: `./check_system.sh`
2. **Test Signal Generation**: `cd agents && python3 mock_testing_agent.py`
3. **View Dashboards**: http://localhost:3000 (Grafana)
4. **Check Aggregator**: http://localhost:8000/docs
5. **Review Logs**: `docker-compose logs -f [service]`

---

## 🐛 TROUBLESHOOTING

### Services Don't Start
- Check DNS configuration in daemon.json
- Verify ports not in use
- Review: `docker-compose logs [service]`

### DNS Build Errors
```bash
# Rebuild with host network
DOCKER_BUILDKIT=1 docker build --network=host --no-cache -t swarm_freqtrade:latest -f docker/freqtrade/Dockerfile .
```

### Health Checks Fail
- Wait longer (services may still be starting)
- Check logs for specific errors
- Verify .env configuration

### Orphan Containers Persist
- Manually remove: `docker stop [container] && docker rm [container]`
- Or use: `./fix_all_bugs.sh`

---

## 📝 RELATED DOCUMENTATION

- `CLAUDE.md` - DNS troubleshooting (lines 38-97)
- `DNS_FIX_SOLUTION.md` - Complete DNS guide
- `DNS_FIX_APPLIED.md` - DNS fix session notes
- `SYSTEM_AUDIT_REPORT.md` - Full system verification
- `VERIFICATION_QUICK_GUIDE.md` - Quick reference

---

## ✅ SUCCESS INDICATORS

After successful startup, you should see:

```
✓ Docker is running
✓ Docker DNS configured
✓ DRY-RUN mode enabled (Safe)
✓ No orphan containers found
✓ Services stopped
✓ PostgreSQL ready
✓ Redis ready
✓ Signal Aggregator healthy (port 8000)
✓ Freqtrade operational
✓ Prometheus healthy (port 9090)
✓ Grafana healthy (port 3000)
✓ Metrics Exporter healthy (port 9091)
✓ Database tables initialized (69 tables)
✓ Aggregator tracking 6 pairs, 4 sources
✓ AI Swarm Trading Bot started successfully!
```

---

**Script Location**: `/home/amdb/Desktop/abswarmtraderbot/start_bot_comprehensive.sh`
**Executable**: Yes (`chmod +x` applied)
**Ready to Use**: Yes
**Tested**: Based on comprehensive system verification
