# Moon Dev AI Agents

This directory contains AI agent implementations that analyze market data and generate trading signals.

## Overview

Each agent focuses on a specific aspect of market analysis:
- **Market Analysis**: Overall market trends, support/resistance
- **Sentiment Analysis**: Social media, news sentiment
- **Whale Tracking**: Large wallet movements
- **Funding Rate**: Perpetual futures funding rates
- **Technical Analysis**: Chart patterns, indicators
- **On-Chain Analysis**: Blockchain metrics

## Creating a New Agent

### 1. Basic Structure

```python
import os
import requests
from typing import Dict, Any

class YourAgent:
    def __init__(self, api_key: str, aggregator_url: str = "http://localhost:8000"):
        self.api_key = api_key
        self.aggregator_url = aggregator_url
        self.source_name = "your_agent_name"

    def send_signal(self, pair: str, signal_type: str, confidence: float, **kwargs):
        signal_data = {
            "source": self.source_name,
            "signal_type": signal_type,  # "long", "short", "neutral"
            "pair": pair,
            "confidence": confidence,  # 0.0 to 1.0
            "timeframe": kwargs.get("timeframe", "5m"),
            "metadata": kwargs.get("metadata", {}),
            "reasoning": kwargs.get("reasoning", "")
        }

        response = requests.post(
            f"{self.aggregator_url}/signal",
            json=signal_data
        )
        return response.status_code == 201
```

### 2. Signal Types

- `long`: Buy signal (go long)
- `short`: Sell signal (go short)
- `close_long`: Close long position
- `close_short`: Close short position
- `neutral`: No clear signal

### 3. Confidence Levels

- `0.9 - 1.0`: Very high confidence
- `0.7 - 0.9`: High confidence (typical threshold)
- `0.5 - 0.7`: Medium confidence
- `0.0 - 0.5`: Low confidence (likely ignored)

### 4. Example: Sentiment Analysis Agent

```python
import asyncio
from anthropic import Anthropic

class SentimentAgent:
    def __init__(self, api_key: str):
        self.client = Anthropic(api_key=api_key)
        self.source_name = "sentiment"

    async def analyze_sentiment(self, pair: str):
        # Fetch social media data, news, etc.
        social_data = self.fetch_social_data(pair)

        # Analyze with AI
        prompt = f"Analyze sentiment for {pair}: {social_data}"
        response = self.client.messages.create(
            model="claude-sonnet-4-5-20250929",
            messages=[{"role": "user", "content": prompt}]
        )

        # Extract signal from response
        # ... parsing logic ...

        return {
            "signal_type": "long",
            "confidence": 0.75,
            "reasoning": "Positive sentiment trend"
        }
```

## Running Agents

### Single Agent

```bash
# Set environment variables
export ANTHROPIC_API_KEY=your_key_here
export AGGREGATOR_URL=http://localhost:8000

# Run agent
python agents/example_market_analysis_agent.py
```

### Multiple Agents in Parallel

```bash
# Terminal 1
python agents/market_analysis_agent.py

# Terminal 2
python agents/sentiment_agent.py

# Terminal 3
python agents/whale_tracking_agent.py
```

### Using Docker

```bash
# Add to docker-compose.yml
market_analysis_agent:
  build:
    context: ./agents
    dockerfile: Dockerfile.market_analysis
  environment:
    - ANTHROPIC_API_KEY=${ANTHROPIC_API_KEY}
    - AGGREGATOR_URL=http://signal_aggregator:8000
  depends_on:
    - signal_aggregator
```

## Best Practices

### 1. Error Handling

Always handle errors gracefully:

```python
try:
    signal = await self.analyze_market(pair)
    self.send_signal(**signal)
except Exception as e:
    logger.error(f"Error in agent: {e}")
    # Send neutral signal or skip
```

### 2. Rate Limiting

Respect API rate limits:

```python
import asyncio

async def run_continuous(self, interval=300):
    while True:
        await self.analyze_all_pairs()
        await asyncio.sleep(interval)  # Wait 5 minutes
```

### 3. Logging

Use structured logging:

```python
import logging

logger = logging.getLogger(__name__)
logger.info(f"Signal: {signal_type} {pair} (confidence: {confidence:.2f})")
```

### 4. Configuration

Use environment variables:

```python
import os

PAIRS = os.getenv("TRADING_PAIRS", "BTC/USDT,ETH/USDT").split(",")
TIMEFRAME = os.getenv("TIMEFRAME", "5m")
INTERVAL = int(os.getenv("ANALYSIS_INTERVAL", "300"))
```

## Testing Your Agent

### 1. Test Signal Submission

```python
# test_agent.py
import asyncio
from your_agent import YourAgent

async def test():
    agent = YourAgent(api_key="test_key")

    # Send test signal
    success = agent.send_signal(
        pair="BTC/USDT",
        signal_type="long",
        confidence=0.8,
        timeframe="5m",
        metadata={"test": True},
        reasoning="Test signal"
    )

    print(f"Signal sent: {success}")

asyncio.run(test())
```

### 2. Verify in Aggregator

```bash
# Check if signal was received
curl http://localhost:8000/stats

# View consensus
curl http://localhost:8000/consensus/BTC-USDT/5m
```

## Integration with Moon Dev

Moon Dev AI agents can be integrated by:

1. **Direct API Calls**: Use the signal submission endpoint
2. **Webhooks**: Configure Moon Dev to send signals to aggregator
3. **Custom Adapters**: Create adapters to translate Moon Dev signals

### Example Moon Dev Integration

```python
class MoonDevAdapter:
    """Adapter for Moon Dev AI signals"""

    def translate_signal(self, moon_dev_signal):
        return {
            "source": "moon_dev_" + moon_dev_signal["agent_type"],
            "signal_type": self.map_signal_type(moon_dev_signal["action"]),
            "pair": moon_dev_signal["symbol"],
            "confidence": moon_dev_signal["confidence"],
            "timeframe": moon_dev_signal["timeframe"],
            "metadata": moon_dev_signal["metadata"],
            "reasoning": moon_dev_signal["analysis"]
        }

    def map_signal_type(self, action):
        mapping = {
            "BUY": "long",
            "SELL": "short",
            "CLOSE": "neutral"
        }
        return mapping.get(action, "neutral")
```

## Troubleshooting

### Agent not sending signals

1. Check aggregator is running:
   ```bash
   curl http://localhost:8000/health
   ```

2. Verify API credentials:
   ```bash
   echo $ANTHROPIC_API_KEY
   ```

3. Check agent logs for errors

### Signals being rejected

- Ensure confidence is between 0.0 and 1.0
- Verify signal_type is valid
- Check pair format (e.g., "BTC/USDT" not "BTCUSDT")

### Low consensus confidence

- Add more diverse agents
- Adjust source weights in aggregator config
- Improve agent analysis quality

## Resources

- [Anthropic Claude API Docs](https://docs.anthropic.com)
- [OpenAI API Docs](https://platform.openai.com/docs)
- [Signal Aggregator API](/aggregator/api.py)
- [Consensus Algorithm](/aggregator/signal_aggregator.py)
