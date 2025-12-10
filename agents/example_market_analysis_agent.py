"""
Example Market Analysis Agent
Demonstrates how to create an AI agent that sends signals to the aggregator
"""

import os
import asyncio
import logging
from typing import Dict, Any
from datetime import datetime
import anthropic
import requests

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class MarketAnalysisAgent:
    """
    Example AI agent that analyzes market data and sends signals to the aggregator.

    This agent uses Claude to analyze market conditions and generate trading signals.
    """

    def __init__(
        self,
        api_key: str,
        aggregator_url: str = "http://localhost:8000",
        source_name: str = "market_analysis",
        model: str = None
    ):
        """
        Initialize the market analysis agent

        Args:
            api_key: Anthropic API key
            aggregator_url: URL of the signal aggregator API
            source_name: Name identifier for this agent
            model: Claude model to use (defaults to env var CLAUDE_MODEL or latest)
        """
        self.client = anthropic.Anthropic(api_key=api_key)
        self.aggregator_url = aggregator_url
        self.source_name = source_name
        self.model = model or os.getenv("CLAUDE_MODEL", "claude-sonnet-4-5-20250929")

        logger.info(f"Market Analysis Agent initialized: {source_name}, model: {self.model}")

    def fetch_market_data(self, pair: str) -> Dict[str, Any]:
        """
        Fetch market data for analysis

        In production, this would fetch real market data from exchanges.
        For this example, we'll use simulated data.

        Args:
            pair: Trading pair (e.g., "BTC/USDT")

        Returns:
            Market data dictionary
        """
        # In a real implementation, you would fetch data from:
        # - Exchange APIs (Binance, etc.)
        # - Technical indicators
        # - Volume data
        # - Order book data

        # Simulated market data for example
        market_data = {
            "pair": pair,
            "price": 45000.0,
            "volume_24h": 1234567890,
            "price_change_24h": 2.5,
            "rsi": 58,
            "macd": "bullish",
            "trend": "upward",
            "support": 44000,
            "resistance": 46000,
            "order_book_ratio": 1.2,  # buy/sell ratio
        }

        return market_data

    async def analyze_with_ai(self, market_data: Dict[str, Any]) -> Dict[str, Any]:
        """
        Use Claude AI to analyze market data and generate a signal

        Args:
            market_data: Market data dictionary

        Returns:
            Analysis result with signal recommendation
        """
        # Construct prompt for Claude
        prompt = f"""
You are an expert cryptocurrency market analyst. Analyze the following market data for {market_data['pair']} and provide a trading signal.

Market Data:
- Current Price: ${market_data['price']:,.2f}
- 24h Volume: ${market_data['volume_24h']:,.0f}
- 24h Price Change: {market_data['price_change_24h']}%
- RSI: {market_data['rsi']}
- MACD: {market_data['macd']}
- Trend: {market_data['trend']}
- Support Level: ${market_data['support']:,.2f}
- Resistance Level: ${market_data['resistance']:,.2f}
- Order Book Ratio (Buy/Sell): {market_data['order_book_ratio']}

Based on this data, provide:
1. Signal Type: "long", "short", or "neutral"
2. Confidence Level: A number between 0.0 and 1.0
3. Reasoning: Brief explanation (2-3 sentences)

Respond in this exact JSON format:
{{
    "signal_type": "long|short|neutral",
    "confidence": 0.75,
    "reasoning": "Your analysis here..."
}}
"""

        try:
            # Call Claude API
            message = self.client.messages.create(
                model=self.model,
                max_tokens=500,
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )

            # Parse response
            response_text = message.content[0].text

            # Extract JSON from response using regex for robustness
            import json
            import re

            # Try to find JSON object in response (handles nested objects and formatting)
            json_match = re.search(r'\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}', response_text, re.DOTALL)

            if json_match:
                try:
                    json_str = json_match.group()
                    analysis = json.loads(json_str)
                except json.JSONDecodeError as e:
                    logger.warning(f"JSON parse error: {e}. Response text: {response_text[:200]}")
                    # Fallback if parsing fails
                    analysis = {
                        "signal_type": "neutral",
                        "confidence": 0.5,
                        "reasoning": "Unable to parse AI response - JSON decode error"
                    }
            else:
                logger.warning(f"No JSON found in response: {response_text[:200]}")
                # Fallback if no JSON found
                analysis = {
                    "signal_type": "neutral",
                    "confidence": 0.5,
                    "reasoning": "Unable to parse AI response - no JSON found"
                }

            logger.info(f"AI Analysis: {analysis['signal_type']} (confidence: {analysis['confidence']:.2f})")
            return analysis

        except Exception as e:
            logger.error(f"Error in AI analysis: {e}")
            return {
                "signal_type": "neutral",
                "confidence": 0.0,
                "reasoning": f"Error: {str(e)}"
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
        """
        Send signal to the aggregator API

        Args:
            pair: Trading pair
            signal_type: Signal type (long/short/neutral)
            confidence: Confidence level (0.0 to 1.0)
            timeframe: Timeframe (e.g., "5m", "15m", "1h")
            metadata: Additional metadata
            reasoning: AI reasoning for the signal

        Returns:
            True if successful, False otherwise
        """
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
                logger.info(f"✅ Signal sent successfully: {signal_type} {pair}")
                return True
            else:
                logger.error(f"❌ Failed to send signal: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            logger.error(f"❌ Error sending signal: {e}")
            return False

    async def analyze_and_signal(self, pair: str, timeframe: str = "5m") -> None:
        """
        Complete analysis cycle: fetch data, analyze, and send signal

        Args:
            pair: Trading pair to analyze
            timeframe: Timeframe for analysis
        """
        logger.info(f"🔍 Analyzing {pair} on {timeframe} timeframe...")

        # 1. Fetch market data
        market_data = self.fetch_market_data(pair)

        # 2. Analyze with AI
        analysis = await self.analyze_with_ai(market_data)

        # 3. Send signal to aggregator
        self.send_signal(
            pair=pair,
            signal_type=analysis["signal_type"],
            confidence=analysis["confidence"],
            timeframe=timeframe,
            metadata={
                "market_data": market_data,
                "timestamp": datetime.now().isoformat()
            },
            reasoning=analysis["reasoning"]
        )

    async def run_continuous(
        self,
        pairs: list = ["BTC/USDT", "ETH/USDT", "SOL/USDT"],
        timeframe: str = "5m",
        interval: int = 300  # 5 minutes
    ) -> None:
        """
        Run continuous analysis loop

        Args:
            pairs: List of pairs to analyze
            timeframe: Timeframe for analysis
            interval: Seconds between analysis cycles
        """
        logger.info(f"🚀 Starting continuous analysis for {len(pairs)} pairs")
        logger.info(f"   Interval: {interval}s, Timeframe: {timeframe}")

        while True:
            try:
                for pair in pairs:
                    await self.analyze_and_signal(pair, timeframe)
                    # Small delay between pairs
                    await asyncio.sleep(2)

                logger.info(f"⏳ Waiting {interval}s until next cycle...")
                await asyncio.sleep(interval)

            except KeyboardInterrupt:
                logger.info("🛑 Stopping market analysis agent")
                break
            except Exception as e:
                logger.error(f"❌ Error in analysis loop: {e}", exc_info=True)
                await asyncio.sleep(interval)


async def main():
    """Main entry point"""
    # Get configuration from environment
    api_key = os.getenv("ANTHROPIC_API_KEY")
    if not api_key:
        logger.error("ANTHROPIC_API_KEY environment variable not set")
        return

    aggregator_url = os.getenv("AGGREGATOR_URL", "http://localhost:8000")

    # Initialize agent
    agent = MarketAnalysisAgent(
        api_key=api_key,
        aggregator_url=aggregator_url,
        source_name="market_analysis"
    )

    # Define pairs to analyze
    pairs = [
        "BTC/USDT",
        "ETH/USDT",
        "SOL/USDT",
        "BNB/USDT"
    ]

    # Run continuous analysis
    await agent.run_continuous(
        pairs=pairs,
        timeframe="5m",
        interval=300  # 5 minutes
    )


if __name__ == "__main__":
    asyncio.run(main())
