"""
Signal Aggregator - Core consensus engine for AI trading signals
ENHANCED VERSION with asyncpg and connection pooling
"""

import os
import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from enum import Enum
import redis.asyncio as aioredis
import asyncpg
from dataclasses import dataclass, asdict
import statistics
from collections import defaultdict

# Configure logging
logging.basicConfig(
    level=os.getenv('LOG_LEVEL', 'INFO').upper(),
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class SignalType(Enum):
    """Types of trading signals"""
    LONG = "long"
    SHORT = "short"
    CLOSE_LONG = "close_long"
    CLOSE_SHORT = "close_short"
    NEUTRAL = "neutral"


class SignalSource(Enum):
    """AI Agent sources"""
    MARKET_ANALYSIS = "market_analysis"
    SENTIMENT = "sentiment"
    WHALE_TRACKING = "whale_tracking"
    FUNDING_RATE = "funding_rate"
    TECHNICAL = "technical"
    ON_CHAIN = "on_chain"


@dataclass
class Signal:
    """Individual trading signal from an AI agent"""
    source: str
    signal_type: SignalType
    pair: str
    confidence: float  # 0.0 to 1.0
    timeframe: str
    timestamp: datetime
    metadata: Dict[str, Any]
    reasoning: Optional[str] = None

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['signal_type'] = self.signal_type.value
        data['timestamp'] = self.timestamp.isoformat()
        return data


@dataclass
class ConsensusSignal:
    """Aggregated consensus signal for Freqtrade"""
    pair: str
    signal_type: SignalType
    confidence: float
    timeframe: str
    timestamp: datetime
    contributing_signals: int
    weighted_score: float
    sources: List[str]
    metadata: Dict[str, Any]

    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        data = asdict(self)
        data['signal_type'] = self.signal_type.value
        data['timestamp'] = self.timestamp.isoformat()
        return data


class SignalAggregator:
    """
    Aggregates signals from multiple AI agents and creates consensus
    for Freqtrade strategy execution.

    ENHANCED with asyncpg connection pooling and improved performance.
    """

    # Signal weights by source (can be adjusted based on performance)
    SOURCE_WEIGHTS = {
        SignalSource.MARKET_ANALYSIS.value: 1.2,
        SignalSource.SENTIMENT.value: 0.9,
        SignalSource.WHALE_TRACKING.value: 1.3,
        SignalSource.FUNDING_RATE.value: 1.0,
        SignalSource.TECHNICAL.value: 1.1,
        SignalSource.ON_CHAIN.value: 1.2,
    }

    # Minimum confidence threshold for consensus
    MIN_CONSENSUS_CONFIDENCE = float(os.getenv("MIN_CONSENSUS_CONFIDENCE", 0.65))

    # Minimum number of agreeing signals
    MIN_AGREEING_SIGNALS = int(os.getenv("MIN_AGREEING_SIGNALS", 2))

    # Signal expiration time (minutes)
    SIGNAL_EXPIRATION_MINUTES = int(os.getenv("SIGNAL_EXPIRATION_MINUTES", 15))

    # Conflict threshold - when disagreement is too high, don't trade
    CONFLICT_THRESHOLD = float(os.getenv("CONFLICT_THRESHOLD", 0.4))  # 40% disagreement triggers conflict warning

    # Weight calculation factors
    BASE_WEIGHT_FACTOR = 0.7  # 70% base weight
    ADAPTIVE_WEIGHT_FACTOR = 0.3  # 30% adaptive weight
    ADAPTIVE_WEIGHT_MULTIPLIER = 2.0  # Multiplier for adaptive factor

    # Conflict penalty factor
    CONFLICT_PENALTY_FACTOR = 0.5  # Maximum 50% confidence reduction

    # Redis signal expiration (seconds)
    REDIS_SIGNAL_EXPIRATION = 300  # 5 minutes

    # Performance tracking - exponential moving average alpha
    PERFORMANCE_EMA_ALPHA = 0.2  # 20% weight for new results, 80% for history

    # Connection pool settings
    PG_POOL_MIN_SIZE = 2
    PG_POOL_MAX_SIZE = 10
    REDIS_POOL_MAX_CONNECTIONS = 10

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
        self.redis_client: Optional[aioredis.Redis] = None
        self.redis_pool: Optional[aioredis.ConnectionPool] = None

        # Validate required parameters
        if not postgres_password:
            raise ValueError("postgres_password is required and must be set via environment variable POSTGRES_PASSWORD")

        # PostgreSQL connection params for asyncpg
        self.postgres_host = postgres_host
        self.postgres_port = postgres_port
        self.postgres_db = postgres_db
        self.postgres_user = postgres_user
        self.postgres_password = postgres_password
        self.pg_pool: Optional[asyncpg.Pool] = None

        # Signal buffer for aggregation
        self.signal_buffer: Dict[str, List[Signal]] = defaultdict(list)

        # Lock for protecting signal buffer from race conditions
        self.buffer_lock = asyncio.Lock()

        # Performance tracking for adaptive weights
        self.source_performance: Dict[str, Dict[str, float]] = defaultdict(lambda: {
            'success_rate': 0.5,  # Start neutral
            'total_signals': 0,
            'successful_signals': 0
        })

        logger.info("SignalAggregator initialized (enhanced with asyncpg)")

    async def connect(self) -> None:
        """Connect to Redis and PostgreSQL with connection pooling"""
        try:
            # Connect to Redis with connection pool
            self.redis_pool = aioredis.ConnectionPool.from_url(
                f"redis://{self.redis_host}:{self.redis_port}",
                max_connections=self.REDIS_POOL_MAX_CONNECTIONS,
                decode_responses=True
            )
            self.redis_client = aioredis.Redis(connection_pool=self.redis_pool)
            await self.redis_client.ping()
            logger.info(f"Connected to Redis with pool (max_connections={self.REDIS_POOL_MAX_CONNECTIONS})")

            # Connect to PostgreSQL with connection pool
            self.pg_pool = await asyncpg.create_pool(
                host=self.postgres_host,
                port=self.postgres_port,
                database=self.postgres_db,
                user=self.postgres_user,
                password=self.postgres_password,
                min_size=self.PG_POOL_MIN_SIZE,
                max_size=self.PG_POOL_MAX_SIZE,
                command_timeout=60
            )
            logger.info(f"Connected to PostgreSQL pool (min={self.PG_POOL_MIN_SIZE}, max={self.PG_POOL_MAX_SIZE})")

            # Verify required tables exist
            await self._verify_tables_exist()

        except Exception as e:
            logger.error(f"Connection error: {e}")
            raise

    async def _verify_tables_exist(self) -> None:
        """Verify that all required database tables exist"""
        required_tables = ['signals', 'consensus_signals', 'trades', 'source_performance_history']

        try:
            async with self.pg_pool.acquire() as conn:
                existing_tables = await conn.fetch("""
                    SELECT tablename FROM pg_tables
                    WHERE schemaname = 'public'
                    AND tablename = ANY($1)
                """, required_tables)

                existing_table_names = [row['tablename'] for row in existing_tables]
                missing_tables = set(required_tables) - set(existing_table_names)

                if missing_tables:
                    logger.error(f"Missing required tables: {missing_tables}")
                    logger.error("Please run: docker-compose exec postgres psql -U swarm_user -d swarm_db -f /docker-entrypoint-initdb.d/init.sql")
                    raise RuntimeError(f"Database tables not initialized. Missing: {missing_tables}")

                logger.info(f"All required database tables exist: {existing_table_names}")

        except Exception as e:
            logger.error(f"Error verifying tables: {e}")
            raise

    async def disconnect(self) -> None:
        """Disconnect from Redis and PostgreSQL"""
        if self.redis_client:
            await self.redis_client.close()
        if self.redis_pool:
            await self.redis_pool.disconnect()
            logger.info("Disconnected from Redis pool")

        if self.pg_pool:
            await self.pg_pool.close()
            logger.info("Disconnected from PostgreSQL pool")

    async def receive_signal(self, signal: Signal) -> None:
        """
        Receive and process a signal from an AI agent

        Args:
            signal: Signal object from AI agent
        """
        try:
            # Validate signal
            if not self._validate_signal(signal):
                logger.warning(f"Invalid signal received: {signal}")
                return

            # Store in buffer with lock protection
            key = f"{signal.pair}:{signal.timeframe}"
            async with self.buffer_lock:
                self.signal_buffer[key].append(signal)

            # Publish to Redis for real-time monitoring
            await self._publish_signal(signal)

            # Store in PostgreSQL for analytics
            await self._store_signal_db(signal)

            logger.info(
                f"Received signal: {signal.source} - {signal.signal_type.value} "
                f"{signal.pair} (confidence: {signal.confidence:.2f})"
            )

        except Exception as e:
            logger.error(f"Error receiving signal: {e}", exc_info=True)

    async def generate_consensus(self, pair: str, timeframe: str) -> Optional[ConsensusSignal]:
        """
        Generate consensus signal from collected AI signals

        Args:
            pair: Trading pair (e.g., "BTC/USDT")
            timeframe: Timeframe (e.g., "5m", "15m", "1h")

        Returns:
            ConsensusSignal if consensus reached, None otherwise
        """
        try:
            key = f"{pair}:{timeframe}"

            # Use lock to protect buffer access
            async with self.buffer_lock:
                signals = self.signal_buffer.get(key, [])

                if not signals:
                    return None

                # Remove expired signals
                signals = self._filter_expired_signals(signals)
                self.signal_buffer[key] = signals

                if len(signals) < self.MIN_AGREEING_SIGNALS:
                    return None

                # Calculate consensus (doesn't modify buffer, safe outside lock)
                consensus = self._calculate_consensus(signals, pair, timeframe)

                # Clear processed signals if consensus reached
                if consensus and consensus.confidence >= self.MIN_CONSENSUS_CONFIDENCE:
                    self.signal_buffer[key] = []
                else:
                    consensus = None

            # Publish and store outside lock to avoid blocking buffer
            if consensus:
                # Publish consensus to Redis
                await self._publish_consensus(consensus)

                # Store in database
                await self._store_consensus_db(consensus)

                logger.info(
                    f"Consensus reached: {consensus.signal_type.value} {pair} "
                    f"(confidence: {consensus.confidence:.2f}, "
                    f"sources: {consensus.contributing_signals})"
                )

                return consensus

            return None

        except Exception as e:
            logger.error(f"Error generating consensus: {e}", exc_info=True)
            return None

    def _validate_signal(self, signal: Signal) -> bool:
        """Validate signal data"""
        if not 0.0 <= signal.confidence <= 1.0:
            return False
        if signal.signal_type not in SignalType:
            return False
        return True

    def _filter_expired_signals(self, signals: List[Signal]) -> List[Signal]:
        """Remove signals older than expiration time"""
        cutoff = datetime.now() - timedelta(minutes=self.SIGNAL_EXPIRATION_MINUTES)
        return [s for s in signals if s.timestamp > cutoff]

    def _calculate_consensus(
        self,
        signals: List[Signal],
        pair: str,
        timeframe: str
    ) -> Optional[ConsensusSignal]:
        """
        Calculate weighted consensus from multiple signals

        Uses voting mechanism with source-based weighting, adaptive performance,
        and conflict detection
        """
        # Group by signal type
        signal_groups = defaultdict(list)
        for signal in signals:
            signal_groups[signal.signal_type].append(signal)

        # Calculate weighted scores for each signal type
        scores = {}
        for sig_type, sig_list in signal_groups.items():
            weighted_sum = 0
            total_weight = 0

            for signal in sig_list:
                # Base weight from config
                base_weight = self.SOURCE_WEIGHTS.get(signal.source, 1.0)

                # Adaptive weight based on historical performance
                perf = self.source_performance[signal.source]
                adaptive_factor = perf['success_rate']

                # Combined weight using defined factors
                final_weight = (self.BASE_WEIGHT_FACTOR * base_weight) + (self.ADAPTIVE_WEIGHT_FACTOR * adaptive_factor * self.ADAPTIVE_WEIGHT_MULTIPLIER)

                weighted_sum += signal.confidence * final_weight
                total_weight += final_weight

            scores[sig_type] = weighted_sum / total_weight if total_weight > 0 else 0

        # Find signal type with highest weighted score
        if not scores:
            return None

        best_signal_type = max(scores, key=scores.get)
        best_score = scores[best_signal_type]

        # CONFLICT DETECTION: Check if signals are too divided
        total_signals = len(signals)
        non_agreeing = sum(len(sigs) for st, sigs in signal_groups.items() if st != best_signal_type)
        conflict_ratio = non_agreeing / total_signals if total_signals > 0 else 0

        has_conflict = conflict_ratio > self.CONFLICT_THRESHOLD

        # Get all signals that contributed to consensus
        contributing = signal_groups[best_signal_type]

        # Calculate final confidence (average of contributing signals)
        confidences = [s.confidence for s in contributing]
        avg_confidence = statistics.mean(confidences)

        # REDUCE confidence if conflict detected
        if has_conflict:
            avg_confidence *= (1 - conflict_ratio * self.CONFLICT_PENALTY_FACTOR)
            logger.warning(
                f"Signal conflict detected for {pair}: {conflict_ratio:.1%} disagreement. "
                f"Confidence reduced from {statistics.mean(confidences):.2f} to {avg_confidence:.2f}"
            )

        # Aggregate metadata with enhanced insights
        metadata = {
            'signal_count': len(signals),
            'contributing_count': len(contributing),
            'confidence_std': statistics.stdev(confidences) if len(confidences) > 1 else 0,
            'conflict_ratio': conflict_ratio,
            'has_conflict': has_conflict,
            'source_distribution': {
                source: len([s for s in signals if s.source == source])
                for source in set(s.source for s in signals)
            },
            'signal_type_distribution': {
                st.value: len(sigs) for st, sigs in signal_groups.items()
            },
            'quality_score': self._calculate_quality_score(contributing)
        }

        return ConsensusSignal(
            pair=pair,
            signal_type=best_signal_type,
            confidence=avg_confidence,
            timeframe=timeframe,
            timestamp=datetime.now(),
            contributing_signals=len(contributing),
            weighted_score=best_score,
            sources=[s.source for s in contributing],
            metadata=metadata
        )

    def _calculate_quality_score(self, signals: List[Signal]) -> float:
        """
        Calculate overall quality score for a set of signals

        Factors:
        - Source diversity (more diverse = better)
        - Confidence agreement (less variance = better)
        - Historical source performance
        """
        if not signals:
            return 0.0

        # Diversity score: unique sources / total signals
        unique_sources = len(set(s.source for s in signals))
        diversity_score = unique_sources / len(signals)

        # Agreement score: 1 - coefficient of variation
        confidences = [s.confidence for s in signals]
        mean_conf = statistics.mean(confidences)
        std_conf = statistics.stdev(confidences) if len(confidences) > 1 else 0
        cv = std_conf / mean_conf if mean_conf > 0 else 1
        agreement_score = max(0, 1 - cv)

        # Performance score: average historical success rate
        perf_scores = [self.source_performance[s.source]['success_rate'] for s in signals]
        performance_score = statistics.mean(perf_scores)

        # Weighted combination
        quality = (
            0.3 * diversity_score +
            0.3 * agreement_score +
            0.4 * performance_score
        )

        return round(quality, 3)

    async def _publish_signal(self, signal: Signal) -> None:
        """Publish individual signal to Redis"""
        if not self.redis_client:
            return

        channel = f"signal:{signal.pair}:{signal.timeframe}"
        await self.redis_client.publish(channel, json.dumps(signal.to_dict()))

    async def _publish_consensus(self, consensus: ConsensusSignal) -> None:
        """Publish consensus signal to Redis for Freqtrade consumption"""
        if not self.redis_client:
            return

        # Publish to consensus channel
        channel = f"consensus:{consensus.pair}:{consensus.timeframe}"
        await self.redis_client.publish(channel, json.dumps(consensus.to_dict()))

        # Also store in a hash for quick retrieval
        key = f"consensus:latest:{consensus.pair}:{consensus.timeframe}"
        await self.redis_client.setex(
            key,
            self.REDIS_SIGNAL_EXPIRATION,
            json.dumps(consensus.to_dict())
        )

    async def _store_signal_db(self, signal: Signal) -> None:
        """Store signal in PostgreSQL for analytics"""
        if not self.pg_pool:
            return

        try:
            async with self.pg_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO signals (
                        source, signal_type, pair, confidence, timeframe,
                        timestamp, metadata, reasoning
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
                """,
                    signal.source,
                    signal.signal_type.value,
                    signal.pair,
                    signal.confidence,
                    signal.timeframe,
                    signal.timestamp,
                    json.dumps(signal.metadata),
                    signal.reasoning
                )
        except Exception as e:
            logger.error(f"Error storing signal in DB: {e}")

    async def _store_consensus_db(self, consensus: ConsensusSignal) -> None:
        """Store consensus signal in PostgreSQL"""
        if not self.pg_pool:
            return

        try:
            async with self.pg_pool.acquire() as conn:
                await conn.execute("""
                    INSERT INTO consensus_signals (
                        pair, signal_type, confidence, timeframe, timestamp,
                        contributing_signals, weighted_score, sources, metadata
                    ) VALUES ($1, $2, $3, $4, $5, $6, $7, $8, $9)
                """,
                    consensus.pair,
                    consensus.signal_type.value,
                    consensus.confidence,
                    consensus.timeframe,
                    consensus.timestamp,
                    consensus.contributing_signals,
                    consensus.weighted_score,
                    json.dumps(consensus.sources),
                    json.dumps(consensus.metadata)
                )
        except Exception as e:
            logger.error(f"Error storing consensus in DB: {e}")

    async def get_latest_consensus(
        self,
        pair: str,
        timeframe: str
    ) -> Optional[ConsensusSignal]:
        """Get latest consensus signal for a pair/timeframe from Redis"""
        if not self.redis_client:
            return None

        key = f"consensus:latest:{pair}:{timeframe}"
        data = await self.redis_client.get(key)

        if not data:
            return None

        try:
            signal_dict = json.loads(data)
            signal_dict['signal_type'] = SignalType(signal_dict['signal_type'])
            signal_dict['timestamp'] = datetime.fromisoformat(signal_dict['timestamp'])
            return ConsensusSignal(**signal_dict)
        except Exception as e:
            logger.error(f"Error parsing consensus: {e}")
            return None

    async def update_source_performance(
        self,
        consensus_id: int,
        success: bool
    ) -> None:
        """
        Update source performance based on trade outcome

        Args:
            consensus_id: ID of the consensus signal that led to trade
            success: Whether the trade was successful
        """
        try:
            # Retrieve consensus from database to get contributing sources
            async with self.pg_pool.acquire() as conn:
                result = await conn.fetchrow("""
                    SELECT sources FROM consensus_signals
                    WHERE id = $1
                """, consensus_id)

                if not result:
                    logger.warning(f"Consensus {consensus_id} not found for performance update")
                    return

                sources = json.loads(result['sources'])

                # Update performance for each contributing source
                for source in sources:
                    perf = self.source_performance[source]
                    perf['total_signals'] += 1
                    if success:
                        perf['successful_signals'] += 1

                    # Calculate new success rate with exponential moving average
                    # This gives more weight to recent performance
                    new_rate = 1.0 if success else 0.0
                    perf['success_rate'] = (
                        self.PERFORMANCE_EMA_ALPHA * new_rate + (1 - self.PERFORMANCE_EMA_ALPHA) * perf['success_rate']
                    )

                    logger.info(
                        f"Updated {source} performance: "
                        f"{perf['successful_signals']}/{perf['total_signals']} "
                        f"(rate: {perf['success_rate']:.2%})"
                    )

                # Store performance update in database
                await self._store_performance_update(sources, success)

        except Exception as e:
            logger.error(f"Error updating source performance: {e}", exc_info=True)

    async def _store_performance_update(self, sources: List[str], success: bool) -> None:
        """Store performance update in database for analytics"""
        if not self.pg_pool:
            return

        try:
            async with self.pg_pool.acquire() as conn:
                for source in sources:
                    perf = self.source_performance[source]
                    await conn.execute("""
                        INSERT INTO source_performance_history (
                            source, timestamp, success_rate, total_signals, successful_signals
                        ) VALUES ($1, $2, $3, $4, $5)
                    """,
                        source,
                        datetime.now(),
                        perf['success_rate'],
                        perf['total_signals'],
                        perf['successful_signals']
                    )
        except Exception as e:
            logger.error(f"Error storing performance update: {e}")

    async def run_aggregation_loop(self, interval: int = 30) -> None:
        """
        Main aggregation loop - continuously generates consensus

        Args:
            interval: Seconds between aggregation runs
        """
        logger.info(f"Starting aggregation loop (interval: {interval}s)")

        while True:
            try:
                # Get all pairs/timeframes with pending signals
                for key in list(self.signal_buffer.keys()):
                    pair, timeframe = key.split(':')
                    await self.generate_consensus(pair, timeframe)

                await asyncio.sleep(interval)

            except asyncio.CancelledError:
                logger.info("Aggregation loop cancelled")
                break
            except Exception as e:
                logger.error(f"Error in aggregation loop: {e}", exc_info=True)
                await asyncio.sleep(interval)
