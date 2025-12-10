"""
Parameter Optimization Script for AI Swarm Trading Bot
Tests various parameter combinations to find optimal settings
"""

import asyncio
import logging
import json
from datetime import datetime
from typing import Dict, List, Any, Tuple
import itertools
import pandas as pd
from backtest_runner import BacktestRunner

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class ParameterOptimizer:
    """
    Optimizes AI Swarm strategy parameters through systematic testing
    """

    def __init__(self):
        self.runner = BacktestRunner()
        self.results = []

    def define_parameter_grid(self) -> Dict[str, List[Any]]:
        """
        Define parameter combinations to test

        Returns:
            Dictionary of parameter names to value lists
        """
        return {
            # Signal aggregator parameters
            "min_consensus_confidence": [0.60, 0.65, 0.70, 0.75],
            "min_agreeing_signals": [2, 3, 4],
            "conflict_threshold": [0.3, 0.4, 0.5],

            # Strategy parameters
            "min_signal_quality": [0.3, 0.4, 0.5],
            "max_volatility_pct": [30, 40, 50, 60],

            # Risk management
            "stake_multiplier": [0.5, 0.75, 1.0],
            "max_leverage": [1.0, 2.0, 3.0],

            # Trading pairs
            "pair_count": [3, 5, 8]
        }

    def generate_test_configurations(
        self,
        max_combinations: int = 50
    ) -> List[Dict[str, Any]]:
        """
        Generate test configurations from parameter grid

        Args:
            max_combinations: Maximum number of combinations to test

        Returns:
            List of configuration dictionaries
        """
        param_grid = self.define_parameter_grid()

        # Generate all combinations
        keys = list(param_grid.keys())
        values = list(param_grid.values())

        all_combinations = list(itertools.product(*values))

        logger.info(f"Total possible combinations: {len(all_combinations)}")

        # Limit to max_combinations
        if len(all_combinations) > max_combinations:
            import random
            selected = random.sample(all_combinations, max_combinations)
        else:
            selected = all_combinations

        # Convert to list of dicts
        configurations = []
        for combo in selected:
            config = dict(zip(keys, combo))
            configurations.append(config)

        logger.info(f"Testing {len(configurations)} configurations")
        return configurations

    def run_parameter_sweep(
        self,
        pairs: List[str],
        timeframe: str = "5m",
        timerange: str = None,
        max_tests: int = 20
    ) -> pd.DataFrame:
        """
        Run backtest sweep across parameter combinations

        Args:
            pairs: Trading pairs to test
            timeframe: Candle timeframe
            timerange: Time range for testing
            max_tests: Maximum number of tests to run

        Returns:
            DataFrame with results
        """
        logger.info("=" * 80)
        logger.info("🔬 STARTING PARAMETER SWEEP")
        logger.info("=" * 80)

        configurations = self.generate_test_configurations(max_tests)

        results = []

        for i, config in enumerate(configurations, 1):
            logger.info(f"\n📊 Test {i}/{len(configurations)}")
            logger.info(f"Config: {json.dumps(config, indent=2)}")

            try:
                # Run backtest with this configuration
                # Note: Would need to modify strategy to accept these params
                # For now, using default backtest
                backtest_result = self.runner.run_backtest(
                    pairs=pairs,
                    timeframe=timeframe,
                    timerange=timerange,
                    stake_amount=100.0 * config.get("stake_multiplier", 1.0),
                    max_open_trades=config.get("pair_count", 3)
                )

                # Store results
                result_row = {
                    **config,
                    "test_number": i,
                    "timestamp": datetime.now().isoformat(),
                    **backtest_result
                }

                results.append(result_row)

                # Log summary
                if backtest_result.get("success"):
                    logger.info(f"✅ Test {i} completed")
                    logger.info(f"   Total Profit: {backtest_result.get('total_profit_pct', 'N/A')}")
                    logger.info(f"   Win/Loss: {backtest_result.get('win_loss_ratio', 'N/A')}")
                else:
                    logger.warning(f"⚠️  Test {i} failed: {backtest_result.get('error')}")

            except Exception as e:
                logger.error(f"❌ Test {i} error: {e}", exc_info=True)
                results.append({
                    **config,
                    "test_number": i,
                    "success": False,
                    "error": str(e)
                })

        # Convert to DataFrame
        df = pd.DataFrame(results)

        # Save results
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        results_file = f"./results/parameter_sweep_{timestamp}.csv"
        df.to_csv(results_file, index=False)
        logger.info(f"\n💾 Results saved to: {results_file}")

        return df

    def analyze_results(self, df: pd.DataFrame) -> Dict[str, Any]:
        """
        Analyze parameter sweep results to find optimal settings

        Args:
            df: Results DataFrame

        Returns:
            Analysis summary
        """
        logger.info("\n" + "=" * 80)
        logger.info("📈 ANALYZING RESULTS")
        logger.info("=" * 80)

        # Filter successful tests
        successful = df[df['success'] == True]

        if len(successful) == 0:
            logger.warning("No successful tests to analyze")
            return {}

        # Find best performing configurations
        analysis = {
            "total_tests": len(df),
            "successful_tests": len(successful),
            "success_rate": len(successful) / len(df) * 100
        }

        # Best by different metrics (if available)
        numeric_cols = successful.select_dtypes(include=['number']).columns

        if 'total_profit_pct' in successful.columns:
            best_profit_idx = successful['total_profit_pct'].idxmax()
            analysis["best_by_profit"] = successful.loc[best_profit_idx].to_dict()

        if 'sharpe_ratio' in successful.columns:
            best_sharpe_idx = successful['sharpe_ratio'].idxmax()
            analysis["best_by_sharpe"] = successful.loc[best_sharpe_idx].to_dict()

        if 'win_loss_ratio' in successful.columns:
            best_winrate_idx = successful['win_loss_ratio'].idxmax()
            analysis["best_by_winrate"] = successful.loc[best_winrate_idx].to_dict()

        # Parameter correlation analysis
        logger.info("\n🔍 Parameter Importance:")

        # Calculate correlations (simplified)
        param_cols = [col for col in successful.columns if col in self.define_parameter_grid().keys()]

        for param in param_cols:
            if successful[param].nunique() > 1:
                # Group by parameter value and calculate mean profit
                grouped = successful.groupby(param).agg({
                    'total_profit_pct': 'mean',
                    'test_number': 'count'
                })
                logger.info(f"\n{param}:")
                logger.info(grouped)

        return analysis

    def generate_optimal_config(self, analysis: Dict[str, Any]) -> Dict[str, Any]:
        """
        Generate recommended configuration based on analysis

        Args:
            analysis: Analysis results

        Returns:
            Recommended configuration
        """
        if "best_by_sharpe" in analysis:
            recommended = analysis["best_by_sharpe"]
        elif "best_by_profit" in analysis:
            recommended = analysis["best_by_profit"]
        else:
            logger.warning("No optimal configuration found")
            return {}

        # Extract only parameter values
        param_grid = self.define_parameter_grid()
        optimal_config = {
            key: recommended.get(key)
            for key in param_grid.keys()
            if key in recommended
        }

        logger.info("\n" + "=" * 80)
        logger.info("✨ RECOMMENDED CONFIGURATION")
        logger.info("=" * 80)
        logger.info(json.dumps(optimal_config, indent=2))

        return optimal_config


