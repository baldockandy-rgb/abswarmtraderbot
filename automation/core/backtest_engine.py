"""
BacktestEngine - Executes and analyzes Freqtrade backtests

Responsibilities:
- Run backtests with specified parameters
- Parse backtest results
- Calculate performance metrics
- Compare results to baseline
- Generate reports
"""

import subprocess
import json
import logging
import zipfile
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Optional, Tuple
import numpy as np

logger = logging.getLogger(__name__)


class BacktestEngine:
    """Manages backtest execution and analysis"""

    def __init__(self, freqtrade_container: str = "swarm_freqtrade",
                 results_dir: str = "/freqtrade/user_data/backtest_results"):
        """
        Initialize BacktestEngine

        Args:
            freqtrade_container: Docker container name
            results_dir: Directory where backtest results are stored
        """
        self.container = freqtrade_container
        self.results_dir = results_dir

    def run_backtest(self, strategy: str, pairs: List[str], timerange: str,
                    config: Optional[Dict] = None, breakdown: str = "day",
                    export: bool = True) -> Dict[str, any]:
        """
        Execute a backtest

        Args:
            strategy: Strategy name (e.g., "NostalgiaForInfinityX7")
            pairs: List of trading pairs
            timerange: Date range (e.g., "20250910-20251209")
            config: Optional config overrides
            breakdown: Breakdown period (day/week/month)
            export: Whether to export trades

        Returns:
            Dict with backtest results and metadata
        """
        logger.info(f"Running backtest: {strategy} on {len(pairs)} pairs")
        logger.info(f"Timerange: {timerange}, Breakdown: {breakdown}")

        start_time = datetime.utcnow()

        try:
            # Build command
            cmd = [
                "docker", "exec", self.container,
                "freqtrade", "backtesting",
                "--strategy", strategy,
                "--timerange", timerange,
                "--breakdown", breakdown
            ]

            # Add pairs
            cmd.extend(["--pairs"] + pairs)

            # Add export if requested
            if export:
                cmd.extend(["--export", "trades"])

            # Execute backtest
            logger.info(f"Executing: {' '.join(cmd[3:])}")  # Log command (without docker exec)
            result = subprocess.run(cmd, capture_output=True, text=True, timeout=600)

            end_time = datetime.utcnow()
            duration = (end_time - start_time).total_seconds()

            if result.returncode == 0:
                logger.info(f"✅ Backtest completed successfully in {duration:.1f}s")

                # Parse results
                parsed = self._parse_backtest_output(result.stdout)

                return {
                    "success": True,
                    "strategy": strategy,
                    "pairs": pairs,
                    "timerange": timerange,
                    "start_time": start_time.isoformat(),
                    "end_time": end_time.isoformat(),
                    "duration_seconds": duration,
                    "results": parsed,
                    "output": result.stdout
                }
            else:
                logger.error(f"❌ Backtest failed: {result.stderr}")
                return {
                    "success": False,
                    "error": result.stderr,
                    "duration_seconds": duration
                }

        except subprocess.TimeoutExpired:
            logger.error("⏱️ Backtest timeout (>10 minutes)")
            return {
                "success": False,
                "error": "Timeout after 10 minutes"
            }
        except Exception as e:
            logger.error(f"💥 Backtest error: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def parse_results(self, result_file: str) -> Dict[str, any]:
        """
        Parse Freqtrade backtest output file

        Args:
            result_file: Path to backtest result file (JSON or ZIP)

        Returns:
            Dict with parsed results
        """
        logger.info(f"Parsing backtest results: {result_file}")

        try:
            # Copy file from container to local
            local_path = f"/tmp/{Path(result_file).name}"
            cmd = ["docker", "cp", f"{self.container}:{result_file}", local_path]
            subprocess.run(cmd, check=True, timeout=30)

            # Parse based on file type
            if result_file.endswith('.zip'):
                return self._parse_zip_results(local_path)
            elif result_file.endswith('.json'):
                return self._parse_json_results(local_path)
            else:
                raise ValueError(f"Unsupported file type: {result_file}")

        except Exception as e:
            logger.error(f"Error parsing results: {e}")
            return {"error": str(e)}

    def calculate_metrics(self, results: Dict[str, any]) -> Dict[str, float]:
        """
        Calculate performance metrics from backtest results

        Metrics calculated:
        - Total trades, win rate, avg profit
        - Sharpe ratio, Sortino ratio, Calmar ratio
        - Max drawdown, avg drawdown
        - Profit factor, expectancy
        - Trades per day, avg hold time

        Args:
            results: Parsed backtest results

        Returns:
            Dict with calculated metrics
        """
        logger.info("Calculating performance metrics")

        metrics = {}

        try:
            # Extract basic stats
            metrics["total_trades"] = results.get("total_trades", 0)
            metrics["winning_trades"] = results.get("winning_trades", 0)
            metrics["losing_trades"] = results.get("losing_trades", 0)

            # Win rate
            if metrics["total_trades"] > 0:
                metrics["win_rate"] = metrics["winning_trades"] / metrics["total_trades"]
            else:
                metrics["win_rate"] = 0.0

            # Profit metrics
            metrics["total_profit_pct"] = results.get("total_profit_pct", 0.0)
            metrics["avg_profit_pct"] = results.get("avg_profit_pct", 0.0)
            metrics["best_trade_pct"] = results.get("best_trade_pct", 0.0)
            metrics["worst_trade_pct"] = results.get("worst_trade_pct", 0.0)

            # Risk-adjusted returns
            metrics["sharpe_ratio"] = results.get("sharpe", 0.0)
            metrics["sortino_ratio"] = results.get("sortino", 0.0)
            metrics["calmar_ratio"] = results.get("calmar", 0.0)

            # Drawdown
            metrics["max_drawdown_pct"] = results.get("max_drawdown_pct", 0.0)
            metrics["max_drawdown_abs"] = results.get("max_drawdown_abs", 0.0)

            # Trading frequency
            metrics["avg_duration_minutes"] = results.get("avg_duration_minutes", 0.0)
            metrics["trades_per_day"] = results.get("trades_per_day", 0.0)

            # Additional metrics
            metrics["profit_factor"] = results.get("profit_factor", 0.0)
            metrics["expectancy"] = results.get("expectancy", 0.0)

            logger.info(f"Calculated {len(metrics)} metrics")
            return metrics

        except Exception as e:
            logger.error(f"Error calculating metrics: {e}")
            return {}

    def compare_to_baseline(self, current_results: Dict[str, any],
                           baseline_results: Dict[str, any]) -> Dict[str, any]:
        """
        Compare current results to baseline

        Args:
            current_results: Current backtest results
            baseline_results: Baseline backtest results

        Returns:
            Dict with comparison and deltas
        """
        logger.info("Comparing to baseline")

        comparison = {
            "improved": [],
            "degraded": [],
            "unchanged": [],
            "deltas": {}
        }

        try:
            # Calculate current and baseline metrics
            current_metrics = self.calculate_metrics(current_results)
            baseline_metrics = self.calculate_metrics(baseline_results)

            # Compare each metric
            for metric, current_value in current_metrics.items():
                baseline_value = baseline_metrics.get(metric, 0)

                if baseline_value == 0:
                    delta_pct = 0
                else:
                    delta_pct = ((current_value - baseline_value) / abs(baseline_value)) * 100

                comparison["deltas"][metric] = {
                    "current": current_value,
                    "baseline": baseline_value,
                    "delta": current_value - baseline_value,
                    "delta_pct": delta_pct
                }

                # Categorize (for positive metrics like profit, win rate)
                if abs(delta_pct) < 5:  # Less than 5% change
                    comparison["unchanged"].append(metric)
                elif delta_pct > 0:
                    comparison["improved"].append(metric)
                else:
                    comparison["degraded"].append(metric)

            # Overall assessment
            comparison["overall"] = "improved" if len(comparison["improved"]) > len(comparison["degraded"]) else "degraded"

            logger.info(f"Comparison: {len(comparison['improved'])} improved, {len(comparison['degraded'])} degraded")
            return comparison

        except Exception as e:
            logger.error(f"Error comparing to baseline: {e}")
            return {"error": str(e)}

    def generate_report(self, results: Dict[str, any],
                       output_format: str = 'markdown') -> str:
        """
        Generate human-readable report

        Args:
            results: Backtest results
            output_format: 'markdown', 'html', or 'text'

        Returns:
            Formatted report string
        """
        logger.info(f"Generating {output_format} report")

        if output_format == 'markdown':
            return self._generate_markdown_report(results)
        elif output_format == 'html':
            return self._generate_html_report(results)
        else:
            return self._generate_text_report(results)

    # Helper methods

    def _parse_backtest_output(self, output: str) -> Dict[str, any]:
        """Parse backtest stdout output"""
        parsed = {
            "total_trades": 0,
            "winning_trades": 0,
            "losing_trades": 0,
            "total_profit_pct": 0.0,
            "avg_profit_pct": 0.0,
            "sharpe": 0.0,
            "max_drawdown_pct": 0.0
        }

        try:
            # Parse key metrics from output
            lines = output.split('\n')

            for line in lines:
                # Total trades
                if "Total/Daily Avg Trades" in line:
                    parts = line.split('│')
                    if len(parts) >= 2:
                        trades_str = parts[1].strip().split('/')[0].strip()
                        parsed["total_trades"] = int(trades_str)

                # Win/Draw/Loss
                elif "Win  Draw  Loss  Win%" in line and "│" in line:
                    # Next line usually has the stats
                    continue

                # Total profit %
                elif "Total profit %" in line:
                    parts = line.split('│')
                    if len(parts) >= 2:
                        profit_str = parts[1].strip().rstrip('%')
                        parsed["total_profit_pct"] = float(profit_str)

                # Sharpe ratio
                elif "Sharpe" in line and "│" in line:
                    parts = line.split('│')
                    if len(parts) >= 2:
                        sharpe_str = parts[1].strip()
                        try:
                            parsed["sharpe"] = float(sharpe_str)
                        except:
                            pass

                # Max drawdown
                elif "Max % of account underwater" in line or "Absolute drawdown" in line:
                    parts = line.split('│')
                    if len(parts) >= 2:
                        dd_str = parts[1].strip().split('(')[1].rstrip(')').rstrip('%')
                        parsed["max_drawdown_pct"] = float(dd_str)

            return parsed

        except Exception as e:
            logger.error(f"Error parsing output: {e}")
            return parsed

    def _parse_zip_results(self, zip_path: str) -> Dict[str, any]:
        """Parse zipped backtest results"""
        with zipfile.ZipFile(zip_path, 'r') as zf:
            # Find JSON file in zip
            json_files = [f for f in zf.namelist() if f.endswith('.json') and not f.endswith('.meta.json')]

            if json_files:
                with zf.open(json_files[0]) as jf:
                    data = json.load(jf)
                    return data

        return {}

    def _parse_json_results(self, json_path: str) -> Dict[str, any]:
        """Parse JSON backtest results"""
        with open(json_path, 'r') as f:
            return json.load(f)

    def _generate_markdown_report(self, results: Dict[str, any]) -> str:
        """Generate markdown format report"""
        metrics = self.calculate_metrics(results)

        report = f"""# Backtest Report

**Generated**: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}

## Summary

- **Total Trades**: {metrics.get('total_trades', 0)}
- **Win Rate**: {metrics.get('win_rate', 0)*100:.1f}%
- **Total Profit**: {metrics.get('total_profit_pct', 0):.2f}%
- **Avg Profit/Trade**: {metrics.get('avg_profit_pct', 0):.2f}%
- **Sharpe Ratio**: {metrics.get('sharpe_ratio', 0):.2f}
- **Max Drawdown**: {metrics.get('max_drawdown_pct', 0):.2f}%

## Risk-Adjusted Returns

- **Sharpe Ratio**: {metrics.get('sharpe_ratio', 0):.2f}
- **Sortino Ratio**: {metrics.get('sortino_ratio', 0):.2f}
- **Calmar Ratio**: {metrics.get('calmar_ratio', 0):.2f}

## Trade Statistics

- **Best Trade**: {metrics.get('best_trade_pct', 0):.2f}%
- **Worst Trade**: {metrics.get('worst_trade_pct', 0):.2f}%
- **Avg Duration**: {metrics.get('avg_duration_minutes', 0):.0f} minutes
- **Trades/Day**: {metrics.get('trades_per_day', 0):.2f}

---
*Generated by AI Swarm Trading Bot Automation System*
"""
        return report

    def _generate_html_report(self, results: Dict[str, any]) -> str:
        """Generate HTML format report"""
        md_report = self._generate_markdown_report(results)
        # In production, would convert markdown to HTML
        return f"<pre>{md_report}</pre>"

    def _generate_text_report(self, results: Dict[str, any]) -> str:
        """Generate plain text report"""
        return self._generate_markdown_report(results)


# Example usage
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    be = BacktestEngine()

    # Run a backtest
    result = be.run_backtest(
        strategy="NostalgiaForInfinityX7",
        pairs=["BNB/USDT:USDT", "XRP/USDT:USDT"],
        timerange="20251201-20251209",
        breakdown="day"
    )

    if result["success"]:
        print("✅ Backtest successful!")
        print(json.dumps(result["results"], indent=2))

        # Generate report
        report = be.generate_report(result["results"])
        print("\n" + report)
    else:
        print(f"❌ Backtest failed: {result.get('error')}")
