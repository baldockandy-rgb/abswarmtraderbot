"""
BacktestRunner - Simplified interface for running backtests

This is a high-level wrapper around BacktestEngine for pipeline usage.
Provides a simple API for downloading data and running backtests.
"""

import logging
from typing import List, Optional, Dict
from .backtest_engine import BacktestEngine
from .data_manager import DataManager

logger = logging.getLogger(__name__)


class BacktestRunner:
    """High-level interface for backtest operations"""

    def __init__(self, container_name: str = "swarm_freqtrade",
                 strategy: str = "NostalgiaForInfinityX7",
                 pairs: Optional[List[str]] = None):
        """
        Initialize BacktestRunner

        Args:
            container_name: Docker container name
            strategy: Strategy to test
            pairs: List of pairs (e.g., ["BTC/USDT:USDT"])
        """
        self.container_name = container_name
        self.strategy = strategy
        self.pairs = pairs or [
            "BNB/USDT:USDT", "XRP/USDT:USDT", "DOGE/USDT:USDT",
            "LINK/USDT:USDT", "AVAX/USDT:USDT", "ADA/USDT:USDT", "DOT/USDT:USDT"
        ]

        # Initialize engines
        self.backtest_engine = BacktestEngine(freqtrade_container=container_name)
        self.data_manager = DataManager(freqtrade_container=container_name)

    def download_data(self, days: int = 7, timeframes: Optional[List[str]] = None):
        """
        Download historical data

        Args:
            days: Number of days to download
            timeframes: List of timeframes (e.g., ["5m", "15m", "1h"])
        """
        timeframes = timeframes or ["5m", "15m", "1h", "4h", "1d"]

        logger.info(f"Downloading {days} days for {len(self.pairs)} pairs")

        result = self.data_manager.download_latest_data(
            pairs=self.pairs,
            timeframes=timeframes,
            days=days
        )

        if not result.get("success"):
            logger.warning(f"Some downloads failed: {result.get('errors')}")
        else:
            logger.info("✅ Data download complete")

    def run_backtest(self, timerange: str, stake_amount: float = 100,
                    export_trades: bool = True) -> Optional[Dict]:
        """
        Run backtest and return parsed results

        Args:
            timerange: Date range (e.g., "20250101-20250107")
            stake_amount: Stake amount per trade
            export_trades: Whether to export trade list

        Returns:
            Dict with backtest results or None if failed
        """
        logger.info(f"Running backtest: {self.strategy}")
        logger.info(f"  Pairs: {', '.join(self.pairs[:3])}{'...' if len(self.pairs) > 3 else ''}")
        logger.info(f"  Timerange: {timerange}")

        try:
            # Run backtest
            result = self.backtest_engine.run_backtest(
                strategy=self.strategy,
                pairs=self.pairs,
                timerange=timerange,
                stake_amount=stake_amount,
                enable_position_stacking=False,
                max_open_trades=3
            )

            if not result or not result.get("success"):
                logger.error("Backtest failed")
                return None

            # Parse results
            parsed = self._parse_results(result)
            return parsed

        except Exception as e:
            logger.exception(f"Backtest error: {e}")
            return None

    def _parse_results(self, raw_result: Dict) -> Dict:
        """Parse raw backtest output into clean metrics"""
        # Extract metrics from raw result
        metrics = raw_result.get("metrics", {})

        return {
            # Core metrics
            "total_trades": metrics.get("total_trades", 0),
            "winning_trades": metrics.get("winning_trades", 0),
            "losing_trades": metrics.get("losing_trades", 0),
            "win_rate": metrics.get("win_rate_pct", 0),

            # Profit metrics
            "total_profit_pct": metrics.get("total_profit_pct", 0),
            "total_profit_abs": metrics.get("total_profit_abs", 0),
            "avg_profit_pct": metrics.get("avg_profit_pct", 0),
            "avg_winning_profit_pct": metrics.get("avg_winning_profit_pct", 0),
            "avg_losing_profit_pct": metrics.get("avg_losing_profit_pct", 0),

            # Risk metrics
            "max_drawdown_pct": metrics.get("max_drawdown_pct", 0),
            "max_drawdown_abs": metrics.get("max_drawdown_abs", 0),
            "sharpe_ratio": metrics.get("sharpe_ratio", 0),
            "sortino_ratio": metrics.get("sortino_ratio", 0),
            "calmar_ratio": metrics.get("calmar_ratio", 0),

            # Trade duration
            "avg_duration_minutes": metrics.get("avg_duration_minutes", 0),
            "median_duration_minutes": metrics.get("median_duration_minutes", 0),
            "max_duration_minutes": metrics.get("max_duration_minutes", 0),
            "min_duration_minutes": metrics.get("min_duration_minutes", 0),

            # Best/worst
            "best_trade_pct": metrics.get("best_trade_pct", 0),
            "worst_trade_pct": metrics.get("worst_trade_pct", 0),

            # Per-pair breakdown (if available)
            "pair_results": raw_result.get("pair_results", {}),

            # Raw data
            "raw_output": raw_result.get("output", ""),
            "timestamp": raw_result.get("timestamp")
        }


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    runner = BacktestRunner(
        strategy="NostalgiaForInfinityX7",
        pairs=["BNB/USDT:USDT", "XRP/USDT:USDT"]
    )

    # Download 7 days of data
    runner.download_data(days=7)

    # Run backtest
    result = runner.run_backtest(timerange="20250203-20250210")

    if result:
        print(f"\n✅ Backtest Complete:")
        print(f"  Total Trades: {result['total_trades']}")
        print(f"  Win Rate: {result['win_rate']:.1f}%")
        print(f"  Total Profit: {result['total_profit_pct']:.2f}%")
        print(f"  Max Drawdown: {result['max_drawdown_pct']:.2f}%")
