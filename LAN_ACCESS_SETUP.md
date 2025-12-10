# LAN Access Setup - Complete Guide

## Overview

I've configured your AI Swarm Trading Bot to allow connectivity from any device on your local network (LAN). This enables you to access Grafana, Freqtrade, and all other services from your phone, tablet, or other computers on the same network.

## What Was Changed

### 1. New Scripts Created

**configure_firewall.sh**
- Automatically configures UFW firewall to allow LAN access
- Opens ports: 3000, 8000, 8080, 9090, 9091, 5434, 6379, 5679
- Restricts access to your LAN subnet only (192.168.8.0/24)
- **Location**: `/home/amdb/Desktop/abswarmtraderbot/configure_firewall.sh`

**remove_firewall_rules.sh**
- Removes firewall rules when you want to restrict access
- Safely deletes all bot-related rules
- **Location**: `/home/amdb/Desktop/abswarmtraderbot/remove_firewall_rules.sh`

### 2. Updated Scripts

**start_bot_updated.sh**
- Now checks firewall status on startup
- Offers to configure firewall if not already done
- Provides clear instructions for LAN access
- **Change**: Added `check_firewall_configuration()` function

**stop_bot.sh**
- Now offers to remove firewall rules during cleanup
- Integrated with existing cleanup workflow
- **Change**: Added firewall cleanup option in `offer_cleanup()` function

### 3. Updated Documentation

**SCRIPTS_DOCUMENTATION.md**
- Added complete documentation for firewall scripts
- Updated workflows with LAN access instructions
- Added security notes and usage examples

## What You Need to Do Now

### Step 1: Configure the Firewall

Run the firewall configuration script with sudo:

```bash
cd /home/amdb/Desktop/abswarmtraderbot
sudo ./configure_firewall.sh
```

**What will happen:**
1. Script will detect your LAN subnet (192.168.8.0/24)
2. Ask for confirmation
3. Open required ports for LAN access only
4. Show final firewall status

**Expected output:**
```
════════════════════════════════════════════════════════════════════════
          🔒 FIREWALL CONFIGURATION FOR LAN ACCESS 🔒
════════════════════════════════════════════════════════════════════════

Using LAN subnet: 192.168.8.0/24

Ports to configure:
  • Port 3000 - Grafana Dashboard
  • Port 8000 - Signal Aggregator API
  • Port 8080 - Freqtrade Web UI
  • Port 9090 - Prometheus
  • Port 9091 - Metrics Exporter
  • Port 5434 - PostgreSQL Database
  • Port 6379 - Redis
  • Port 5679 - n8n Automation

Continue with firewall configuration? (yes/no):
```

Type `yes` and press Enter to proceed.

### Step 2: Test LAN Connectivity

After configuring the firewall, test access from your phone:

**On your phone (connected to the same WiFi):**

1. **Open Grafana Dashboard**
   - URL: `http://192.168.8.129:3000`
   - Username: `admin`
   - Password: Check `STARTUP_INFO.txt` or `.env` file (GRAFANA_PASSWORD)

2. **Open Freqtrade Web UI**
   - URL: `http://192.168.8.129:8080`
   - Username: `freqtrader`
   - Password: `FreqTrader2024!Secure`

3. **Open Prometheus**
   - URL: `http://192.168.8.129:9090`
   - No authentication required

4. **Test Signal Aggregator API**
   - URL: `http://192.168.8.129:8000/docs`
   - Interactive API documentation (Swagger UI)

### Step 3: Restart the Bot (Optional)

If you want to restart the bot to verify the firewall integration:

```bash
# Stop the bot
./stop_bot.sh

# Wait 10 seconds
sleep 10

# Start the bot (will check firewall)
./start_bot_updated.sh
```

The start script will now detect that firewall rules are configured and skip the prompt.

## Troubleshooting

### Problem: Can't access from phone

**Check 1: Verify phone is on the same network**
```bash
# On your computer
ip addr show | grep "inet 192.168.8"
```
Should show: `inet 192.168.8.129/24`

**Check 2: Verify firewall rules are active**
```bash
sudo ufw status numbered | grep -E "3000|8000|8080"
```
Should show rules for ports 3000, 8000, 8080, etc.

**Check 3: Verify services are listening**
```bash
ss -tlnp | grep -E "3000|8000|8080|9090"
```
Should show services listening on `0.0.0.0:*` (all interfaces)

**Check 4: Test from computer first**
```bash
# Test Grafana
curl -I http://192.168.8.129:3000

# Test Aggregator
curl http://192.168.8.129:8000/health
```

### Problem: Firewall script fails

**Solution 1: Check UFW is installed**
```bash
which ufw
sudo ufw status
```

