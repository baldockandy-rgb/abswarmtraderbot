# DNS Fix Solution for Freqtrade Binance Connection

## Problem Identified

**Root Cause**: Docker's internal DNS resolver (127.0.0.11) is failing to resolve external domains, including:
- fapi.binance.com
- api.binance.com
- google.com
- pypi.org (preventing pip installs)

This is a **systemd-resolved** conflict with Docker DNS on this Linux system.

## Evidence

```bash
# DNS works from host
$ dig @8.8.8.8 fapi.binance.com +short
57.180.139.70

# DNS fails from container
$ docker exec swarm_freqtrade python3 -c "import socket; print(socket.gethostbyname('google.com'))"
socket.gaierror: [Errno -3] Temporary failure in name resolution
```

## Successful Workaround (Temporary)

Used **host networking** for Freqtrade container - bypasses Docker DNS entirely by using host's network stack.

### What Was Done:
1. Created `docker-compose.freqtrade-hostnet.yml` with `network_mode: "host"`
2. DNS resolution now works in container
3. Binance API connection successful
4. Strategy loading blocked by missing Python dependencies (redis, psycopg2-binary)

### Current Status:
- ✅ DNS resolution: WORKING (with host network)
- ✅ Binance API connectivity: WORKING
- ⚠️ Strategy loading: BLOCKED (missing dependencies, can't install due to DNS in build process)

## Permanent Solution (Requires Sudo Access)

### Step 1: Fix Docker DNS Configuration

Run the provided script:

```bash
chmod +x fix_docker_dns.sh
./fix_docker_dns.sh
```

This script will:
1. Backup `/etc/docker/daemon.json`
2. Update DNS servers to use working resolvers:
   - 192.168.8.1 (your router - confirmed working)
   - 8.8.8.8 (Google DNS)
   - 1.1.1.1 (Cloudflare DNS)
3. Restart Docker daemon
4. Restart all services

### Step 2: Rebuild Freqtrade Image

After DNS is fixed:

```bash
cd /home/amdb/Desktop/abswarmtraderbot
docker-compose build --no-cache freqtrade
docker-compose up -d
```

This will:
- Install missing Python dependencies (redis, requests, psycopg2-binary)
- Load AISwarmStrategy properly
- Connect to Binance successfully

## Alternative Solutions

### Option 1: Continue with Host Networking (Quick Fix)

**Pros**:
- Works immediately
- Bypasses DNS issues
- Binance connectivity confirmed working

**Cons**:
- Less network isolation
- Can't use Docker internal service names (redis, postgres)
- Requires different environment variable configuration

**Implementation**:
1. Stop current containers: `docker stop swarm_freqtrade swarm_freqtrade_webserver`
2. Use host network compose: `docker-compose -f docker-compose.freqtrade-hostnet.yml up -d`
3. Install dependencies in running container:
   ```bash
   docker exec swarm_freqtrade_hostnet pip install redis requests psycopg2-binary
   ```
4. Restart: `docker-compose -f docker-compose.freqtrade-hostnet.yml restart`

**Note**: DNS must be working on host for pip install to succeed

### Option 2: Use Cached Docker Layer with Pre-installed Dependencies

Create a custom base image with dependencies pre-installed on a system with working DNS, then transfer to this system.

### Option 3: Manual Package Installation

Download wheel files on host (where DNS works) and install in container:

```bash
# On host
pip download redis requests psycopg2-binary -d /tmp/wheels/

# Copy to container and install
docker cp /tmp/wheels swarm_freqtrade:/tmp/
docker exec swarm_freqtrade pip install --no-index --find-links /tmp/wheels redis requests psycopg2-binary
```

## Testing the Fix

After implementing any solution, verify with:

```bash
# Test 1: DNS Resolution
docker exec swarm_freqtrade python3 -c "import socket; print(socket.gethostbyname('fapi.binance.com'))"
# Expected: IP address

# Test 2: Binance API Connection
docker exec swarm_freqtrade python3 -c "import requests; r = requests.get('https://fapi.binance.com/fapi/v1/ping'); print(r.status_code)"
# Expected: 200

# Test 3: Strategy Loading
docker logs swarm_freqtrade 2>&1 | grep -E "operational|Bot is|strategy"
# Expected: "Bot is operational"

# Test 4: Full System Check
./check_system.sh
```

## Why This Happened

From research, this is a **known issue** on Linux systems using systemd-resolved:

1. Docker's embedded DNS server (127.0.0.11) forwards queries to resolvers specified in `/etc/docker/daemon.json`
2. On systems with systemd-resolved, there can be conflicts in DNS resolution
3. The Docker daemon config had DNS servers configured, but forwarding was still failing
4. This is particularly common after Docker Desktop updates or systemd-resolved configuration changes

**References**:
- [Can not connect to binance · Issue #6066](https://github.com/freqtrade/freqtrade/issues/6066)
- [Docker proxy problem · Issue #10974](https://github.com/freqtrade/freqtrade/issues/10974)
- [Having issues to configure binance-proxy · Issue #6012](https://github.com/freqtrade/freqtrade/issues/6012)

## Recommended Action

**For immediate testing**:
1. Use host networking workaround (already done)
2. Install dependencies manually using Option 3 above

**For production**:
1. Run `./fix_docker_dns.sh` (requires sudo)
2. Rebuild containers with proper DNS
3. Return to bridge networking for better isolation

## Files Created/Modified

- `docker-compose.freqtrade-hostnet.yml` - Host networking configuration
- `fix_docker_dns.sh` - DNS fix script (requires sudo)
- `docker/freqtrade/Dockerfile` - Added redis, requests, psycopg2-binary dependencies
- `config/freqtrade_aggressive.json` - Added "strategy": "AISwarmStrategy"
- `config/freqtrade_conservative.json` - Added "strategy": "AISwarmStrategy"
- `docker-compose.yml` - Added explicit DNS servers (8.8.8.8, 8.8.4.4, 1.1.1.1)

## Next Steps

1. **You need to run** (requires sudo password):
   ```bash
   ./fix_docker_dns.sh
   ```

2. **Then verify** DNS works in containers:
   ```bash
   docker exec swarm_freqtrade python3 -c "import socket; print(socket.gethostbyname('google.com'))"
   ```

3. **Rebuild and restart**:
   ```bash
   docker-compose build --no-cache
   docker-compose up -d
   ```

4. **Verify Freqtrade is operational**:
   ```bash
   docker logs swarm_freqtrade --tail=50 | grep operational
   ```

---

**Status**: DNS issue identified and documented. Host networking workaround implemented and confirmed working for Binance connectivity. Permanent fix requires sudo access to restart Docker daemon with updated DNS configuration.
