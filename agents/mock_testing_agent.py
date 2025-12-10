"""
Mock Testing Agent
Generates realistic test signals for system testing without requiring external APIs
"""

import asyncio
import logging
import random
from typing import Dict, Any, List
from datetime import datetime
import requests

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MockTestingAgent:
    """
    Mock agent for testing the signal aggregation system.

    Generates realistic signals with varying confidence levels and types.
    """

    def __init__(
        self,
        aggregator_url: str = "http://localhost:8000",
        source_name: str = "mock_test",
        signal_bias: str = "random"  # "random", "bullish", "bearish"
    ):
        self.aggregator_url = aggregator_url
        self.source_name = source_name
        self.signal_bias = signal_bias
        self.signal_count = 0

        logger.info(f"Mock Testing Agent initialized: {source_name} (bias: {signal_bias})")

    def generate_realistic_signal(self, pair: str) -> Dict[str, Any]:
        """
        Generate a realistic trading signal with randomized parameters

        Args:
            pair: Trading pair

        Returns:
            Signal dictionary
        """
        # Determine signal type based on bias
        if self.signal_bias == "bullish":
            signal_types = ["long"] * 6 + ["neutral"] * 3 + ["short"] * 1
        elif self.signal_bias == "bearish":
            signal_types = ["short"] * 6 + ["neutral"] * 3 + ["long"] * 1
        else:  # random
            signal_types = ["long"] * 4 + ["short"] * 4 + ["neutral"] * 2

        signal_type = random.choice(signal_types)

        # Generate confidence based on signal type
        if signal_type == "neutral":
            confidence = random.uniform(0.45, 0.65)
        else:
            # Higher confidence for directional signals
            confidence = random.uniform(0.65, 0.95)

        # Generate realistic reasoning
        reasons = {
            "long": [
                "Strong upward momentum detected with increasing volume",
                "Multiple technical indicators showing bullish convergence",
                "Price breakout above key resistance level",
                "RSI oversold with bullish divergence forming",
                "Positive price action with strong buy-side pressure"
            ],
            "short": [
                "Bearish trend confirmed by decreasing volume",
                "Multiple resistance levels rejecting price action",
                "Overbought conditions with weakening momentum",
                "Breakdown below critical support zone",
                "Negative divergence across key timeframes"
            ],
            "neutral": [
                "Mixed signals from technical indicators",
                "Consolidation pattern, waiting for clear direction",
                "Balanced order flow with no strong bias",
                "Choppy price action in current range",
                "Conflicting signals, recommend caution"
            ]
        }

        reasoning = random.choice(reasons[signal_type])

        # Generate metadata
        metadata = {
            "simulated": True,
            "rsi": round(random.uniform(30, 70), 1),
            "volume_ratio": round(random.uniform(0.8, 1.5), 2),
            "price_change_pct": round(random.uniform(-3, 3), 2),
            "timestamp": datetime.now().isoformat()
        }

        return {
            "signal_type": signal_type,
            "confidence": round(confidence, 3),
            "reasoning": reasoning,
            "metadata": metadata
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
                self.signal_count += 1
                logger.info(
                    f"✅ Signal #{self.signal_count}: {signal_type.upper()} {pair} "
                    f"(conf: {confidence:.2f}) - {reasoning[:50]}..."
                )
                return True
            else:
                logger.error(f"❌ Failed: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            logger.error(f"❌ Error sending signal: {e}")
            return False

    async def generate_and_send(self, pair: str, timeframe: str = "5m") -> None:
        """Generate and send a single signal"""
        signal = self.generate_realistic_signal(pair)

        self.send_signal(
            pair=pair,
            signal_type=signal["signal_type"],
            confidence=signal["confidence"],
            timeframe=timeframe,
            metadata=signal["metadata"],
            reasoning=signal["reasoning"]
        )

    async def run_continuous(
        self,
        pairs: List[str] = ["BTC/USDT", "ETH/USDT"],
        timeframe: str = "5m",
        interval: int = 60,
        max_signals: int = None
    ) -> None:
        """
        Run continuous signal generation

        Args:
            pairs: List of pairs to generate signals for
            timeframe: Timeframe for signals
            interval: Seconds between signal cycles
            max_signals: Maximum number of signals to send (None = infinite)
        """
        logger.info(f"🚀 Starting Mock Testing Agent")
        logger.info(f"   Source: {self.source_name}")
        logger.info(f"   Pairs: {', '.join(pairs)}")
        logger.info(f"   Interval: {interval}s")
        if max_signals:
            logger.info(f"   Max signals: {max_signals}")

        while True:
            try:
                # Check max signals limit
                if max_signals and self.signal_count >= max_signals:
                    logger.info(f"✅ Reached max signals limit ({max_signals})")
                    break

                # Generate signals for each pair
                for pair in pairs:
                    await self.generate_and_send(pair, timeframe)
                    await asyncio.sleep(1)  # Small delay between pairs

                logger.info(f"⏳ Waiting {interval}s until next cycle...")
                await asyncio.sleep(interval)

            except KeyboardInterrupt:
                logger.info("🛑 Stopping Mock Testing Agent")
                break
            except Exception as e:
                logger.error(f"❌ Error in signal loop: {e}", exc_info=True)
                await asyncio.sleep(interval)

        logger.info(f"📊 Total signals sent: {self.signal_count}")


async def run_multi_agent_test(
    num_agents: int = 3,
    pairs: List[str] = ["BTC/USDT", "ETH/USDT"],
    duration: int = 300
):
    """
    Run multiple mock agents simultaneously to test consensus

    Args:
        num_agents: Number of mock agents to run
        pairs: Pairs to analyze
        duration: Test duration in seconds
    """
    logger.info(f"🧪 Starting multi-agent test with {num_agents} agents")
    logger.info(f"   Duration: {duration}s")

    # Create agents with different biases and valid source names
    agents = []
    biases = ["bullish", "bearish", "random"]
    # Use valid source names from the aggregator
    source_names = ["technical", "sentiment", "market_analysis", "on_chain", "whale_tracking", "funding_rate"]

    for i in range(num_agents):
        bias = biases[i % len(biases)]
        source_name = source_names[i % len(source_names)]
        agent = MockTestingAgent(
            source_name=source_name,
            signal_bias=bias
        )
        agents.append(agent)

    # Run all agents concurrently
    tasks = []
    for agent in agents:
        task = asyncio.create_task(
            agent.run_continuous(
                pairs=pairs,
                interval=30,  # 30 second intervals
                max_signals=duration // 30  # Stop after duration
            )
        )
        tasks.append(task)

    # Wait for all tasks
    await asyncio.gather(*tasks)

    # Print summary
    total_signals = sum(agent.signal_count for agent in agents)
    logger.info(f"\n📊 Test Complete!")
    logger.info(f"   Total signals sent: {total_signals}")
    for agent in agents:
        logger.info(f"   {agent.source_name}: {agent.signal_count} signals")


async def main():
    """Main entry point"""
    import sys

    if len(sys.argv) > 1 and sys.argv[1] == "multi":
        # Multi-agent test mode
        await run_multi_agent_test(
            num_agents=4,
            pairs=["BTC/USDT", "ETH/USDT", "SOL/USDT"],
            duration=300  # 5 minutes
        )
    else:
        # Single agent mode with valid source name
        agent = MockTestingAgent(
            source_name="technical",
            signal_bias="random"
        )

        await agent.run_continuous(
            pairs=["BTC/USDT", "ETH/USDT"],
            timeframe="5m",
            interval=30,
            max_signals=20  # Send 20 test signals then stop
        )


if __name__ == "__main__":
    asyncio.run(main())
