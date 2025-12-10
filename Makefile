.PHONY: help setup dev test logs clean build stop restart backup-db restore-db

help:
	@echo "AI Swarm Trading Bot - Available Commands:"
	@echo ""
	@echo "  make setup          - Initial project setup (first time only)"
	@echo "  make dev            - Start all services in development mode"
	@echo "  make build          - Build all Docker images"
	@echo "  make stop           - Stop all services"
	@echo "  make restart        - Restart all services"
	@echo "  make test           - Run test suite"
	@echo "  make logs           - Tail logs from all services"
	@echo "  make logs-agg       - Tail aggregator logs only"
	@echo "  make logs-freq      - Tail Freqtrade logs"
	@echo "  make clean          - Stop and remove all containers, volumes, and networks"
	@echo "  make backup-db      - Backup PostgreSQL database"
	@echo "  make restore-db     - Restore PostgreSQL database (BACKUP_FILE=file.sql)"
	@echo "  make shell-agg      - Open shell in aggregator container"
	@echo "  make shell-redis    - Open Redis CLI"
	@echo "  make shell-postgres - Open PostgreSQL CLI"
	@echo "  make stats          - Show aggregator statistics"
	@echo "  make health         - Check health of all services"
	@echo ""

setup:
	@echo "🚀 Setting up AI Swarm Trading Bot..."
	@if [ ! -f .env ]; then \
		echo "📝 Creating .env file from template..."; \
		cp .env.example .env; \
		echo "⚠️  Please edit .env with your API keys before running 'make dev'"; \
	else \
		echo "✅ .env file already exists"; \
	fi
	@echo "📦 Installing Python dependencies..."
	venv/bin/pip install -r requirements.txt
	@echo "🐳 Building Docker images..."
	DOCKER_BUILDKIT=0 docker compose build
	@echo "✅ Setup complete! Run 'make dev' to start the system."

dev:
	@echo "🚀 Starting all services in development mode..."
	docker compose up -d
	@echo ""
	@echo "✅ Services started! Access points:"
	@echo "   📊 Grafana:             http://localhost:3000"
	@echo "   🔄 n8n:                 http://localhost:5678"
	@echo "   📈 Prometheus:          http://localhost:9090"
	@echo "   🤖 Freqtrade Aggressive: http://localhost:8080"
	@echo "   🤖 Freqtrade Conservative: http://localhost:8081"
	@echo "   🔌 Signal Aggregator:   http://localhost:8000"
	@echo ""
	@echo "Run 'make logs' to view logs or 'make health' to check service health"

build:
	@echo "🔨 Building Docker images..."
	docker compose build --no-cache

stop:
	@echo "🛑 Stopping all services..."
	docker compose stop

restart:
	@echo "🔄 Restarting all services..."
	docker compose restart
	@echo "✅ Services restarted"

test:
	@echo "🧪 Running test suite..."
	PYTHONPATH=$(PWD) venv/bin/python3 -m pytest -s tests/ -v --cov=aggregator --cov=strategies --cov-report=html --cov-report=term --rootdir=$(PWD)
	@echo "📊 Coverage report generated in htmlcov/index.html"

logs:
	@echo "📜 Tailing logs from all services (Ctrl+C to exit)..."
	docker compose logs -f

logs-agg:
	@echo "📜 Tailing Signal Aggregator logs..."
	docker compose logs -f signal_aggregator

logs-freq:
	@echo "📜 Tailing Freqtrade logs..."
	docker compose logs -f freqtrade_aggressive freqtrade_conservative

logs-redis:
	@echo "📜 Tailing Redis logs..."
	docker compose logs -f redis

logs-postgres:
	@echo "📜 Tailing PostgreSQL logs..."
	docker compose logs -f postgres

clean:
	@echo "🧹 Cleaning up containers, volumes, and networks..."
	@/bin/bash -c 'read -p "⚠️  This will remove all data! Are you sure? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		docker compose down -v; \
		echo "✅ Cleanup complete"; \
	else \
		echo "❌ Cleanup cancelled"; \
	fi'

