# Strategy Repository Manager - Quick Reference

## 🚀 Common Commands

### Start Strategy Sync
```bash
# Manual sync (one-time)
./run_strategy_sync.sh

# Via docker-compose
docker-compose run --rm strategy_manager

# Install weekly automation (Sunday 2 AM)
./setup_cron.sh
```

### Check System Status
```bash
# View all strategies
docker-compose exec postgres psql -U swarm_user -d swarm_db -c "
    SELECT name, status, current_version, category, last_updated
    FROM strategies WHERE id > 1;"

# Check sync logs
tail -f logs/strategy_sync.log

# View cron job
crontab -l | grep strategy_sync
```

### Manage Services
```bash
# Start required services
docker-compose up -d postgres redis

# Restart strategy manager
docker-compose restart strategy_manager

# View logs
docker-compose logs -f strategy_manager
```

## 📋 GitHub Token Setup

**REQUIRED for downloading strategies**

1. Create token: https://github.com/settings/tokens
2. Permissions: `public_repo`
3. Add to `.env`:
   ```bash
   GITHUB_TOKEN=ghp_your_token_here
   ```
4. Restart services

**Rate Limits:**
- Without token: 60 requests/hour ❌
- With token: 5,000 requests/hour ✅

## 🗂️ File Locations

```
/home/amdb/Desktop/abswarmtraderbot/
├── run_strategy_sync.sh          ← Run sync manually
├── setup_cron.sh                 ← Install weekly automation
├── PHASE1_COMPLETE.md            ← Full documentation
├── QUICK_REFERENCE.md            ← This file
├── strategy_manager/config.py    ← Strategy configuration
├── strategies/repository/        ← Downloaded strategies
└── logs/strategy_sync.log        ← Sync logs
```

## 🐛 Quick Fixes

### "Rate limit exceeded"
```bash
# Add GitHub token to .env
echo "GITHUB_TOKEN=ghp_your_token" >> .env
```

### "PostgreSQL not running"
```bash
docker-compose up -d postgres redis
```

### "Cron not working"
```bash
# Check cron service
systemctl status cron

# View logs
tail -f logs/strategy_sync.log
```

## 📊 Database Queries

### List all strategies
```sql
SELECT name, display_name, status, current_version
FROM strategies WHERE id > 1;
```

### View version history
```sql
SELECT s.name, sv.version, sv.commit_hash, sv.discovered_at
FROM strategy_versions sv
JOIN strategies s ON sv.strategy_id = s.id
ORDER BY sv.discovered_at DESC;
```

### Check last sync
```sql
SELECT name, last_updated,
       EXTRACT(EPOCH FROM (NOW() - last_updated))/3600 as hours_since_update
FROM strategies WHERE id > 1;
```

## 🎯 Next Steps

1. Add GitHub token to `.env`
2. Run `./run_strategy_sync.sh`
3. Install automation: `./setup_cron.sh`
4. Proceed to Phase 2 (Backtesting)

## 📚 More Information

- Full docs: `PHASE1_COMPLETE.md`
- Project guide: `CLAUDE.md`
- Quick start: `QUICKSTART.md`