async def main():
    """Main entry point for parameter optimization"""

    optimizer = ParameterOptimizer()

    # Define test parameters
    pairs = ["BTC/USDT", "ETH/USDT", "SOL/USDT"]
    timeframe = "5m"
    max_tests = 10  # Start with small number for testing

    logger.info("AI Swarm Trading Bot - Parameter Optimizer")
    logger.info("=" * 80)

    # Create results directory
    import os
    os.makedirs("./results", exist_ok=True)

    # Step 1: Ensure data is downloaded
    logger.info("Ensuring historical data is available...")
    optimizer.runner.download_historical_data(pairs, timeframe, days=30)

    # Step 2: Run parameter sweep
    logger.info(f"\nRunning parameter sweep (max {max_tests} tests)...")
    results_df = optimizer.run_parameter_sweep(
        pairs=pairs,
        timeframe=timeframe,
        max_tests=max_tests
    )

    # Step 3: Analyze results
    analysis = optimizer.analyze_results(results_df)

    # Step 4: Generate optimal configuration
    optimal_config = optimizer.generate_optimal_config(analysis)

    # Save optimal configuration
    if optimal_config:
        config_file = f"./results/optimal_config_{datetime.now().strftime('%Y%m%d')}.json"
        with open(config_file, 'w') as f:
            json.dump(optimal_config, f, indent=2)
        logger.info(f"\n💾 Optimal configuration saved to: {config_file}")

    logger.info("\n✅ Optimization complete!")


if __name__ == "__main__":
    asyncio.run(main())
