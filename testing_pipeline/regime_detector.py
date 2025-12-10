"""
Market Regime Detection
Classifies market conditions and matches strategies to regimes
"""

import logging
import pandas as pd
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime

from .config import REGIME_CONFIG
from .database import db
from .data_downloader import DataDownloader

logger = logging.getLogger('testing_pipeline.regime_detector')


class RegimeDetector:
    """
    Detects and classifies market regimes
    """

    def __init__(self):
        """Initialize regime detector"""
        self.config = REGIME_CONFIG
        self.downloader = DataDownloader()
        db.connect()
        logger.info("RegimeDetector initialized")

    def detect_regime(self, df: pd.DataFrame) -> str:
        """
        Detect market regime from OHLCV data

        Args:
            df: DataFrame with OHLCV data

        Returns:
            Regime name
        """
        if len(df) < 200:
            logger.warning("Insufficient data for regime detection")
            return 'unknown'

        # Calculate indicators
        indicators = self._calculate_indicators(df)

        # Classify regime
        regime = self._classify_regime(indicators)

        return regime

    def _calculate_indicators(self, df: pd.DataFrame) -> Dict:
        """
        Calculate technical indicators for regime detection

        Args:
            df: DataFrame with OHLCV data

        Returns:
            Dict with indicator values
        """
        indicators = {}

        # ADX (Average Directional Index) - trend strength
        adx_period = self.config['indicators']['adx_period']
        indicators['adx'] = self._calculate_adx(df, adx_period)

        # EMA200 - long-term trend
        ema_period = self.config['indicators']['ema_period']
        df['ema200'] = df['close'].ewm(span=ema_period, adjust=False).mean()
        indicators['price_above_ema'] = df['close'].iloc[-1] > df['ema200'].iloc[-1]
        indicators['ema_slope'] = (df['ema200'].iloc[-1] - df['ema200'].iloc[-20]) / df['ema200'].iloc[-20]

        # ATR (Average True Range) - volatility
        atr_period = self.config['indicators']['atr_period']
        indicators['atr'] = self._calculate_atr(df, atr_period)

        # Volatility percentile
        volatility_lookback = self.config['indicators']['volatility_lookback']
        recent_returns = df['close'].pct_change().tail(volatility_lookback)
        historical_returns = df['close'].pct_change()
        indicators['volatility'] = recent_returns.std()
        indicators['volatility_percentile'] = (
            (historical_returns.std() < indicators['volatility']).sum() / len(historical_returns)
        )

        return indicators

    def _calculate_adx(self, df: pd.DataFrame, period: int = 14) -> float:
        """Calculate ADX (Average Directional Index)"""
        high = df['high']
        low = df['low']
        close = df['close']

        # True Range
        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        # Directional Movement
        up_move = high - high.shift()
        down_move = low.shift() - low

        pos_dm = np.where((up_move > down_move) & (up_move > 0), up_move, 0)
        neg_dm = np.where((down_move > up_move) & (down_move > 0), down_move, 0)

        # Smoothed indicators
        atr = tr.rolling(window=period).mean()
        pos_di = 100 * pd.Series(pos_dm).rolling(window=period).mean() / atr
        neg_di = 100 * pd.Series(neg_dm).rolling(window=period).mean() / atr

        # ADX
        dx = 100 * abs(pos_di - neg_di) / (pos_di + neg_di)
        adx = dx.rolling(window=period).mean()

        return adx.iloc[-1] if not pd.isna(adx.iloc[-1]) else 0

    def _calculate_atr(self, df: pd.DataFrame, period: int = 14) -> float:
        """Calculate ATR (Average True Range)"""
        high = df['high']
        low = df['low']
        close = df['close']

        tr1 = high - low
        tr2 = abs(high - close.shift())
        tr3 = abs(low - close.shift())
        tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

        atr = tr.rolling(window=period).mean()

        return atr.iloc[-1] if not pd.isna(atr.iloc[-1]) else 0

    def _classify_regime(self, indicators: Dict) -> str:
        """
        Classify market regime based on indicators

        Args:
            indicators: Dict with indicator values

        Returns:
            Regime classification
        """
        adx = indicators['adx']
        price_above_ema = indicators['price_above_ema']
        volatility_percentile = indicators['volatility_percentile']

        adx_trend_threshold = self.config['indicators']['adx_trend_threshold']
        adx_weak_threshold = self.config['indicators']['adx_weak_threshold']

        # High volatility
        if volatility_percentile > 0.7:
            if price_above_ema:
                return 'volatile_bull'
            else:
                return 'volatile_bear'

        # Strong trend
        if adx > adx_trend_threshold:
            if price_above_ema:
                return 'trending_bull'
            else:
                return 'trending_bear'

        # Weak trend / ranging
        if adx < adx_weak_threshold:
            if volatility_percentile > 0.5:
                return 'choppy'
            else:
                return 'ranging'

        # Default to choppy if uncertain
        return 'choppy'

    def get_current_regime(self, pair: str, timeframe: str = '1h') -> Dict:
        """
        Get current market regime for a pair

        Args:
            pair: Trading pair
            timeframe: Timeframe (default: 1h)

        Returns:
            Dict with regime info
        """
        try:
            # Load data
            df = self.downloader.load_existing_data(pair, timeframe)

            if df is None or len(df) < 200:
                logger.warning(f"Insufficient data for {pair} {timeframe}")
                return {
                    'pair': pair,
                    'timeframe': timeframe,
                    'regime': 'unknown',
                    'confidence': 0.0
                }

            # Detect regime
            regime = self.detect_regime(df)

            return {
                'pair': pair,
                'timeframe': timeframe,
                'regime': regime,
                'detected_at': datetime.utcnow(),
                'confidence': 0.8  # Placeholder for confidence score
            }

        except Exception as e:
            logger.error(f"Failed to detect regime for {pair} {timeframe}: {e}")
            return {
                'pair': pair,
                'timeframe': timeframe,
                'regime': 'unknown',
                'confidence': 0.0
            }

    def calculate_regime_performance(self, strategy_id: int) -> List[Dict]:
        """
        Calculate strategy performance per regime

        Args:
            strategy_id: Strategy ID

        Returns:
            List of regime performance dicts
        """
        # Get all backtest results for strategy
        results = db.get_backtest_results(strategy_id=strategy_id)

        if not results:
            logger.warning(f"No backtest results for strategy {strategy_id}")
            return []

        # Group by regime (for now, simulate regime classification)
        # In production, this would analyze the actual market conditions during the backtest period
        regime_performance = {}

        for result in results:
            # Simplified: classify based on performance characteristics
            # In reality, you'd analyze the market data during the backtest period
            regime = self._infer_regime_from_result(result)

            if regime not in regime_performance:
                regime_performance[regime] = {
                    'regime': regime,
                    'results': []
                }

            regime_performance[regime]['results'].append(result)

        # Calculate aggregate stats per regime
        performance_list = []

        for regime, data in regime_performance.items():
            results_list = data['results']

            if not results_list:
                continue

            avg_profit = np.mean([r.get('total_profit_pct', 0) for r in results_list])
            avg_win_rate = np.mean([r.get('win_rate', 0) for r in results_list])
            avg_sharpe = np.mean([r.get('sharpe_ratio', 0) for r in results_list if r.get('sharpe_ratio')])
            avg_drawdown = np.mean([r.get('max_drawdown_pct', 0) for r in results_list])
            total_trades = sum([r.get('total_trades', 0) for r in results_list])

            performance = {
                'strategy_id': strategy_id,
                'pair': 'AGGREGATE',  # Across all pairs
                'timeframe': 'AGGREGATE',  # Across all timeframes
                'regime': regime,
                'total_trades': total_trades,
                'win_rate': avg_win_rate,
                'total_profit_pct': avg_profit,
                'sharpe_ratio': avg_sharpe if not np.isnan(avg_sharpe) else None,
                'max_drawdown_pct': avg_drawdown,
                'avg_trade_duration_minutes': 0,  # Would calculate from trade data
                'profit_factor': None  # Would calculate from trade data
            }

            # Store in database
            db.insert_regime_performance(performance)

            performance_list.append(performance)

        return performance_list

    def _infer_regime_from_result(self, result: Dict) -> str:
        """
        Infer regime from backtest result characteristics
        (Simplified - in production, analyze actual market data)

        Args:
            result: Backtest result

        Returns:
            Inferred regime
        """
        # This is a placeholder - in production, you'd analyze the actual
        # market conditions during the backtest period

        profit = result.get('total_profit_pct', 0)
        win_rate = result.get('win_rate', 0)
        trades = result.get('total_trades', 0)

        # Simple heuristic based on characteristics
        if profit > 30 and win_rate > 0.6:
            return 'trending_bull'
        elif profit > 20 and trades > 100:
            return 'volatile_bull'
        elif profit > 10:
            return 'ranging'
        elif profit < -10:
            return 'trending_bear'
        else:
            return 'choppy'

    def get_optimal_strategy_for_regime(self, regime: str, limit: int = 5) -> List[Dict]:
        """
        Get best strategies for a specific regime

        Args:
            regime: Market regime
            limit: Number of strategies to return

        Returns:
            List of top strategies for regime
        """
        # Get all strategies
        strategies = db.get_all_strategies()

        strategy_scores = []

        for strategy in strategies:
            # Get regime performance
            regime_perf = db.get_regime_performance(strategy['id'], regime)

            if not regime_perf:
                continue

            # Calculate score for this regime
            latest_perf = regime_perf[0]  # Most recent
            score = (
                latest_perf.get('total_profit_pct', 0) * 0.4 +
                (latest_perf.get('sharpe_ratio', 0) or 0) * 20 * 0.3 +
                latest_perf.get('win_rate', 0) * 100 * 0.3
            )

            strategy_scores.append({
                'strategy_id': strategy['id'],
                'strategy_name': strategy['name'],
                'regime': regime,
                'score': score,
                'profit': latest_perf.get('total_profit_pct', 0),
                'sharpe': latest_perf.get('sharpe_ratio'),
                'win_rate': latest_perf.get('win_rate', 0)
            })

        # Sort by score
        strategy_scores.sort(key=lambda x: x['score'], reverse=True)

        return strategy_scores[:limit]


def main():
    """Test regime detector"""
    import logging
    logging.basicConfig(level=logging.INFO)

    detector = RegimeDetector()

    # Test regime detection
    regime_info = detector.get_current_regime('BTC/USDT', '1h')
    print(f"Current regime: {regime_info}")

    # Test regime performance calculation
    strategies = db.get_all_strategies()
    if strategies:
        strategy = strategies[0]
        print(f"\nCalculating regime performance for {strategy['name']}...")
        performance = detector.calculate_regime_performance(strategy['id'])
        print(f"Regime performance: {performance}")


if __name__ == '__main__':
    main()