**Solution 2: Run with full sudo privileges**
```bash
sudo -i
cd /home/amdb/Desktop/abswarmtraderbot
./configure_firewall.sh
exit
```

### Problem: Wrong subnet detected

If your network uses a different subnet (e.g., 192.168.1.0/24 or 10.0.0.0/24):

1. Edit the configure_firewall.sh script when prompted
2. Or manually specify: `LAN_SUBNET=192.168.1.0/24 sudo ./configure_firewall.sh`

## Security Considerations

### What's Protected

✅ **Access is restricted to your LAN only**
- Services are NOT accessible from the internet
- Only devices on 192.168.8.0/24 can connect
- Your router acts as the first line of defense

✅ **Authentication still required**
- Grafana requires username/password
- Freqtrade requires username/password
- PostgreSQL requires password

✅ **SSH access is preserved**
- Port 22 remains open for SSH
- You can still remote access your computer

### What's NOT Protected

⚠️ **Anyone on your WiFi network can access**
- Use strong WiFi password (WPA2/WPA3)
- Don't share WiFi password with untrusted users
- Consider using MAC address filtering on your router

⚠️ **No encryption in transit**
- HTTP connections are not encrypted
- Don't access over public WiFi
- Consider VPN for remote access

### Best Practices

1. **Use strong passwords**
   - Change default Grafana password
   - Change default Freqtrade password
   - Use unique passwords for each service

2. **Secure your WiFi**
   - Use WPA3 if available, or WPA2 minimum
   - Use a strong WiFi password (20+ characters)
   - Hide SSID if desired (minor security through obscurity)

3. **Monitor access**
   - Check Grafana login logs
   - Monitor for unusual API access
   - Review firewall logs: `sudo tail -f /var/log/ufw.log`

4. **For remote access**
   - Use VPN (WireGuard, OpenVPN) instead of port forwarding
   - Never expose trading services directly to internet
   - Consider SSH tunnel for one-off remote access

## How to Remove LAN Access

If you want to restrict access to localhost only:

```bash
cd /home/amdb/Desktop/abswarmtraderbot
sudo ./remove_firewall_rules.sh
```

Or during bot shutdown:

```bash
./stop_bot.sh
# Choose "yes" when asked about removing firewall rules
```

## Integration with Bot Scripts

### start_bot_updated.sh

The start script now automatically checks firewall status:

- **If firewall rules exist**: Shows "✓ Firewall rules already configured"
- **If firewall not configured**: Offers to run configuration
- **If UFW not installed**: Continues without firewall (LAN access works by default)

You can skip the firewall prompt by pressing 'n' and configure manually later.

### stop_bot.sh

The stop script now offers firewall cleanup:

- **During cleanup section**: Asks if you want to remove firewall rules
- **If you choose yes**: Runs remove_firewall_rules.sh automatically
- **If you choose no**: Firewall rules remain (services still accessible from LAN)

## Accessing Services

### From Your Computer (Localhost)

```
Grafana:           http://localhost:3000
Freqtrade:         http://localhost:8080
Prometheus:        http://localhost:9090
Aggregator API:    http://localhost:8000
Aggregator Docs:   http://localhost:8000/docs
```

### From Phone/Tablet/Other Devices (LAN)

```
Grafana:           http://192.168.8.129:3000
Freqtrade:         http://192.168.8.129:8080
Prometheus:        http://192.168.8.129:9090
Aggregator API:    http://192.168.8.129:8000
Aggregator Docs:   http://192.168.8.129:8000/docs
```

### Credentials

**Grafana:**
- Username: `admin`
- Password: See `.env` file (GRAFANA_PASSWORD) or STARTUP_INFO.txt

**Freqtrade:**
- Username: `freqtrader`
- Password: `FreqTrader2024!Secure`

**Prometheus:**
- No authentication required

## Summary

**What I did:**
1. ✅ Created configure_firewall.sh to open required ports
2. ✅ Created remove_firewall_rules.sh to close ports
3. ✅ Updated start_bot_updated.sh to check/configure firewall
4. ✅ Updated stop_bot.sh to offer firewall cleanup
5. ✅ Updated SCRIPTS_DOCUMENTATION.md with complete guide
6. ✅ Services are already listening on all interfaces (0.0.0.0)

**What you need to do:**
1. ⏳ Run: `sudo ./configure_firewall.sh`
2. ⏳ Test accessing from your phone: http://192.168.8.129:3000
3. ⏳ Verify all services accessible from LAN

**After configuration:**
- Services will be accessible from any device on your LAN
- Firewall rules persist across reboots
- Bot scripts automatically manage firewall status

---

**Created**: 2025-12-03
**Author**: Claude Code
**Status**: Ready for user action (requires sudo to configure firewall)
