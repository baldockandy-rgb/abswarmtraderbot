"""
AI Swarm Strategy for Freqtrade
Executes trades based on consensus signals from Moon Dev AI agents
"""

import json
import logging
from datetime import datetime, timezone
from typing import Optional, Dict
import redis
from freqtrade.strategy import IStrategy, informative
from freqtrade.persistence import Trade
from pandas import DataFrame
import talib.abstract as ta

logger = logging.getLogger(__name__)


class AISwarmStrategy(IStrategy):
    """
    Strategy that executes trades based on AI agent consensus signals.

    Connects to Redis to receive consensus signals from the Signal Aggregator
    and translates them into Freqtrade entry/exit decisions.
    """

    # Strategy metadata
    INTERFACE_VERSION = 3
    can_short = True

    # Minimal ROI - let AI signals handle exits
    minimal_roi = {
        "0": 0.05,  # 5% profit target (safety net)
    }

    # Stoploss - conservative safety net
    stoploss = -0.03  # -3% hard stop

    # Trailing stop
    trailing_stop = True
    trailing_stop_positive = 0.01
    trailing_stop_positive_offset = 0.02
    trailing_only_offset_is_reached = True

    # Timeframe
    timeframe = '5m'

    # Run "populate_indicators()" only for new candle
    process_only_new_candles = True

    # Startup candle count
    startup_candle_count: int = 30

    # Order types
    order_types = {
        'entry': 'limit',
        'exit': 'limit',
        'stoploss': 'market',
        'stoploss_on_exchange': False
    }

    # Order time in force
    order_time_in_force = {
        'entry': 'gtc',
        'exit': 'gtc'
    }

    # AI Swarm specific settings - can be overridden in config
    # Minimum confidence threshold for signal execution
    min_confidence = 0.70

    # Maximum trade duration (minutes) - safety mechanism
    max_trade_duration = 240  # 4 hours

    # Minimum quality score for entry
    min_quality = 0.4

    # Redis connection settings
    redis_host = "redis"
    redis_port = 6379
    redis_client: Optional[redis.Redis] = None
    redis_connection_attempts = 0
    redis_max_retries = 3
    redis_retry_delay = 2  # seconds

    # Cache for latest consensus
    consensus_cache: Dict[str, Dict] = {}

    def __init__(self, config: dict) -> None:
        """Initialize strategy"""
        super().__init__(config)

        # Override Redis settings from environment if available
        import os
        self.redis_host = os.getenv("REDIS_HOST", self.redis_host)
        self.redis_port = int(os.getenv("REDIS_PORT", self.redis_port))

        # Override strategy parameters from config if provided
        if 'min_confidence' in config:
            self.min_confidence = config['min_confidence']
        if 'max_trade_duration' in config:
            self.max_trade_duration = config['max_trade_duration']
        if 'min_quality' in config:
            self.min_quality = config['min_quality']

        # Initialize Redis connection
        self._connect_redis()

        logger.info(
            f"AISwarmStrategy initialized - "
            f"min_confidence={self.min_confidence}, "
            f"max_trade_duration={self.max_trade_duration}min, "
            f"min_quality={self.min_quality}"
        )

    def _connect_redis(self) -> None:
        """Connect to Redis for signal consumption with retry logic"""
        import time

        for attempt in range(self.redis_max_retries):
            try:
                self.redis_client = redis.Redis(
                    host=self.redis_host,
                    port=self.redis_port,
                    decode_responses=True,
                    socket_connect_timeout=5,
                    socket_keepalive=True,
                    health_check_interval=30
                )
                self.redis_client.ping()
                self.redis_connection_attempts = 0
                logger.info(f"Connected to Redis at {self.redis_host}:{self.redis_port}")
                return
            except Exception as e:
                self.redis_connection_attempts += 1
                logger.warning(
                    f"Failed to connect to Redis (attempt {attempt + 1}/{self.redis_max_retries}): {e}"
                )
                if attempt < self.redis_max_retries - 1:
                    time.sleep(self.redis_retry_delay)

        logger.error(f"Failed to connect to Redis after {self.redis_max_retries} attempts")
        self.redis_client = None

    def _check_redis_health(self) -> bool:
        """Check if Redis connection is healthy and reconnect if needed"""
        if not self.redis_client:
            logger.warning("Redis client not initialized, attempting reconnection...")
            self._connect_redis()
            return self.redis_client is not None

        try:
            self.redis_client.ping()
            return True
        except Exception as e:
            logger.warning(f"Redis health check failed: {e}, attempting reconnection...")
            self._connect_redis()
            return self.redis_client is not None

    def _get_consensus_signal(self, pair: str, timeframe: str) -> Optional[Dict]:
        """
        Retrieve latest consensus signal from Redis with health checks and retry logic

        Args:
            pair: Trading pair (e.g., "BTC/USDT")
            timeframe: Timeframe (e.g., "5m")

        Returns:
            Consensus signal dict or None
        """
        # Check Redis health before attempting to get signal
        if not self._check_redis_health():
            logger.warning("Redis unavailable, using cached signal if available")
            return self.consensus_cache.get(pair)

        # Retry logic for getting signal from Redis
        for attempt in range(self.redis_max_retries):
            try:
                # Try to get from Redis
                key = f"consensus:latest:{pair}:{timeframe}"
                data = self.redis_client.get(key)

                if data:
                    signal = json.loads(data)

                    # Validate signal freshness (max 10 minutes old)
                    signal_time = datetime.fromisoformat(signal['timestamp'])
                    age_minutes = (datetime.now(timezone.utc) - signal_time.replace(tzinfo=timezone.utc)).total_seconds() / 60

                    if age_minutes <= 10:
                        self.consensus_cache[pair] = signal
                        return signal
                    else:
                        logger.debug(f"Signal too old: {age_minutes:.1f} minutes")

                # No fresh signal found
                break

            except redis.ConnectionError as e:
                logger.warning(f"Redis connection error (attempt {attempt + 1}/{self.redis_max_retries}): {e}")
                if attempt < self.redis_max_retries - 1:
                    self._check_redis_health()  # Try to reconnect
                    import time
                    time.sleep(self.redis_retry_delay)
            except Exception as e:
                logger.error(f"Error getting consensus signal: {e}")
                break

        # Return cached signal if available
        cached = self.consensus_cache.get(pair)
        if cached:
            logger.info(f"Using cached signal for {pair} (Redis unavailable or no fresh signal)")
        return cached

    def populate_indicators(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Add technical indicators and AI consensus signals to dataframe

        Args:
            dataframe: OHLCV data
            metadata: Pair metadata

        Returns:
            DataFrame with added indicators
        """
        # Basic technical indicators for context
        # RSI
        dataframe['rsi'] = ta.RSI(dataframe, timeperiod=14)

        # MACD
        macd = ta.MACD(dataframe)
        dataframe['macd'] = macd['macd']
        dataframe['macdsignal'] = macd['macdsignal']
        dataframe['macdhist'] = macd['macdhist']

        # Bollinger Bands
        bollinger = ta.BBANDS(dataframe, timeperiod=20)
        dataframe['bb_lower'] = bollinger['lowerband']
        dataframe['bb_middle'] = bollinger['middleband']
        dataframe['bb_upper'] = bollinger['upperband']

        # EMA
        dataframe['ema_9'] = ta.EMA(dataframe, timeperiod=9)
        dataframe['ema_21'] = ta.EMA(dataframe, timeperiod=21)
        dataframe['ema_50'] = ta.EMA(dataframe, timeperiod=50)

        # Volume
        dataframe['volume_ma'] = dataframe['volume'].rolling(window=20).mean()

        # ATR for volatility measurement
        dataframe['atr'] = ta.ATR(dataframe, timeperiod=14)

        # ADX for trend strength
        dataframe['adx'] = ta.ADX(dataframe, timeperiod=14)

        # MARKET REGIME DETECTION
        # Trending market: ADX > 25 and EMAs aligned
        dataframe['trending'] = (
            (dataframe['adx'] > 25) &
            (dataframe['ema_9'] > dataframe['ema_21'])
        )

        # Ranging market: ADX < 20
        dataframe['ranging'] = dataframe['adx'] < 20

        # Volatility percentile (higher = more volatile)
        dataframe['volatility_pct'] = dataframe['atr'].rolling(window=50).apply(
            lambda x: (x.iloc[-1] / x.mean() - 1) * 100 if len(x) > 0 else 0
        )

        # Get AI consensus signal
        pair = metadata['pair']
        consensus = self._get_consensus_signal(pair, self.timeframe)

        # Add consensus data to dataframe
        if consensus:
            dataframe['ai_signal'] = consensus['signal_type']
            dataframe['ai_confidence'] = consensus['confidence']
            dataframe['ai_sources'] = consensus['contributing_signals']

            # Enhanced metadata from aggregator
            meta = consensus.get('metadata', {})
            dataframe['ai_quality'] = meta.get('quality_score', 0.5)
            dataframe['ai_conflict'] = meta.get('conflict_ratio', 0.0)
            dataframe['ai_has_conflict'] = meta.get('has_conflict', False)
        else:
            dataframe['ai_signal'] = 'neutral'
            dataframe['ai_confidence'] = 0.0
            dataframe['ai_sources'] = 0
            dataframe['ai_quality'] = 0.0
            dataframe['ai_conflict'] = 0.0
            dataframe['ai_has_conflict'] = False

        return dataframe

    def populate_entry_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Determine entry signals based on AI consensus with quality and regime checks

        Args:
            dataframe: DataFrame with indicators
            metadata: Pair metadata

        Returns:
            DataFrame with entry signals
        """
        # Long entry conditions
        dataframe.loc[
            (
                # AI consensus is LONG
                (dataframe['ai_signal'] == 'long') &
                # Confidence above threshold
                (dataframe['ai_confidence'] >= self.min_confidence) &
                # At least 2 contributing signals
                (dataframe['ai_sources'] >= 2) &
                # NO CONFLICT in signals (critical safety check)
                (~dataframe['ai_has_conflict']) &
                # Quality score above threshold
                (dataframe['ai_quality'] >= self.min_quality) &
                # Technical confirmation: RSI not overbought
                (dataframe['rsi'] < 75) &
                # Volume confirmation
                (dataframe['volume'] > dataframe['volume_ma']) &
                # Not in extreme volatility (avoid whipsaws)
                (dataframe['volatility_pct'] < 50)
            ),
            'enter_long'] = 1

        # Short entry conditions
        dataframe.loc[
            (
                # AI consensus is SHORT
                (dataframe['ai_signal'] == 'short') &
                # Confidence above threshold
                (dataframe['ai_confidence'] >= self.min_confidence) &
                # At least 2 contributing signals
                (dataframe['ai_sources'] >= 2) &
                # NO CONFLICT in signals (critical safety check)
                (~dataframe['ai_has_conflict']) &
                # Quality score above threshold
                (dataframe['ai_quality'] >= self.min_quality) &
                # Technical confirmation: RSI not oversold
                (dataframe['rsi'] > 25) &
                # Volume confirmation
                (dataframe['volume'] > dataframe['volume_ma']) &
                # Not in extreme volatility (avoid whipsaws)
                (dataframe['volatility_pct'] < 50)
            ),
            'enter_short'] = 1

        return dataframe

    def populate_exit_trend(self, dataframe: DataFrame, metadata: dict) -> DataFrame:
        """
        Determine exit signals based on AI consensus

        Args:
            dataframe: DataFrame with indicators
            metadata: Pair metadata

        Returns:
            DataFrame with exit signals
        """
        # Exit long conditions
        dataframe.loc[
            (
                (
                    # AI says close long
                    (dataframe['ai_signal'] == 'close_long') |
                    # Or AI says go short (reverse)
                    (dataframe['ai_signal'] == 'short') |
                    # Or neutral with high confidence
                    ((dataframe['ai_signal'] == 'neutral') & (dataframe['ai_confidence'] > 0.7))
                ) &
                # Confidence threshold
                (dataframe['ai_confidence'] >= self.min_confidence)
            ),
            'exit_long'] = 1

        # Exit short conditions
        dataframe.loc[
            (
                (
                    # AI says close short
                    (dataframe['ai_signal'] == 'close_short') |
                    # Or AI says go long (reverse)
                    (dataframe['ai_signal'] == 'long') |
                    # Or neutral with high confidence
                    ((dataframe['ai_signal'] == 'neutral') & (dataframe['ai_confidence'] > 0.7))
                ) &
                # Confidence threshold
                (dataframe['ai_confidence'] >= self.min_confidence)
            ),
            'exit_short'] = 1

        return dataframe

    def custom_stake_amount(
        self,
        pair: str,
        current_time: datetime,
        current_rate: float,
        proposed_stake: float,
        min_stake: Optional[float],
        max_stake: float,
        leverage: float,
        entry_tag: Optional[str],
        side: str,
        **kwargs
    ) -> float:
        """
        Adjust position size based on AI signal confidence, quality, and market volatility

        Higher confidence + quality + lower volatility = larger position size
        """
        # Get current consensus
        consensus = self._get_consensus_signal(pair, self.timeframe)

        if consensus:
            confidence = consensus['confidence']
            metadata = consensus.get('metadata', {})
            quality = metadata.get('quality_score', 0.5)
            conflict_ratio = metadata.get('conflict_ratio', 0.0)

            # Confidence factor (0.7 to 1.0 confidence)
            confidence_factor = (confidence - 0.7) / 0.3 * 0.5 + 0.5

            # Quality factor (0.4 to 1.0 quality)
            quality_factor = max(0.5, min(1.0, quality))

            # Conflict penalty (reduce size if there's conflict)
            conflict_penalty = 1.0 - (conflict_ratio * 0.5)

            # Combined multiplier
            combined_factor = confidence_factor * quality_factor * conflict_penalty

            # Volatility adjustment - reduce size in high volatility
            # This requires dataframe data, so we estimate conservatively
            # In high volatility, reduce position size by up to 30%
            volatility_factor = 0.85  # Conservative default

            final_factor = combined_factor * volatility_factor
            adjusted_stake = proposed_stake * final_factor

            logger.info(
                f"Position sizing for {pair}: "
                f"conf={confidence:.2f}, quality={quality:.2f}, "
                f"conflict={conflict_ratio:.2f}, final_factor={final_factor:.2f}, "
                f"stake={adjusted_stake:.2f} (from {proposed_stake:.2f})"
            )

            return max(min_stake or 0, min(adjusted_stake, max_stake))

        return proposed_stake

    def custom_exit(
        self,
        pair: str,
        trade: Trade,
        current_time: datetime,
        current_rate: float,
        current_profit: float,
        **kwargs
    ) -> Optional[str]:
        """
        Custom exit logic - force exit on max duration or strong opposite signal

        Returns:
            Exit reason string or None
        """
        # Check trade duration
        trade_duration = (current_time - trade.open_date_utc).total_seconds() / 60

        if trade_duration > self.max_trade_duration:
            logger.info(f"Force exit {pair}: max duration reached ({trade_duration:.0f} min)")
            return "max_duration"

        # Check for strong opposite signal
        consensus = self._get_consensus_signal(pair, self.timeframe)

        if consensus and consensus['confidence'] >= 0.85:
            signal_type = consensus['signal_type']

            # If we're long and signal is strongly short
            if trade.is_short is False and signal_type == 'short':
                logger.info(f"Force exit long {pair}: strong short signal")
                return "ai_reverse_signal"

            # If we're short and signal is strongly long
            if trade.is_short is True and signal_type == 'long':
                logger.info(f"Force exit short {pair}: strong long signal")
                return "ai_reverse_signal"

        return None

    def confirm_trade_entry(
        self,
        pair: str,
        order_type: str,
        amount: float,
        rate: float,
        time_in_force: str,
        current_time: datetime,
        entry_tag: Optional[str],
        side: str,
        **kwargs
    ) -> bool:
        """
        Final confirmation before entering trade

        Double-check that consensus signal is still valid
        """
        # Get fresh consensus
        consensus = self._get_consensus_signal(pair, self.timeframe)

        if not consensus:
            logger.warning(f"No consensus signal for {pair}, rejecting entry")
            return False

        # Check signal matches intended direction
        signal_type = consensus['signal_type']
        confidence = consensus['confidence']

        if side == "long" and signal_type != "long":
            logger.warning(f"Signal mismatch for {pair}: expected long, got {signal_type}")
            return False

        if side == "short" and signal_type != "short":
            logger.warning(f"Signal mismatch for {pair}: expected short, got {signal_type}")
            return False

        if confidence < self.min_confidence:
            logger.warning(f"Confidence too low for {pair}: {confidence:.2f}")
            return False

        logger.info(
            f"Confirming {side} entry for {pair}: "
            f"signal={signal_type}, confidence={confidence:.2f}, "
            f"sources={consensus['contributing_signals']}"
        )

        return True

    def leverage(
        self,
        pair: str,
        current_time: datetime,
        current_rate: float,
        proposed_leverage: float,
        max_leverage: float,
        entry_tag: Optional[str],
        side: str,
        **kwargs
    ) -> float:
        """
        Adjust leverage based on signal confidence and quality

        Higher confidence + quality = higher leverage (within limits)
        Any conflict = force low leverage
        """
        consensus = self._get_consensus_signal(pair, self.timeframe)

        if consensus:
            confidence = consensus['confidence']
            metadata = consensus.get('metadata', {})
            quality = metadata.get('quality_score', 0.5)
            has_conflict = metadata.get('has_conflict', False)

            # If there's conflict, use minimal leverage for safety
            if has_conflict:
                logger.warning(
                    f"Conflict detected for {pair}, using minimal leverage 1.0x"
                )
                return 1.0

            # Base leverage from confidence: 0.7 = 1x, 1.0 = 2.5x
            base_leverage = 1.0 + (confidence - 0.7) / 0.3 * 1.5

            # Quality bonus: high quality can add up to 0.5x more leverage
            quality_bonus = (quality - 0.5) * 1.0  # 0.5 quality = 0 bonus, 1.0 = 0.5 bonus

            adjusted_leverage = base_leverage + quality_bonus
            adjusted_leverage = max(1.0, min(adjusted_leverage, max_leverage, 3.0))

            logger.info(
                f"Leverage for {pair}: "
                f"conf={confidence:.2f}, quality={quality:.2f}, "
                f"leverage={adjusted_leverage:.1f}x"
            )

            return adjusted_leverage

        return 1.0  # Default to 1x leverage
