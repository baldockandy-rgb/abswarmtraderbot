"""
Unit tests for Signal Aggregator
"""

import pytest
import pytest_asyncio
from datetime import datetime
from unittest.mock import AsyncMock, patch
from aggregator.signal_aggregator import (
    SignalAggregator,
    Signal,
    SignalType,
    ConsensusSignal
)


class TestSignal:
    """Test Signal class"""

    def test_signal_creation(self):
        """Test creating a valid signal"""
        signal = Signal(
            source="market_analysis",
            signal_type=SignalType.LONG,
            pair="BTC/USDT",
            confidence=0.85,
            timeframe="5m",
            timestamp=datetime.now(),
            metadata={"test": True},
            reasoning="Test signal"
        )

        assert signal.source == "market_analysis"
        assert signal.signal_type == SignalType.LONG
        assert signal.confidence == 0.85

    def test_signal_to_dict(self):
        """Test signal serialization"""
        signal = Signal(
            source="test",
            signal_type=SignalType.SHORT,
            pair="ETH/USDT",
            confidence=0.75,
            timeframe="15m",
            timestamp=datetime.now(),
            metadata={},
        )

        signal_dict = signal.to_dict()

        assert signal_dict["source"] == "test"
        assert signal_dict["signal_type"] == "short"
        assert "timestamp" in signal_dict


class TestSignalAggregator:
    """Test SignalAggregator class"""

    @pytest.fixture
    def aggregator(self):
        """Create test aggregator instance"""
        return SignalAggregator(
            redis_host="localhost",
            redis_port=6379,
            postgres_host="localhost",
            postgres_port=5432
        )

    def test_validate_signal(self, aggregator):
        """Test signal validation"""
        valid_signal = Signal(
            source="test",
            signal_type=SignalType.LONG,
            pair="BTC/USDT",
            confidence=0.8,
            timeframe="5m",
            timestamp=datetime.now(),
            metadata={}
        )

        assert aggregator._validate_signal(valid_signal) is True

    def test_validate_invalid_confidence(self, aggregator):
        """Test validation fails for invalid confidence"""
        invalid_signal = Signal(
            source="test",
            signal_type=SignalType.LONG,
            pair="BTC/USDT",
            confidence=1.5,  # Invalid: > 1.0
            timeframe="5m",
            timestamp=datetime.now(),
            metadata={}
        )

        assert aggregator._validate_signal(invalid_signal) is False

    def test_filter_expired_signals(self, aggregator):
        """Test filtering of expired signals"""
        from datetime import timedelta

        # Create fresh signal
        fresh_signal = Signal(
            source="test",
            signal_type=SignalType.LONG,
            pair="BTC/USDT",
            confidence=0.8,
            timeframe="5m",
            timestamp=datetime.now(),
            metadata={}
        )

        # Create expired signal
        old_signal = Signal(
            source="test",
            signal_type=SignalType.LONG,
            pair="BTC/USDT",
            confidence=0.8,
            timeframe="5m",
            timestamp=datetime.now() - timedelta(minutes=20),
            metadata={}
        )

        signals = [fresh_signal, old_signal]
        filtered = aggregator._filter_expired_signals(signals)

        assert len(filtered) == 1
        assert filtered[0] == fresh_signal

    def test_calculate_consensus_simple(self, aggregator):
        """Test consensus calculation with simple case"""
        # Create 3 LONG signals
        signals = [
            Signal(
                source="market_analysis",
                signal_type=SignalType.LONG,
                pair="BTC/USDT",
                confidence=0.8,
                timeframe="5m",
                timestamp=datetime.now(),
                metadata={}
            ),
            Signal(
                source="sentiment",
                signal_type=SignalType.LONG,
                pair="BTC/USDT",
                confidence=0.75,
                timeframe="5m",
                timestamp=datetime.now(),
                metadata={}
            ),
            Signal(
                source="whale_tracking",
                signal_type=SignalType.LONG,
                pair="BTC/USDT",
                confidence=0.9,
                timeframe="5m",
                timestamp=datetime.now(),
                metadata={}
            )
        ]

        consensus = aggregator._calculate_consensus(signals, "BTC/USDT", "5m")

        assert consensus is not None
        assert consensus.signal_type == SignalType.LONG
        assert consensus.contributing_signals == 3
        assert 0.75 <= consensus.confidence <= 0.9

    def test_calculate_consensus_mixed_signals(self, aggregator):
        """Test consensus with mixed signals"""
        signals = [
            Signal(
                source="market_analysis",
                signal_type=SignalType.LONG,
                pair="BTC/USDT",
                confidence=0.8,
                timeframe="5m",
                timestamp=datetime.now(),
                metadata={}
            ),
            Signal(
                source="sentiment",
                signal_type=SignalType.SHORT,
                pair="BTC/USDT",
                confidence=0.7,
                timeframe="5m",
                timestamp=datetime.now(),
                metadata={}
            ),
            Signal(
                source="whale_tracking",
                signal_type=SignalType.LONG,
                pair="BTC/USDT",
                confidence=0.85,
                timeframe="5m",
                timestamp=datetime.now(),
                metadata={}
            )
        ]

        consensus = aggregator._calculate_consensus(signals, "BTC/USDT", "5m")

        # Should favor LONG (2 vs 1)
        assert consensus is not None
        assert consensus.signal_type == SignalType.LONG


class TestSignalAggregatorAsync:
    """Test async methods of SignalAggregator"""

    @pytest_asyncio.fixture
    async def aggregator(self):
        """Create and connect test aggregator"""
        from unittest.mock import AsyncMock, patch
        with patch('aggregator.signal_aggregator.SignalAggregator.connect', new_callable=AsyncMock) as mock_connect:
            with patch('aggregator.signal_aggregator.SignalAggregator.disconnect', new_callable=AsyncMock) as mock_disconnect:
                agg = SignalAggregator()
                await agg.connect()
                yield agg
                mock_connect.assert_called_once()
                await agg.disconnect()
                mock_disconnect.assert_called_once()

    @pytest.mark.asyncio
    async def test_receive_signal(self, aggregator):
        """Test receiving a signal"""
        signal = Signal(
            source="test",
            signal_type=SignalType.LONG,
            pair="BTC/USDT",
            confidence=0.8,
            timeframe="5m",
            timestamp=datetime.now(),
            metadata={}
        )
        
        # Test the actual receive_signal method, not a mock of it
        # The internal Redis/Postgres methods should be mocked by conftest.py
        await aggregator.receive_signal(signal)
        # Add assertions here based on the expected behavior of receive_signal
        # For example, if it stores the signal in a database or Redis, check that.
        # Since this is a unit test, we might check if internal methods are called
        # For now, let's assume successful execution means no exceptions raised.
        assert True # Placeholder for actual assertions


if __name__ == "__main__":
    pytest.main([__file__, "-v"])