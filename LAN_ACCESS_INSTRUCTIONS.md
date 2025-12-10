# LAN Access Configuration - Instructions

## Summary of Changes

All services have been configured to be accessible from any device on your LAN. The following changes were made:

### 1. Docker Port Bindings Fixed ✅
All services in `docker-compose.yml` now bind to `0.0.0.0` (all network interfaces):
- Grafana: `0.0.0.0:3000:3000`
- Prometheus: `0.0.0.0:9090:9090`
- Signal Aggregator: `0.0.0.0:8000:8000`
- PostgreSQL: `0.0.0.0:5434:5432`
- Redis: `0.0.0.0:6379:6379`
- Metrics Exporter: `0.0.0.0:9091:9091`
- Freqtrade UI: `0.0.0.0:3456:8080`
- Freqtrade Web: `0.0.0.0:3457:8080`
- n8n: `0.0.0.0:5679:5678`

### 2. Scripts Updated ✅
- **start_bot.sh**: Now automatically configures firewall rules during startup
- **stop_bot.sh**: Now automatically removes firewall rules during shutdown
- **configure_firewall.sh**: Updated with all current ports
- **remove_firewall_rules.sh**: Updated with all current ports
- **apply_firewall_now.sh**: NEW - Quick script to apply firewall rules immediately

## Current Status

Your services are running but **NOT yet accessible from LAN** because the firewall rules haven't been applied.

## How to Fix - Apply Firewall Rules Now

You need to run ONE command with sudo to apply the firewall rules:

```bash
sudo ./apply_firewall_now.sh
```

This will:
- ✅ Enable UFW firewall (if not already enabled)
- ✅ Allow SSH access (port 22)
- ✅ Configure LAN access for all 9 service ports
- ✅ Display the URLs you can use from other devices
- ✅ Show active firewall rules

**After running this command, all services will be accessible from any device on your LAN.**

## Service URLs (After Firewall Configuration)

Replace `192.168.8.129` with your actual server IP:

| Service | URL | Description |
|---------|-----|-------------|
| **Grafana** | http://192.168.8.129:3000 | Main dashboard |
| **Prometheus** | http://192.168.8.129:9090 | Metrics database |
| **Aggregator API** | http://192.168.8.129:8000 | Signal aggregator API |
| **Aggregator Docs** | http://192.168.8.129:8000/docs | API documentation |
| **Freqtrade UI** | http://192.168.8.129:3456 | Trading interface |
| **Freqtrade Web** | http://192.168.8.129:3457 | Web interface |
| **Metrics** | http://192.168.8.129:9091 | Metrics exporter |
| **PostgreSQL** | 192.168.8.129:5434 | Database (use client) |
| **Redis** | 192.168.8.129:6379 | Cache (use client) |
| **n8n** | http://192.168.8.129:5679 | Automation |

## Testing Access from Another Device

### Option 1: From a Web Browser
Open any of the HTTP URLs above in a browser on another device on your LAN.

### Option 2: From Command Line
```bash
# Test from another computer on your LAN
curl http://192.168.8.129:8000/health
curl http://192.168.8.129:3000
curl http://192.168.8.129:9090
```

### Option 3: From Your Phone
1. Connect phone to same WiFi network
2. Open browser
3. Go to http://192.168.8.129:3000 (Grafana)

## Future Startups and Shutdowns

The scripts are now smart and will handle firewall rules automatically:

### Starting the Bot
When you run `./start_bot.sh`, it will:
1. Start all services
2. Ask if you want to configure firewall (or do it automatically if you have passwordless sudo)
3. Apply all necessary firewall rules

### Stopping the Bot
When you run `./stop_bot.sh`, it will:
1. Stop all services
2. Ask if you want to remove firewall rules (default: yes)
3. Remove all firewall rules to secure the system

## Manual Firewall Management

If you ever need to manually manage firewall rules:

### Apply Rules
```bash
sudo ./apply_firewall_now.sh
```

### Remove Rules
```bash
sudo ./remove_firewall_rules.sh
```

### Check Current Rules
```bash
sudo ufw status numbered
```

## Security Notes

✅ **Good Security Practices**:
- Firewall rules restrict access to your LAN subnet only (e.g., 192.168.8.0/24)
- Services are NOT exposed to the internet
- SSH access is always allowed (port 22)
- Rules are removed when you stop the bot

⚠️ **Important**:
- Use strong passwords for Grafana, PostgreSQL, etc.
- Don't forward these ports to the internet via your router
- Consider using VPN for remote access instead of port forwarding

## Troubleshooting

### Services still not accessible?
1. Check firewall rules: `sudo ufw status numbered`
2. Verify services are running: `docker-compose ps`
3. Check port bindings: `ss -tlnp | grep -E ':(3000|8000|9090)'`
4. Restart services: `docker-compose restart`

### Firewall script fails?
- Make sure UFW is installed: `sudo apt install ufw`
- Check if firewall is active: `sudo ufw status`
- Run with verbose output: `sudo bash -x ./apply_firewall_now.sh`

### Can't access from specific device?
- Verify both devices are on same subnet
- Ping the server: `ping 192.168.8.129`
- Check device firewall settings
- Try accessing from localhost first: `curl http://localhost:3000`

## Next Steps

1. **Run the firewall script now**: `sudo ./apply_firewall_now.sh`
2. **Test access from another device**
3. **Bookmark the service URLs**
4. **Set up Grafana dashboards** for monitoring

---

Generated: $(date)
System: AI Swarm Trading Bot
