# LAN Access Configuration

This document explains how to access the monitoring dashboards from any device on your local network.

## Quick Setup

### 1. Enable Firewall Rules

Run the following command to allow LAN access:

```bash
./allow_lan_access.sh
```

This will configure your firewall to allow devices on your local network (192.168.x.x) to access:
- Grafana dashboards (port 3000)
- Prometheus (port 9090)
- Signal Aggregator API (port 8000)

### 2. Access from Other Devices

**Your Server IP**: `192.168.8.129`

From any device on your LAN (phone, tablet, another computer), open a web browser and go to:

#### Grafana Dashboard
```
http://192.168.8.129:3000
```
- **Username**: admin
- **Password**: Check `.env` file for `GRAFANA_PASSWORD` or use default `changeme`

#### Prometheus
```
http://192.168.8.129:9090
```

#### Signal Aggregator API
```
http://192.168.8.129:8000/stats
```

#### API Documentation (Swagger UI)
```
http://192.168.8.129:8000/docs
```

## What Was Changed

### Docker Compose Configuration

The following services were updated to listen on all network interfaces (0.0.0.0) instead of just localhost:

1. **Grafana** (docker-compose.yml:182)
   ```yaml
   ports:
     - "0.0.0.0:3000:3000"
   ```

2. **Prometheus** (docker-compose.yml:162)
   ```yaml
   ports:
     - "0.0.0.0:9090:9090"
   ```

3. **Signal Aggregator** (docker-compose.yml:51)
   ```yaml
   ports:
     - "0.0.0.0:8000:8000"
   ```

### Firewall Configuration

The `allow_lan_access.sh` script adds UFW firewall rules to allow access from the 192.168.0.0/16 subnet:

```bash
sudo ufw allow from 192.168.0.0/16 to any port 3000 comment 'Grafana Dashboard LAN Access'
sudo ufw allow from 192.168.0.0/16 to any port 9090 comment 'Prometheus LAN Access'
sudo ufw allow from 192.168.0.0/16 to any port 8000 comment 'Signal Aggregator API LAN Access'
```

## Verification

### Check Services Are Listening

```bash
ss -tlnp | grep -E ':(3000|9090|8000)'
```

You should see entries with `0.0.0.0:` indicating the services are listening on all interfaces.

### Check Firewall Rules

```bash
sudo ufw status numbered
```

You should see rules allowing access from 192.168.0.0/16 to ports 3000, 9090, and 8000.

### Test from Another Device

From your phone or another computer on the same network:

1. Open a web browser
2. Navigate to `http://192.168.8.129:3000`
3. You should see the Grafana login page

## Troubleshooting

### Cannot Access from Other Devices

1. **Verify services are running**:
   ```bash
   docker-compose ps
   ```
   All services should show "Up" status.

2. **Check firewall rules**:
   ```bash
   sudo ufw status
   ```
   Make sure the rules for ports 3000, 9090, and 8000 are active.

3. **Verify network connectivity**:
   From another device, ping your server:
   ```bash
   ping 192.168.8.129
   ```

4. **Check if firewall is blocking**:
   Temporarily disable UFW for testing (re-enable after!):
   ```bash
   sudo ufw disable
   # Test access
   sudo ufw enable
   ```

### Wrong IP Address

If your server's IP address changes (DHCP), you can find the current IP with:

```bash
hostname -I | awk '{print $1}'
```

Or:

```bash
ip addr show | grep 'inet ' | grep -v '127.0.0.1'
```

Then update the URLs accordingly.

## Security Considerations

### Current Security Measures

1. **LAN Only**: Access is restricted to the 192.168.0.0/16 subnet (local network only)
2. **Authentication**: Grafana requires username/password
3. **Firewall**: UFW restricts access to specific ports from specific networks

### Recommended Additional Security

1. **Change Default Passwords**: Update all default passwords in `.env`:
   ```bash
   GRAFANA_PASSWORD=YourSecurePassword123!
   POSTGRES_PASSWORD=AnotherSecurePassword456!
   ```

2. **Use Strong Grafana Password**: The default may be weak. Update it in Grafana settings.

3. **Monitor Access**: Check Grafana and Prometheus access logs regularly.

4. **Network Isolation**: If possible, use a separate VLAN or subnet for monitoring.

5. **VPN for Remote Access**: For access outside your LAN, set up a VPN instead of exposing ports to the internet.

### DO NOT Expose to Internet

**NEVER** allow public internet access to these services without:
- Proper SSL/TLS encryption
- Strong authentication
- Rate limiting
- DDoS protection
- Regular security audits

The current configuration is **LAN-only** and should remain that way for security.

## Reverting Changes

If you need to restrict access back to localhost only:

1. Edit `docker-compose.yml` and change:
   ```yaml
   # From this:
   - "0.0.0.0:3000:3000"

   # To this:
   - "3000:3000"
   ```

2. Remove firewall rules:
   ```bash
   sudo ufw delete allow from 192.168.0.0/16 to any port 3000
   sudo ufw delete allow from 192.168.0.0/16 to any port 9090
   sudo ufw delete allow from 192.168.0.0/16 to any port 8000
   ```

3. Restart services:
   ```bash
   docker-compose restart grafana prometheus signal_aggregator
   ```

## Mobile Access Tips

### Save as Bookmark

On your phone/tablet:
1. Navigate to the Grafana URL
2. Save as a bookmark or add to home screen
3. Give it a custom name like "Trading Dashboard"

### Recommended Dashboards for Mobile

The following dashboards work well on mobile:
- Swarm Overview Dashboard
- Trading Performance Dashboard

### Mobile Viewing Tips

- Use landscape mode for better visibility
- Enable "Kiosk Mode" in Grafana for cleaner display
- Set dashboard refresh to 30s or 1m for real-time updates

## Support

If you encounter issues:
1. Check the Troubleshooting section above
2. Review logs: `docker-compose logs -f grafana prometheus signal_aggregator`
3. Verify network configuration
4. Check firewall status

---

**Last Updated**: 2025-11-19
**Server IP**: 192.168.8.129
**Network**: 192.168.8.0/24
