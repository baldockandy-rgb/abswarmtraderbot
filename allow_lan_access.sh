#!/bin/bash
# Script to allow LAN access to monitoring dashboards

echo "Allowing LAN access to monitoring services..."

# Allow Grafana (port 3000)
sudo ufw allow from 192.168.0.0/16 to any port 3000 comment 'Grafana Dashboard LAN Access'

# Allow Prometheus (port 9090)
sudo ufw allow from 192.168.0.0/16 to any port 9090 comment 'Prometheus LAN Access'

# Allow Signal Aggregator API (port 8000)
sudo ufw allow from 192.168.0.0/16 to any port 8000 comment 'Signal Aggregator API LAN Access'

echo ""
echo "✅ Firewall rules added successfully!"
echo ""
echo "You can now access the dashboards from any device on your LAN:"
echo "  - Grafana:          http://192.168.8.129:3000"
echo "  - Prometheus:       http://192.168.8.129:9090"
echo "  - Aggregator API:   http://192.168.8.129:8000"
echo "  - API Docs:         http://192.168.8.129:8000/docs"
echo ""
echo "Grafana credentials (check .env file or defaults):"
echo "  - Username: admin"
echo "  - Password: Check GRAFANA_PASSWORD in .env or 'changeme' if not set"
echo ""
echo "Current firewall status:"
sudo ufw status numbered
