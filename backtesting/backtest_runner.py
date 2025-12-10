"""
Backtesting Runner for AI Swarm Trading Strategy
Tests historical performance with signal replay
"""

import os
import sys
import json
import asyncio
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any
import pandas as pd
import subprocess

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class BacktestRunner:
    """
    Runs backtests for the AI Swarm Trading Strategy using Freqtrade
    """

    def __init__(
        self,
        strategy_path: str = "../strategies/AISwarmStrategy.py",
        config_path: str = "../config/freqtrade_backtest.json",
        data_dir: str = "./data"
    ):
        self.strategy_path = strategy_path
        self.config_path = config_path
        self.data_dir = data_dir

        # Create data directory if it doesn't exist
        os.makedirs(data_dir, exist_ok=True)

        logger.info("BacktestRunner initialized")

    def download_historical_data(
        self,
        pairs: List[str],
        timeframe: str = "5m",
        days: int = 30,
        exchange: str = "binance"
    ) -> bool:
        """
        Download historical OHLCV data for backtesting

        Args:
            pairs: List of trading pairs
            timeframe: Candle timeframe
            days: Number of days of history
            exchange: Exchange name

        Returns:
            True if successful
        """
        logger.info(f"Downloading {days} days of data for {len(pairs)} pairs...")

        try:
            # Calculate date range
            end_date = datetime.now()
            start_date = end_date - timedelta(days=days)

            # Build freqtrade download command
            pairs_str = " ".join(pairs)

            cmd = [
                "freqtrade", "download-data",
                "--exchange", exchange,
                "--pairs", *pairs,
                "--timeframes", timeframe,
                "--days", str(days),
                "--datadir", self.data_dir,
                "--config", self.config_path
            ]

            logger.info(f"Command: {' '.join(cmd)}")

            # Run download
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )

            if result.returncode == 0:
                logger.info("✅ Historical data downloaded successfully")
                logger.info(result.stdout)
                return True
            else:
                logger.error(f"❌ Data download failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"❌ Error downloading data: {e}", exc_info=True)
            return False

    def run_backtest(
        self,
        pairs: List[str],
        timeframe: str = "5m",
        timerange: str = None,
        stake_amount: float = 100.0,
        max_open_trades: int = 3,
        enable_protections: bool = True
    ) -> Dict[str, Any]:
        """
        Run backtest with specified parameters

        Args:
            pairs: Trading pairs to test
            timeframe: Candle timeframe
            timerange: Time range (e.g., "20240101-20240131")
            stake_amount: Stake per trade
            max_open_trades: Max concurrent trades
            enable_protections: Enable Freqtrade protections

        Returns:
            Backtest results dictionary
        """
        logger.info("=" * 80)
        logger.info("🧪 STARTING BACKTEST")
        logger.info(f"   Pairs: {pairs}")
        logger.info(f"   Timeframe: {timeframe}")
        logger.info(f"   Stake: ${stake_amount}")
        logger.info(f"   Max trades: {max_open_trades}")
        logger.info("=" * 80)

        try:
            # Build backtest command
            cmd = [
                "freqtrade", "backtesting",
                "--strategy", "AISwarmStrategy",
                "--strategy-path", os.path.dirname(self.strategy_path),
                "--config", self.config_path,
                "--datadir", self.data_dir,
                "--timeframe", timeframe,
                "--max-open-trades", str(max_open_trades),
                "--stake-amount", str(stake_amount),
                "--export", "trades",
                "--export-filename", f"backtest_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
            ]

            if timerange:
                cmd.extend(["--timerange", timerange])

            if enable_protections:
                cmd.append("--enable-protections")

            # Add pairs
            for pair in pairs:
                cmd.extend(["--pairs", pair])

            logger.info(f"Running: {' '.join(cmd)}")

            # Run backtest
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=1800  # 30 minute timeout
            )

            # Parse results
            if result.returncode == 0:
                logger.info("✅ Backtest completed successfully")

                # Extract key metrics from output
                output = result.stdout
                logger.info("\n" + output)

                # Parse JSON results if available
                results = self._parse_backtest_output(output)
                return results
            else:
                logger.error(f"❌ Backtest failed: {result.stderr}")
                return {"success": False, "error": result.stderr}

        except Exception as e:
            logger.error(f"❌ Error running backtest: {e}", exc_info=True)
            return {"success": False, "error": str(e)}

    def _parse_backtest_output(self, output: str) -> Dict[str, Any]:
        """Parse backtest output to extract metrics"""
        results = {"success": True}

        try:
            # Extract metrics using regex or parsing
            lines = output.split('\n')

            for line in lines:
                if "Total/Daily Avg Profit" in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        results["total_profit_pct"] = parts[-1]

                elif "Win/Loss Ratio" in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        results["win_loss_ratio"] = parts[-1]

                elif "Sharpe" in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        results["sharpe_ratio"] = parts[-1]

                elif "Max Drawdown" in line:
                    parts = line.split()
                    if len(parts) >= 2:
                        results["max_drawdown"] = parts[-1]

            return results

        except Exception as e:
            logger.warning(f"Could not parse all metrics: {e}")
            return results

    def run_optimization(
        self,
        pairs: List[str],
        timeframe: str = "5m",
        epochs: int = 100,
        optimization_metric: str = "sharpe",
        timerange: str = None
    ) -> Dict[str, Any]:
        """
        Run hyperparameter optimization

        Args:
            pairs: Trading pairs
            timeframe: Candle timeframe
            epochs: Number of optimization epochs
            optimization_metric: Metric to optimize (sharpe, profit, etc.)
            timerange: Time range for optimization

        Returns:
            Optimization results
        """
        logger.info("=" * 80)
        logger.info("🔧 STARTING HYPERPARAMETER OPTIMIZATION")
        logger.info(f"   Pairs: {pairs}")
        logger.info(f"   Epochs: {epochs}")
        logger.info(f"   Metric: {optimization_metric}")
        logger.info("=" * 80)

        try:
            cmd = [
                "freqtrade", "hyperopt",
                "--strategy", "AISwarmStrategy",
                "--strategy-path", os.path.dirname(self.strategy_path),
                "--config", self.config_path,
                "--datadir", self.data_dir,
                "--timeframe", timeframe,
                "--epochs", str(epochs),
                "--hyperopt-loss", f"Sharpe{optimization_metric.capitalize()}HyperOptLoss",
                "--spaces", "buy", "sell", "roi", "stoploss"
            ]

            if timerange:
                cmd.extend(["--timerange", timerange])

            for pair in pairs:
                cmd.extend(["--pairs", pair])

            logger.info(f"Running: {' '.join(cmd)}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=7200  # 2 hour timeout
            )

            if result.returncode == 0:
                logger.info("✅ Optimization completed successfully")
                logger.info("\n" + result.stdout)
                return {"success": True, "output": result.stdout}
            else:
                logger.error(f"❌ Optimization failed: {result.stderr}")
                return {"success": False, "error": result.stderr}

        except Exception as e:
            logger.error(f"❌ Error running optimization: {e}", exc_info=True)
            return {"success": False, "error": str(e)}

    def generate_backtest_report(
        self,
        results_file: str,
        output_dir: str = "./reports"
    ) -> bool:
        """
        Generate detailed backtest report with plots

        Args:
            results_file: Path to backtest results JSON
            output_dir: Directory for report output

        Returns:
            True if successful
        """
        logger.info(f"Generating backtest report from {results_file}")

        try:
            os.makedirs(output_dir, exist_ok=True)

            cmd = [
                "freqtrade", "plot-dataframe",
                "--strategy", "AISwarmStrategy",
                "--strategy-path", os.path.dirname(self.strategy_path),
                "--config", self.config_path,
                "--datadir", self.data_dir,
                "--export-filename", results_file,
                "--plot-dir", output_dir
            ]

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=600
            )

            if result.returncode == 0:
                logger.info(f"✅ Report generated in {output_dir}")
                return True
            else:
                logger.error(f"❌ Report generation failed: {result.stderr}")
                return False

        except Exception as e:
            logger.error(f"❌ Error generating report: {e}", exc_info=True)
            return False


