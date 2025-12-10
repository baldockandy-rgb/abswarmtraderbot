#!/bin/bash
# Script to fix Docker DNS configuration

echo "Creating updated Docker daemon.json with working DNS servers..."

# Backup existing daemon.json
sudo cp /etc/docker/daemon.json /etc/docker/daemon.json.backup

# Update daemon.json with DNS servers that actually work
sudo tee /etc/docker/daemon.json > /dev/null <<EOF
{
  "dns": ["192.168.8.1", "8.8.8.8", "1.1.1.1"]
}
EOF

echo "Restarting Docker daemon..."
sudo systemctl restart docker

echo "Waiting for Docker to restart..."
sleep 5

echo "Starting services..."
cd /home/amdb/Desktop/abswarmtraderbot
docker-compose up -d

echo "Docker DNS fixed! Containers should now be able to resolve DNS properly."
echo "Test with: docker exec swarm_freqtrade python3 -c \"import socket; print(socket.gethostbyname('google.com'))\""
