
import pytest
from unittest.mock import MagicMock, patch
from datetime import datetime, timezone
import json
import pandas as pd
from freqtrade.strategy import IStrategy
from strategies.AISwarmStrategy import AISwarmStrategy

# Mock Redis client
class MockRedis:
    def __init__(self):
        self.store = {}

    def get(self, key):
        return self.store.get(key)

    def set(self, key, value):
        self.store[key] = value

    def ping(self):
        return True

@pytest.fixture
def strategy():
    """Fixture for AISwarmStrategy"""
    config = {
        "stake_currency": "USDT",
        "stake_amount": "unlimited",
        "dry_run": True,
        "exchange": {
            "name": "binance",
            "pair_whitelist": ["BTC/USDT"]
        }
    }
    strat = AISwarmStrategy(config)
    strat.redis_client = MockRedis()
    return strat

class TestAISwarmStrategy:
    """Test suite for AISwarmStrategy"""

    def test_initialization(self, strategy):
        """Test strategy initialization"""
        assert isinstance(strategy, IStrategy)
        assert strategy.timeframe == '5m'
        assert strategy.can_short is True
        assert strategy.min_confidence == 0.70

    def test_get_consensus_signal(self, strategy):
        """Test retrieving consensus signal from Redis"""
        pair = "BTC/USDT"
        timeframe = "5m"
        key = f"consensus:latest:{pair}:{timeframe}"
        
        # Test when no signal is available
        assert strategy._get_consensus_signal(pair, timeframe) is None

        # Test with a valid signal
        signal_data = {
            "pair": pair,
            "signal_type": "long",
            "confidence": 0.85,
            "timeframe": timeframe,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "contributing_signals": 3,
            "sources": ["market_analysis", "technical", "whale_tracking"],
            "metadata": {}
        }
        strategy.redis_client.set(key, json.dumps(signal_data))
        
        retrieved_signal = strategy._get_consensus_signal(pair, timeframe)
        assert retrieved_signal is not None
        assert retrieved_signal["signal_type"] == "long"

    def test_populate_indicators(self, strategy):
        """Test populating indicators and AI signals"""
        dataframe = pd.DataFrame({
            'date': pd.to_datetime(['2023-01-01 12:00:00']),
            'open': [40000], 'high': [41000], 'low': [39000], 'close': [40500], 'volume': [100]
        })
        metadata = {'pair': 'BTC/USDT'}

        # Mock consensus signal
        strategy._get_consensus_signal = MagicMock(return_value={
            'signal_type': 'long',
            'confidence': 0.9,
            'contributing_signals': 3,
            'metadata': {'quality_score': 0.8}
        })

        df = strategy.populate_indicators(dataframe, metadata)

        assert 'ai_signal' in df.columns
        assert 'ai_confidence' in df.columns
        assert df.iloc[-1]['ai_signal'] == 'long'
        assert df.iloc[-1]['ai_confidence'] == 0.9

    def test_populate_entry_trend(self, strategy):
        """Test entry signal generation"""
        dataframe = pd.DataFrame({
            'ai_signal': ['long', 'short', 'neutral'],
            'ai_confidence': [0.8, 0.75, 0.6],
            'ai_sources': [3, 2, 1],
            'ai_has_conflict': [False, False, True],
            'ai_quality': [0.8, 0.6, 0.4],
            'rsi': [60, 40, 50],
            'volume': [150, 120, 80],
            'volume_ma': [100, 100, 100],
            'volatility_pct': [30, 40, 60]
        })

        df = strategy.populate_entry_trend(dataframe, {})

        assert 'enter_long' in df.columns
        assert 'enter_short' in df.columns
        assert df.iloc[0]['enter_long'] == 1
        assert df.iloc[1]['enter_short'] == 1
        assert 'enter_long' not in df.iloc[2] or df.iloc[2]['enter_long'] != 1

    def test_populate_exit_trend(self, strategy):
        """Test exit signal generation"""
        dataframe = pd.DataFrame({
            'ai_signal': ['close_long', 'short', 'neutral'],
            'ai_confidence': [0.8, 0.85, 0.6]
        })

        df = strategy.populate_exit_trend(dataframe, {})

        assert 'exit_long' in df.columns
        assert df.iloc[0]['exit_long'] == 1
        assert df.iloc[1]['exit_long'] == 1

    def test_custom_stake_amount(self, strategy):
        """Test dynamic stake amount calculation"""
        pair = "BTC/USDT"
        consensus = {
            'confidence': 0.85,
            'metadata': {'quality_score': 0.7, 'conflict_ratio': 0.1}
        }
        strategy._get_consensus_signal = MagicMock(return_value=consensus)

        stake = strategy.custom_stake_amount(
            pair=pair, current_time=datetime.now(), current_rate=40000,
            proposed_stake=1000, min_stake=10, max_stake=5000,
            leverage=1.0, entry_tag=None, side='long'
        )

        assert 10 < stake < 1000

    def test_leverage_adjustment(self, strategy):
        """Test dynamic leverage adjustment"""
        pair = "BTC/USDT"
        consensus = {
            'confidence': 0.9,
            'metadata': {'quality_score': 0.8, 'has_conflict': False}
        }
        strategy._get_consensus_signal = MagicMock(return_value=consensus)

        leverage = strategy.leverage(
            pair=pair, current_time=datetime.now(), current_rate=40000,
            proposed_leverage=5.0, max_leverage=10.0, entry_tag=None, side='long'
        )

        assert 1.0 < leverage <= 3.0

        # Test conflict case
        consensus_conflict = {
            'confidence': 0.9,
            'metadata': {'quality_score': 0.8, 'has_conflict': True}
        }
        strategy._get_consensus_signal = MagicMock(return_value=consensus_conflict)
        leverage_conflict = strategy.leverage(
            pair=pair, current_time=datetime.now(), current_rate=40000,
            proposed_leverage=5.0, max_leverage=10.0, entry_tag=None, side='long'
        )
        assert leverage_conflict == 1.0

if __name__ == "__main__":
    pytest.main()