def main():
    """Main entry point for backtesting"""

    runner = BacktestRunner(
        strategy_path="../strategies/AISwarmStrategy.py",
        config_path="./backtest_config.json",
        data_dir="./data"
    )

    # Define test parameters
    pairs = ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
    timeframe = "5m"
    days = 30

    # Step 1: Download historical data
    logger.info("Step 1: Downloading historical data...")
    if not runner.download_historical_data(pairs, timeframe, days):
        logger.error("Failed to download data. Exiting.")
        return

    # Step 2: Run backtest
    logger.info("\nStep 2: Running backtest...")
    results = runner.run_backtest(
        pairs=pairs,
        timeframe=timeframe,
        stake_amount=100.0,
        max_open_trades=3
    )

    if results.get("success"):
        logger.info("\n📊 Backtest Results:")
        for key, value in results.items():
            if key != "success":
                logger.info(f"   {key}: {value}")
    else:
        logger.error(f"Backtest failed: {results.get('error')}")

    # Step 3: Optional - Run optimization
    run_opt = input("\nRun hyperparameter optimization? (y/N): ")
    if run_opt.lower() == 'y':
        logger.info("\nStep 3: Running optimization...")
        opt_results = runner.run_optimization(
            pairs=pairs,
            timeframe=timeframe,
            epochs=50
        )

        if not opt_results.get("success"):
            logger.error(f"Optimization failed: {opt_results.get('error')}")


if __name__ == "__main__":
    main()
