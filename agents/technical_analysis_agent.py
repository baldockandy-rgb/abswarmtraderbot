"""
Technical Analysis Agent
Uses real exchange data and technical indicators to generate trading signals
"""

import os
import asyncio
import logging
from typing import Dict, Any, List
from datetime import datetime, timedelta
import requests
import pandas as pd
import numpy as np

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TechnicalAnalysisAgent:
    """
    Technical analysis agent that uses real market data and indicators.

    Analyzes price action, volume, and technical indicators to generate signals.
    """

    def __init__(
        self,
        aggregator_url: str = "http://localhost:8000",
        source_name: str = "technical",
        exchange: str = "binance"
    ):
        self.aggregator_url = aggregator_url
        self.source_name = source_name
        self.exchange = exchange

        # Binance API endpoints
        self.binance_api = "https://api.binance.com/api/v3"

        logger.info(f"Technical Analysis Agent initialized: {source_name}")

    def fetch_ohlcv_data(self, pair: str, timeframe: str = "5m", limit: int = 100) -> pd.DataFrame:
        """
        Fetch OHLCV data from Binance

        Args:
            pair: Trading pair (e.g., "BTC/USDT")
            timeframe: Timeframe (1m, 5m, 15m, 1h, etc.)
            limit: Number of candles to fetch

        Returns:
            DataFrame with OHLCV data
        """
        try:
            # Convert pair format: BTC/USDT -> BTCUSDT
            symbol = pair.replace("/", "")

            # Map timeframe to Binance format
            interval_map = {
                "1m": "1m", "5m": "5m", "15m": "15m", "30m": "30m",
                "1h": "1h", "4h": "4h", "1d": "1d"
            }
            interval = interval_map.get(timeframe, "5m")

            # Fetch klines
            url = f"{self.binance_api}/klines"
            params = {
                "symbol": symbol,
                "interval": interval,
                "limit": limit
            }

            response = requests.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()

            # Convert to DataFrame
            df = pd.DataFrame(data, columns=[
                'timestamp', 'open', 'high', 'low', 'close', 'volume',
                'close_time', 'quote_volume', 'trades', 'taker_buy_base',
                'taker_buy_quote', 'ignore'
            ])

            # Convert types
            df['timestamp'] = pd.to_datetime(df['timestamp'], unit='ms')
            for col in ['open', 'high', 'low', 'close', 'volume']:
                df[col] = df[col].astype(float)

            logger.info(f"Fetched {len(df)} candles for {pair}")
            return df[['timestamp', 'open', 'high', 'low', 'close', 'volume']]

        except Exception as e:
            logger.error(f"Error fetching OHLCV data: {e}")
            return pd.DataFrame()

    def calculate_rsi(self, prices: pd.Series, period: int = 14) -> float:
        """Calculate RSI indicator"""
        delta = prices.diff()
        gain = (delta.where(delta > 0, 0)).rolling(window=period).mean()
        loss = (-delta.where(delta < 0, 0)).rolling(window=period).mean()

        # Avoid division by zero
        rs = gain / loss.replace(0, float('inf'))
        rsi = 100 - (100 / (1 + rs))
        return rsi.iloc[-1]

    def calculate_macd(self, prices: pd.Series) -> Dict[str, float]:
        """Calculate MACD indicator"""
        ema_12 = prices.ewm(span=12, adjust=False).mean()
        ema_26 = prices.ewm(span=26, adjust=False).mean()
        macd_line = ema_12 - ema_26
        signal_line = macd_line.ewm(span=9, adjust=False).mean()
        histogram = macd_line - signal_line

        return {
            "macd": macd_line.iloc[-1],
            "signal": signal_line.iloc[-1],
            "histogram": histogram.iloc[-1]
        }

    def calculate_bollinger_bands(self, prices: pd.Series, period: int = 20) -> Dict[str, float]:
        """Calculate Bollinger Bands"""
        sma = prices.rolling(window=period).mean()
        std = prices.rolling(window=period).std()

        upper = sma + (std * 2)
        lower = sma - (std * 2)

        current_price = prices.iloc[-1]
        bb_position = (current_price - lower.iloc[-1]) / (upper.iloc[-1] - lower.iloc[-1])

        return {
            "upper": upper.iloc[-1],
            "middle": sma.iloc[-1],
            "lower": lower.iloc[-1],
            "position": bb_position  # 0 = at lower band, 1 = at upper band
        }

    def calculate_ema_trend(self, prices: pd.Series) -> Dict[str, Any]:
        """Calculate EMA trend strength"""
        ema_9 = prices.ewm(span=9, adjust=False).mean()
        ema_21 = prices.ewm(span=21, adjust=False).mean()
        ema_50 = prices.ewm(span=50, adjust=False).mean()

        current_price = prices.iloc[-1]

        # Trend determination
        bullish = ema_9.iloc[-1] > ema_21.iloc[-1] > ema_50.iloc[-1]
        bearish = ema_9.iloc[-1] < ema_21.iloc[-1] < ema_50.iloc[-1]

        return {
            "ema_9": ema_9.iloc[-1],
            "ema_21": ema_21.iloc[-1],
            "ema_50": ema_50.iloc[-1],
            "trend": "bullish" if bullish else ("bearish" if bearish else "mixed"),
            "above_ema_9": current_price > ema_9.iloc[-1]
        }

    def analyze_technical_indicators(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Comprehensive technical analysis

        Returns:
            Analysis results with indicators and signal
        """
        if df.empty or len(df) < 50:
            return {
                "signal_type": "neutral",
                "confidence": 0.0,
                "reasoning": "Insufficient data for analysis"
            }

        prices = df['close']
        volume = df['volume']

        # Calculate indicators
        rsi = self.calculate_rsi(prices)
        macd = self.calculate_macd(prices)
        bb = self.calculate_bollinger_bands(prices)
        ema = self.calculate_ema_trend(prices)

        # Volume analysis
        avg_volume = volume.tail(20).mean()
        current_volume = volume.iloc[-1]
        volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1

        # Price momentum
        price_change_1h = ((prices.iloc[-1] / prices.iloc[-12]) - 1) * 100  # Last hour
        price_change_4h = ((prices.iloc[-1] / prices.iloc[-48]) - 1) * 100  # Last 4 hours

        # Signal generation logic
        signals = []
        reasoning_parts = []

        # RSI signals
        if rsi < 30:
            signals.append(("long", 0.7))
            reasoning_parts.append(f"RSI oversold at {rsi:.1f}")
        elif rsi > 70:
            signals.append(("short", 0.7))
            reasoning_parts.append(f"RSI overbought at {rsi:.1f}")
        elif 40 < rsi < 60:
            signals.append(("neutral", 0.5))

        # MACD signals
        if macd["histogram"] > 0 and macd["macd"] > macd["signal"]:
            signals.append(("long", 0.6))
            reasoning_parts.append("MACD bullish crossover")
        elif macd["histogram"] < 0 and macd["macd"] < macd["signal"]:
            signals.append(("short", 0.6))
            reasoning_parts.append("MACD bearish crossover")

        # Bollinger Band signals
        if bb["position"] < 0.2:  # Near lower band
            signals.append(("long", 0.65))
            reasoning_parts.append("Price near lower Bollinger Band")
        elif bb["position"] > 0.8:  # Near upper band
            signals.append(("short", 0.65))
            reasoning_parts.append("Price near upper Bollinger Band")

        # EMA trend signals
        if ema["trend"] == "bullish" and ema["above_ema_9"]:
            signals.append(("long", 0.75))
            reasoning_parts.append("Strong bullish EMA alignment")
        elif ema["trend"] == "bearish" and not ema["above_ema_9"]:
            signals.append(("short", 0.75))
            reasoning_parts.append("Strong bearish EMA alignment")

        # Volume confirmation
        if volume_ratio > 1.5:
            reasoning_parts.append(f"High volume ({volume_ratio:.1f}x avg)")

        # Determine final signal
        if not signals:
            final_signal = "neutral"
            final_confidence = 0.5
        else:
            # Count signal types
            long_signals = [conf for sig, conf in signals if sig == "long"]
            short_signals = [conf for sig, conf in signals if sig == "short"]

            if len(long_signals) > len(short_signals):
                final_signal = "long"
                final_confidence = np.mean(long_signals)
            elif len(short_signals) > len(long_signals):
                final_signal = "short"
                final_confidence = np.mean(short_signals)
            else:
                final_signal = "neutral"
                final_confidence = 0.5

        # Adjust confidence based on volume
        if volume_ratio > 1.5:
            final_confidence = min(1.0, final_confidence * 1.1)
        elif volume_ratio < 0.5:
            final_confidence *= 0.9

        reasoning = ". ".join(reasoning_parts) if reasoning_parts else "Mixed signals, staying neutral"

        return {
            "signal_type": final_signal,
            "confidence": round(final_confidence, 3),
            "reasoning": reasoning,
            "indicators": {
                "rsi": round(rsi, 2),
                "macd_histogram": round(macd["histogram"], 4),
                "bb_position": round(bb["position"], 2),
                "ema_trend": ema["trend"],
                "volume_ratio": round(volume_ratio, 2),
                "price_change_1h": round(price_change_1h, 2),
                "price_change_4h": round(price_change_4h, 2)
            }
        }

    def send_signal(
        self,
        pair: str,
        signal_type: str,
        confidence: float,
        timeframe: str,
        metadata: Dict[str, Any],
        reasoning: str
    ) -> bool:
        """Send signal to aggregator API"""
        signal_data = {
            "source": self.source_name,
            "signal_type": signal_type,
            "pair": pair,
            "confidence": confidence,
            "timeframe": timeframe,
            "metadata": metadata,
            "reasoning": reasoning
        }

        try:
            response = requests.post(
                f"{self.aggregator_url}/signal",
                json=signal_data,
                timeout=10
            )

            if response.status_code == 201:
                logger.info(f"✅ Signal sent: {signal_type} {pair} (conf: {confidence:.2f})")
                return True
            else:
                logger.error(f"❌ Failed to send signal: {response.status_code}")
                return False

        except Exception as e:
            logger.error(f"❌ Error sending signal: {e}")
            return False

    async def analyze_and_signal(self, pair: str, timeframe: str = "5m") -> None:
        """Complete analysis cycle"""
        logger.info(f"🔍 Analyzing {pair} on {timeframe}...")

        # Fetch OHLCV data
        df = self.fetch_ohlcv_data(pair, timeframe)

        if df.empty:
            logger.warning(f"No data available for {pair}")
            return

        # Perform technical analysis
        analysis = self.analyze_technical_indicators(df)

        # Send signal
        self.send_signal(
            pair=pair,
            signal_type=analysis["signal_type"],
            confidence=analysis["confidence"],
            timeframe=timeframe,
            metadata={
                "indicators": analysis.get("indicators", {}),
                "timestamp": datetime.now().isoformat()
            },
            reasoning=analysis["reasoning"]
        )

    async def run_continuous(
        self,
        pairs: List[str] = ["BTC/USDT", "ETH/USDT", "SOL/USDT"],
        timeframe: str = "5m",
        interval: int = 300
    ) -> None:
        """Run continuous analysis loop"""
        logger.info(f"🚀 Starting Technical Analysis Agent")
        logger.info(f"   Pairs: {', '.join(pairs)}")
        logger.info(f"   Timeframe: {timeframe}, Interval: {interval}s")

        while True:
            try:
                for pair in pairs:
                    await self.analyze_and_signal(pair, timeframe)
                    await asyncio.sleep(2)  # Small delay between pairs

                logger.info(f"⏳ Waiting {interval}s until next cycle...")
                await asyncio.sleep(interval)

            except KeyboardInterrupt:
                logger.info("🛑 Stopping Technical Analysis Agent")
                break
            except Exception as e:
                logger.error(f"❌ Error in analysis loop: {e}", exc_info=True)
                await asyncio.sleep(interval)


async def main():
    """Main entry point"""
    aggregator_url = os.getenv("AGGREGATOR_URL", "http://localhost:8000")

    agent = TechnicalAnalysisAgent(
        aggregator_url=aggregator_url,
        source_name="technical"
    )

    pairs = ["BTC/USDT", "ETH/USDT", "SOL/USDT", "BNB/USDT"]

    await agent.run_continuous(
        pairs=pairs,
        timeframe="5m",
        interval=300  # 5 minutes
    )


if __name__ == "__main__":
    asyncio.run(main())
