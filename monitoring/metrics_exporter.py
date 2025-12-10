"""
Prometheus Metrics Exporter for AI Swarm Trading Bot
Exposes custom metrics for Prometheus scraping
"""

import os
import time
import logging
from typing import Dict, Optional
import redis
import psycopg2
from psycopg2.extras import RealDictCursor
from prometheus_client import start_http_server, Gauge, Counter, Histogram
from prometheus_client import Info

# Import requests only if available
try:
    import requests
    REQUESTS_AVAILABLE = True
except ImportError:
    REQUESTS_AVAILABLE = False
    logging.warning("requests module not available, aggregator API metrics will be disabled")

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Define Prometheus metrics
# Signal metrics
signals_received = Counter(
    'signals_received_total',
    'Total number of signals received',
    ['source', 'signal_type', 'pair']
)

signals_rejected = Counter(
    'signals_rejected_total',
    'Total number of signals rejected',
    ['reason']
)

consensus_generated = Counter(
    'consensus_generated_total',
    'Total number of consensus signals generated',
    ['pair', 'signal_type']
)

consensus_confidence = Gauge(
    'consensus_confidence',
    'Current consensus confidence level',
    ['pair', 'timeframe']
)

consensus_contributing_signals = Gauge(
    'consensus_contributing_signals',
    'Number of signals contributing to consensus',
    ['pair', 'timeframe']
)

# Processing metrics
signal_processing_duration = Histogram(
    'signal_processing_duration_seconds',
    'Time taken to process signals',
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0, 10.0]
)

consensus_generation_duration = Histogram(
    'consensus_generation_duration_seconds',
    'Time taken to generate consensus',
    buckets=[0.1, 0.5, 1.0, 2.0, 5.0]
)

# Database metrics
db_query_duration = Histogram(
    'db_query_duration_seconds',
    'Database query duration',
    ['operation'],
    buckets=[0.01, 0.05, 0.1, 0.5, 1.0, 5.0]
)

db_connection_pool_size = Gauge(
    'db_connection_pool_size',
    'Database connection pool size'
)

# Redis metrics
redis_queue_length = Gauge(
    'redis_queue_length',
    'Length of Redis queues',
    ['queue_name']
)

redis_pubsub_channels = Gauge(
    'redis_pubsub_channels',
    'Number of active pub/sub channels'
)

# Trading metrics
active_pairs = Gauge(
    'active_pairs',
    'Number of actively traded pairs'
)

signal_buffer_size = Gauge(
    'signal_buffer_size',
    'Number of signals in buffer',
    ['pair', 'timeframe']
)

# System info
system_info = Info(
    'swarm_bot_info',
    'AI Swarm Trading Bot system information'
)

# Additional metrics for Grafana dashboard compatibility
signals_by_source = Gauge(
    'signals_by_source',
    'Number of signals by source',
    ['source']
)

signal_confidence = Gauge(
    'signal_confidence',
    'Average signal confidence',
    ['pair', 'timeframe']
)

consensus_conflicts_total = Counter(
    'consensus_conflicts_total',
    'Total number of consensus conflicts detected'
)

pending_signals_count = Gauge(
    'pending_signals_count',
    'Number of pending signals in buffer'
)

postgres_connected = Gauge(
    'postgres_connected',
    'PostgreSQL connection status (1=connected, 0=disconnected)'
)

redis_connected = Gauge(
    'redis_connected',
    'Redis connection status (1=connected, 0=disconnected)'
)

consensus_quality_score = Gauge(
    'consensus_quality_score',
    'Consensus quality score',
    ['pair', 'timeframe']
)

source_success_rate = Gauge(
    'source_success_rate',
    'Success rate by source',
    ['source']
)