backup-db:
	@echo "💾 Backing up PostgreSQL database..."
	@mkdir -p backups
	@TIMESTAMP=$$(date +%Y%m%d_%H%M%S); \
	docker compose exec -T postgres pg_dump -U swarm_user swarm_db > backups/backup_$$TIMESTAMP.sql
	@echo "✅ Database backed up to backups/backup_$$TIMESTAMP.sql"

restore-db:
	@if [ -z "$(BACKUP_FILE)" ]; then \
		echo "❌ Error: BACKUP_FILE not specified"; \
		echo "Usage: make restore-db BACKUP_FILE=backups/backup_20240101_120000.sql"; \
		exit 1; \
	fi
	@echo "🔄 Restoring database from $(BACKUP_FILE)..."
	@read -p "⚠️  This will overwrite existing data! Continue? [y/N] " -n 1 -r; \
	echo; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		cat $(BACKUP_FILE) | docker compose exec -T postgres psql -U swarm_user swarm_db; \
		echo "✅ Database restored from $(BACKUP_FILE)"; \
	else \
		echo "❌ Restore cancelled"; \
	fi

shell-agg:
	@echo "🐚 Opening shell in Signal Aggregator container..."
	docker compose exec signal_aggregator /bin/bash

shell-redis:
	@echo "🐚 Opening Redis CLI..."
	docker compose exec redis redis-cli

shell-postgres:
	@echo "🐚 Opening PostgreSQL CLI..."
	docker compose exec postgres psql -U swarm_user swarm_db

stats:
	@echo "📊 Fetching aggregator statistics..."
	@curl -s http://localhost:8000/stats | python3 -m json.tool

health:
	@echo "🏥 Checking service health..."
	@echo ""
	@echo "Signal Aggregator:"
	@curl -s http://localhost:8000/health | python3 -m json.tool || echo "❌ Aggregator not responding"
	@echo ""
	@echo "Redis:"
	@docker compose exec -T redis redis-cli ping || echo "❌ Redis not responding"
	@echo ""
	@echo "PostgreSQL:"
	@docker compose exec -T postgres pg_isready -U swarm_user || echo "❌ PostgreSQL not responding"
	@echo ""
	@echo "Docker Services:"
	@docker compose ps

ps:
	@echo "🐳 Docker service status:"
	@docker compose ps

metrics:
	@echo "📊 Fetching Prometheus metrics..."
	@curl -s http://localhost:9091/metrics | grep -E "^(signal|consensus|trade)_"

# Development helpers
install-dev:
	@echo "📦 Installing development dependencies..."
	pip install -r requirements-dev.txt
	pip install -e .

format:
	@echo "🎨 Formatting code with black..."
	black aggregator/ strategies/ tests/

lint:
	@echo "🔍 Linting code..."
	flake8 aggregator/ strategies/ tests/
	mypy aggregator/ strategies/

# Quick access to important URLs
urls:
	@echo "📍 Service URLs:"
	@echo ""
	@echo "Grafana:             http://localhost:3000"
	@echo "n8n:                 http://localhost:5678"
	@echo "Prometheus:          http://localhost:9090"
	@echo "Freqtrade Aggressive: http://localhost:8080"
	@echo "Freqtrade Conservative: http://localhost:8081"
	@echo "Signal Aggregator:   http://localhost:8000"
	@echo "Signal Aggregator Docs: http://localhost:8000/docs"
	@echo ""

# Monitor Redis pubsub
monitor-redis:
	@echo "👀 Monitoring Redis pub/sub (Ctrl+C to exit)..."
	docker compose exec redis redis-cli MONITOR

# Watch consensus signals
watch-consensus:
	@echo "👀 Watching consensus signals for BTC/USDT 5m..."
	@while true; do \
		clear; \
		date; \
		echo ""; \
		curl -s http://localhost:8000/consensus/BTC-USDT/5m 2>/dev/null | python3 -m json.tool || echo "No consensus yet"; \
		sleep 5; \
	done