class MetricsExporter:
    """Exports metrics from Redis and PostgreSQL to Prometheus"""

    def __init__(
        self,
        redis_host: str = "localhost",
        redis_port: int = 6379,
        postgres_host: str = "localhost",
        postgres_port: int = 5432,
        postgres_db: str = "swarm_db",
        postgres_user: str = "swarm_user",
        postgres_password: Optional[str] = None
    ):
        self.redis_host = redis_host
        self.redis_port = redis_port

        # Validate required parameters
        if not postgres_password:
            raise ValueError("postgres_password is required and must be set via environment variable POSTGRES_PASSWORD")

        self.pg_params = {
            'host': postgres_host,
            'port': postgres_port,
            'database': postgres_db,
            'user': postgres_user,
            'password': postgres_password
        }

        self.redis_client: Optional[redis.Redis] = None
        self.pg_conn = None

        # Set system info
        system_info.info({
            'version': '1.0.0',
            'environment': os.getenv('ENVIRONMENT', 'development')
        })

    def connect(self) -> None:
        """Connect to Redis and PostgreSQL"""
        try:
            # Connect to Redis
            self.redis_client = redis.Redis(
                host=self.redis_host,
                port=self.redis_port,
                decode_responses=True
            )
            self.redis_client.ping()
            logger.info("Connected to Redis")

            # Connect to PostgreSQL
            self.pg_conn = psycopg2.connect(**self.pg_params)
            logger.info("Connected to PostgreSQL")

        except Exception as e:
            logger.error(f"Connection error: {e}")
            raise

    def disconnect(self) -> None:
        """Disconnect from Redis and PostgreSQL"""
        try:
            if self.redis_client:
                self.redis_client.close()
                logger.info("Disconnected from Redis")
        except Exception as e:
            logger.error(f"Error disconnecting from Redis: {e}")

        try:
            if self.pg_conn:
                self.pg_conn.close()
                logger.info("Disconnected from PostgreSQL")
        except Exception as e:
            logger.error(f"Error disconnecting from PostgreSQL: {e}")

    def collect_signal_metrics(self) -> None:
        """Collect signal-related metrics from database"""
        if not self.pg_conn:
            postgres_connected.set(0)
            return

        try:
            postgres_connected.set(1)

            with self.pg_conn.cursor(cursor_factory=RealDictCursor) as cursor:
                # Count signals by source (all time)
                cursor.execute("""
                    SELECT
                        source,
                        COUNT(*) as count
                    FROM signals
                    GROUP BY source
                """)

                for row in cursor.fetchall():
                    signals_by_source.labels(source=row['source']).set(row['count'])

                # Count signals by source and type in last hour (for rate calculations)
                cursor.execute("""
                    SELECT
                        source,
                        signal_type,
                        pair,
                        COUNT(*) as count
                    FROM signals
                    WHERE timestamp > NOW() - INTERVAL '1 hour'
                    GROUP BY source, signal_type, pair
                """)

                # Note: Not using inc() anymore, counters will be tracked by total signals

                # Count consensus signals in last hour
                cursor.execute("""
                    SELECT
                        pair,
                        signal_type,
                        COUNT(*) as count
                    FROM consensus_signals
                    WHERE timestamp > NOW() - INTERVAL '1 hour'
                    GROUP BY pair, signal_type
                """)

                # Get latest consensus confidence and quality per pair
                cursor.execute("""
                    SELECT DISTINCT ON (pair, timeframe)
                        pair,
                        timeframe,
                        confidence,
                        contributing_signals,
                        metadata
                    FROM consensus_signals
                    ORDER BY pair, timeframe, timestamp DESC
                """)

                for row in cursor.fetchall():
                    consensus_confidence.labels(
                        pair=row['pair'],
                        timeframe=row['timeframe']
                    ).set(float(row['confidence']))

                    consensus_contributing_signals.labels(
                        pair=row['pair'],
                        timeframe=row['timeframe']
                    ).set(row['contributing_signals'])

                    # Extract quality score from metadata if available
                    if row['metadata'] and 'quality' in row['metadata']:
                        consensus_quality_score.labels(
                            pair=row['pair'],
                            timeframe=row['timeframe']
                        ).set(float(row['metadata']['quality']))

                # Get average signal confidence per pair/timeframe (recent signals)
                cursor.execute("""
                    SELECT
                        pair,
                        timeframe,
                        AVG(confidence) as avg_confidence
                    FROM signals
                    WHERE timestamp > NOW() - INTERVAL '15 minutes'
                    GROUP BY pair, timeframe
                """)

                for row in cursor.fetchall():
                    signal_confidence.labels(
                        pair=row['pair'],
                        timeframe=row['timeframe']
                    ).set(float(row['avg_confidence']))

                # Get source performance (success rates)
                cursor.execute("""
                    SELECT DISTINCT ON (source)
                        source,
                        success_rate
                    FROM source_performance_history
                    ORDER BY source, timestamp DESC
                """)

                for row in cursor.fetchall():
                    source_success_rate.labels(source=row['source']).set(float(row['success_rate']))

        except Exception as e:
            logger.error(f"Error collecting signal metrics: {e}")
            postgres_connected.set(0)

    def collect_redis_metrics(self) -> None:
        """Collect Redis metrics"""
        if not self.redis_client:
            redis_connected.set(0)
            return

        try:
            # Test connection
            self.redis_client.ping()
            redis_connected.set(1)

            # Get info about pub/sub
            pubsub_info = self.redis_client.execute_command('PUBSUB', 'CHANNELS')
            redis_pubsub_channels.set(len(pubsub_info))

            # Check queue lengths (if using lists for queuing)
            for queue_name in ['signals', 'consensus', 'trades']:
                try:
                    length = self.redis_client.llen(queue_name)
                    redis_queue_length.labels(queue_name=queue_name).set(length)
                except redis.ResponseError as e:
                    logger.warning(f"Failed to get queue length for {queue_name}: {e}")

        except Exception as e:
            logger.error(f"Error collecting Redis metrics: {e}")
            redis_connected.set(0)

    def collect_trading_metrics(self) -> None:
        """Collect trading-related metrics"""
        if not self.pg_conn:
            return

        try:
            with self.pg_conn.cursor() as cursor:
                # Count active pairs
                cursor.execute("""
                    SELECT COUNT(DISTINCT pair) as count
                    FROM consensus_signals
                    WHERE timestamp > NOW() - INTERVAL '1 hour'
                """)
                result = cursor.fetchone()
                if result:
                    active_pairs.set(result[0])

        except Exception as e:
            logger.error(f"Error collecting trading metrics: {e}")

    def collect_aggregator_metrics(self) -> None:
        """Collect metrics from signal aggregator API"""
        if not REQUESTS_AVAILABLE:
            logger.debug("Skipping aggregator metrics (requests module not available)")
            return

        try:
            # Get stats from aggregator API
            aggregator_url = os.getenv("AGGREGATOR_URL", "http://signal_aggregator:8000")
            response = requests.get(f"{aggregator_url}/stats", timeout=5)

            if response.status_code == 200:
                data = response.json()

                # Set pending signals count
                if 'pending_signals' in data:
                    pending_signals_count.set(data['pending_signals'])

                # Set signals by source from buffer state
                if 'source_performance' in data:
                    for source, perf in data['source_performance'].items():
                        if 'total_signals' in perf:
                            signals_by_source.labels(source=source).set(perf['total_signals'])

        except Exception as e:
            logger.warning(f"Failed to collect aggregator metrics: {e}")

    def collect_all_metrics(self) -> None:
        """Collect all metrics"""
        logger.debug("Collecting metrics...")

        try:
            self.collect_signal_metrics()
            self.collect_redis_metrics()
            self.collect_trading_metrics()
            self.collect_aggregator_metrics()
        except Exception as e:
            logger.error(f"Error collecting metrics: {e}")

    def run(self, interval: int = 15) -> None:
        """
        Run metrics collection loop

        Args:
            interval: Collection interval in seconds
        """
        logger.info(f"Starting metrics exporter (interval: {interval}s)")

        try:
            while True:
                try:
                    self.collect_all_metrics()
                    time.sleep(interval)
                except KeyboardInterrupt:
                    logger.info("Metrics exporter stopped")
                    break
                except Exception as e:
                    logger.error(f"Error in metrics loop: {e}", exc_info=True)
                    time.sleep(interval)
        finally:
            # Cleanup connections on exit
            self.disconnect()


def main():
    """Main entry point"""
    # Get configuration from environment
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))
    postgres_host = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_db = os.getenv("POSTGRES_DB", "swarm_db")
    postgres_user = os.getenv("POSTGRES_USER", "swarm_user")
    postgres_password = os.getenv("POSTGRES_PASSWORD", "changeme")
    metrics_port = int(os.getenv("METRICS_PORT", "9091"))

    # Initialize exporter
    exporter = MetricsExporter(
        redis_host=redis_host,
        redis_port=redis_port,
        postgres_host=postgres_host,
        postgres_port=postgres_port,
        postgres_db=postgres_db,
        postgres_user=postgres_user,
        postgres_password=postgres_password
    )

    # Connect to services
    exporter.connect()

    # Start Prometheus HTTP server
    start_http_server(metrics_port)
    logger.info(f"Metrics server started on port {metrics_port}")

    # Run metrics collection loop
    exporter.run(interval=15)


if __name__ == "__main__":
    main()
