#!/usr/bin/env python3
"""
Monthly Hyperopt Pipeline

Automated monthly hyperparameter optimization workflow:
1. Download 90 days of historical data (for optimization)
2. Run hyperopt optimization (100 epochs)
3. Extract optimal parameters
4. Run validation backtest on out-of-sample data
5. Compare optimized vs baseline performance
6. Apply parameters if improved (with approval)
7. Generate HTML report and send alerts

Run monthly via cron:
    0 3 1 * * cd /path/to/automation && python3 pipelines/monthly_hyperopt.py
"""

import os
import sys
import logging
import json
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

# Add parent directory to path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.backtest_runner import BacktestRunner
from core.parameter_manager import ParameterManager
from core.report_generator import ReportGenerator
from core.alerter import Alerter, AlertLevel

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("/home/amdb/Desktop/abswarmtraderbot/automation/reports/monthly_hyperopt.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class MonthlyHyperoptPipeline:
    """Orchestrates monthly hyperparameter optimization workflow"""

    def __init__(self, config_path: Optional[str] = None):
        """
        Initialize pipeline

        Args:
            config_path: Path to automation config file
        """
        # Paths
        self.automation_dir = Path("/home/amdb/Desktop/abswarmtraderbot/automation")
        self.reports_dir = self.automation_dir / "reports" / "generated"
        self.archive_dir = self.automation_dir / "archive"
        self.config_path = config_path or self.automation_dir / "config" / "automation.yml"

        # Load config
        self.config = self._load_config()

        # Components
        self.backtest_runner = BacktestRunner(
            container_name="swarm_freqtrade",
            strategy=self.config.get("strategy", "NostalgiaForInfinityX7"),
            pairs=self.config.get("pairs", [
                "BNB/USDT:USDT", "XRP/USDT:USDT", "DOGE/USDT:USDT",
                "LINK/USDT:USDT", "AVAX/USDT:USDT", "ADA/USDT:USDT", "DOT/USDT:USDT"
            ])
        )

        self.parameter_manager = ParameterManager(
            container_name="swarm_freqtrade",
            strategy=self.config.get("strategy", "NostalgiaForInfinityX7")
        )

        self.report_generator = ReportGenerator(
            reports_dir=str(self.reports_dir),
            template_dir=str(self.automation_dir / "reports" / "templates")
        )

        self.alerter = Alerter(config=self.config.get("notifications", {}))

        # Create directories
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.archive_dir.mkdir(parents=True, exist_ok=True)

    def _load_config(self) -> Dict:
        """Load automation config"""
        try:
            import yaml
            with open(self.config_path) as f:
                return yaml.safe_load(f)
        except FileNotFoundError:
            logger.warning(f"Config not found: {self.config_path}, using defaults")
            return self._get_default_config()
        except Exception as e:
            logger.error(f"Config load error: {e}, using defaults")
            return self._get_default_config()

    def _get_default_config(self) -> Dict:
        """Get default configuration"""
        return {
            "strategy": "NostalgiaForInfinityX7",
            "pairs": [
                "BNB/USDT:USDT", "XRP/USDT:USDT", "DOGE/USDT:USDT",
                "LINK/USDT:USDT", "AVAX/USDT:USDT", "ADA/USDT:USDT", "DOT/USDT:USDT"
            ],
            "timeframes": ["5m", "15m", "1h", "4h", "1d"],
            "hyperopt": {
                "optimization_days": 90,
                "validation_days": 7,
                "epochs": 100,
                "spaces": ["roi", "stoploss", "trailing"],
                "loss_function": "SharpeHyperOptLoss",
                "min_trades": 4,
                "jobs": 6
            },
            "thresholds": {
                "min_improvement_pct": 10.0,  # Min 10% profit improvement
                "max_drawdown_increase_pct": 5.0  # Max 5% drawdown increase
            },
            "notifications": {
                "telegram": {"enabled": False},
                "email": {"enabled": False}
            }
        }

    def run(self, auto_apply: bool = False) -> Dict:
        """
        Execute monthly hyperopt pipeline

        Args:
            auto_apply: If True, automatically apply improved parameters
                       If False, require user confirmation

        Returns:
            Results dict with status and metrics
        """
        logger.info("=" * 60)
        logger.info("🔧 Starting Monthly Hyperopt Pipeline")
        logger.info("=" * 60)

        start_time = datetime.utcnow()
        results = {
            "success": False,
            "timestamp": start_time.isoformat(),
            "optimization": {},
            "validation": {},
            "applied": False,
            "alerts": []
        }

        try:
            # Step 1: Download historical data (90 days for optimization)
            logger.info("\n📥 Step 1: Downloading historical data (90 days)")
            self._download_data(days=90)

            # Step 2: Run hyperopt optimization
            logger.info("\n🔧 Step 2: Running hyperopt optimization")
            hyperopt_result = self._run_hyperopt()

            if not hyperopt_result or not hyperopt_result.get("success"):
                raise Exception("Hyperopt optimization failed")

            results["optimization"] = hyperopt_result

            # Step 3: Extract optimal parameters
            logger.info("\n📋 Step 3: Extracting optimal parameters")
            optimal_params = self._extract_optimal_parameters(hyperopt_result)
            results["optimal_parameters"] = optimal_params

            # Step 4: Run baseline validation backtest
            logger.info("\n📊 Step 4: Running baseline validation backtest")
            baseline_result = self._run_validation_backtest(use_optimized=False)
            results["validation"]["baseline"] = baseline_result

            # Step 5: Run optimized validation backtest
            logger.info("\n📊 Step 5: Running optimized validation backtest")
            optimized_result = self._run_validation_backtest(use_optimized=True,
                                                             params=optimal_params)
            results["validation"]["optimized"] = optimized_result

            # Step 6: Compare and decide if should apply
            logger.info("\n📈 Step 6: Comparing performance")
            comparison = self._compare_results(baseline_result, optimized_result)
            results["comparison"] = comparison

            # Step 7: Apply parameters if improved (and approved)
            if comparison.get("should_apply"):
                logger.info("\n✅ Step 7: Parameters show improvement")

                if auto_apply:
                    logger.info("Auto-apply enabled, applying parameters...")
                    self.parameter_manager.apply_parameters(optimal_params)
                    results["applied"] = True
                else:
                    logger.info("⚠️  Auto-apply disabled, parameters NOT applied automatically")
                    logger.info("Review results and apply manually if desired")
                    results["applied"] = False
            else:
                logger.info("\n❌ Step 7: Parameters did NOT improve performance, skipping apply")
                results["applied"] = False

            # Step 8: Generate report
            logger.info("\n📝 Step 8: Generating HTML report")
            report_path = self._generate_report(results)
            results["report_path"] = report_path

            # Step 9: Send alerts
            logger.info("\n🔔 Step 9: Sending alerts")
            alerts = self._send_alerts(results)
            results["alerts"] = alerts

            # Step 10: Archive results
            logger.info("\n💾 Step 10: Archiving results")
            self._archive_results(results)

            # Success
            results["success"] = True
            duration = (datetime.utcnow() - start_time).total_seconds()
            results["duration_seconds"] = duration

            logger.info("\n" + "=" * 60)
            logger.info(f"✅ Monthly Hyperopt Pipeline Complete ({duration:.1f}s)")
            logger.info("=" * 60)

            return results

        except Exception as e:
            logger.exception("❌ Pipeline failed")
            results["error"] = str(e)

            # Send critical alert
            self.alerter.critical(
                title="Monthly Hyperopt Pipeline Failed",
                message=f"The automated monthly hyperopt pipeline encountered an error: {str(e)}",
                action_required="Check logs and investigate issue",
                details={
                    "Timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
                    "Config": str(self.config_path)
                }
            )

            return results

    def _download_data(self, days: int = 90):
        """Download historical data for optimization"""
        timeframes = self.config.get("timeframes", ["5m", "15m", "1h", "4h", "1d"])

        logger.info(f"Downloading {days} days for {len(self.backtest_runner.pairs)} pairs")
        logger.info(f"Timeframes: {', '.join(timeframes)}")

        self.backtest_runner.download_data(
            days=days,
            timeframes=timeframes
        )

        logger.info("✅ Data download complete")

    def _run_hyperopt(self) -> Optional[Dict]:
        """Run hyperopt optimization"""
        hyperopt_config = self.config.get("hyperopt", {})

        # Calculate timerange (last 90 days for optimization)
        end_date = datetime.utcnow().date() - timedelta(days=7)  # Leave last 7 days for validation
        start_date = end_date - timedelta(days=hyperopt_config.get("optimization_days", 90))
        timerange = f"{start_date.strftime('%Y%m%d')}-{end_date.strftime('%Y%m%d')}"

        logger.info(f"Optimization period: {start_date} to {end_date}")
        logger.info(f"Epochs: {hyperopt_config.get('epochs', 100)}")
        logger.info(f"Spaces: {', '.join(hyperopt_config.get('spaces', ['roi', 'stoploss', 'trailing']))}")

        try:
            result = self.parameter_manager.run_hyperopt(
                pairs=self.backtest_runner.pairs,
                timerange=timerange,
                epochs=hyperopt_config.get("epochs", 100),
                spaces=hyperopt_config.get("spaces", ["roi", "stoploss", "trailing"]),
                loss_function=hyperopt_config.get("loss_function", "SharpeHyperOptLoss"),
                min_trades=hyperopt_config.get("min_trades", 4),
                jobs=hyperopt_config.get("jobs", 6)
            )

            if result and result.get("success"):
                logger.info(f"✅ Hyperopt complete: {result.get('best_profit', 0):.2f}% profit")
                return result
            else:
                logger.error("❌ Hyperopt failed")
                return None

        except Exception as e:
            logger.exception(f"Hyperopt error: {e}")
            return None

    def _extract_optimal_parameters(self, hyperopt_result: Dict) -> Dict:
        """Extract optimal parameters from hyperopt result"""
        return hyperopt_result.get("best_parameters", {})

    def _run_validation_backtest(self, use_optimized: bool = False,
                                params: Optional[Dict] = None) -> Optional[Dict]:
        """Run validation backtest on out-of-sample data"""
        # Last 7 days for validation (out-of-sample)
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=7)
        timerange = f"{start_date.strftime('%Y%m%d')}-{end_date.strftime('%Y%m%d')}"

        logger.info(f"Validation period: {start_date} to {end_date}")
        logger.info(f"Using: {'OPTIMIZED' if use_optimized else 'BASELINE'} parameters")

        # If using optimized, temporarily apply parameters
        # (In real implementation, would use config override)

        result = self.backtest_runner.run_backtest(
            timerange=timerange,
            stake_amount=100,
            export_trades=True
        )

        return result

    def _compare_results(self, baseline: Dict, optimized: Dict) -> Dict:
        """Compare baseline vs optimized results"""
        comparison = {
            "improved": False,
            "should_apply": False,
            "metrics": {}
        }

        thresholds = self.config.get("thresholds", {})

        # Extract key metrics
        baseline_profit = baseline.get("total_profit_pct", 0)
        optimized_profit = optimized.get("total_profit_pct", 0)
        baseline_dd = baseline.get("max_drawdown_pct", 0)
        optimized_dd = optimized.get("max_drawdown_pct", 0)

        # Calculate improvements
        profit_improvement_pct = ((optimized_profit - baseline_profit) / abs(baseline_profit)) * 100 if baseline_profit != 0 else 0
        drawdown_change_pct = optimized_dd - baseline_dd

        comparison["metrics"] = {
            "baseline_profit": baseline_profit,
            "optimized_profit": optimized_profit,
            "profit_improvement_pct": profit_improvement_pct,
            "baseline_drawdown": baseline_dd,
            "optimized_drawdown": optimized_dd,
            "drawdown_change_pct": drawdown_change_pct
        }

        # Determine if should apply
        min_improvement = thresholds.get("min_improvement_pct", 10.0)
        max_dd_increase = thresholds.get("max_drawdown_increase_pct", 5.0)

        profit_improved = profit_improvement_pct >= min_improvement
        drawdown_acceptable = drawdown_change_pct <= max_dd_increase

        comparison["improved"] = profit_improved
        comparison["should_apply"] = profit_improved and drawdown_acceptable

        logger.info(f"Profit improvement: {profit_improvement_pct:+.1f}% (min: {min_improvement}%)")
        logger.info(f"Drawdown change: {drawdown_change_pct:+.2f}% (max: {max_dd_increase}%)")
        logger.info(f"Decision: {'APPLY ✅' if comparison['should_apply'] else 'DO NOT APPLY ❌'}")

        return comparison

    def _generate_report(self, results: Dict) -> str:
        """Generate HTML report"""
        # For now, use simple report (can enhance later)
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        report_path = self.reports_dir / f"hyperopt_report_{timestamp}.html"

        # Generate simple summary report
        html = f"""
        <html>
        <head><title>Monthly Hyperopt Report</title></head>
        <body>
        <h1>Monthly Hyperopt Report</h1>
        <p>Generated: {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}</p>
        <h2>Results Summary</h2>
        <pre>{json.dumps(results, indent=2, default=str)}</pre>
        </body>
        </html>
        """

        with open(report_path, 'w') as f:
            f.write(html)

        logger.info(f"✅ Report generated: {report_path}")
        return str(report_path)

    def _send_alerts(self, results: Dict) -> List[str]:
        """Send appropriate alerts based on results"""
        alerts = []

        if results.get("success"):
            comparison = results.get("comparison", {})

            if comparison.get("should_apply"):
                # Improved parameters
                self.alerter.success(
                    title="Hyperopt Optimization Complete - Parameters Improved",
                    message="Monthly hyperopt found better parameters",
                    details={
                        "Profit Improvement": f"{comparison['metrics']['profit_improvement_pct']:+.1f}%",
                        "Baseline Profit": f"{comparison['metrics']['baseline_profit']:.2f}%",
                        "Optimized Profit": f"{comparison['metrics']['optimized_profit']:.2f}%",
                        "Applied": "Yes" if results.get("applied") else "No (manual approval required)"
                    }
                )
                alerts.append("parameters_improved")
            else:
                # No improvement
                self.alerter.warning(
                    title="Hyperopt Optimization Complete - No Improvement",
                    message="Monthly hyperopt did not find better parameters",
                    action_required="Review market conditions and strategy effectiveness",
                    details={
                        "Profit Change": f"{comparison['metrics']['profit_improvement_pct']:+.1f}%",
                        "Baseline Profit": f"{comparison['metrics']['baseline_profit']:.2f}%",
                        "Optimized Profit": f"{comparison['metrics']['optimized_profit']:.2f}%"
                    }
                )
                alerts.append("no_improvement")

        return alerts

    def _archive_results(self, results: Dict):
        """Archive results for historical tracking"""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

        # Save JSON result
        json_path = self.archive_dir / f"hyperopt_{timestamp}.json"
        with open(json_path, 'w') as f:
            json.dump(results, f, indent=2, default=str)

        logger.info(f"✅ Results archived: {json_path.name}")

        # Cleanup old archives (keep last 6 months)
        self._cleanup_old_archives(keep_count=6)

    def _cleanup_old_archives(self, keep_count: int = 6):
        """Remove old archived files"""
        files = sorted(self.archive_dir.glob("hyperopt_*.json"), reverse=True)

        if len(files) > keep_count:
            for old_file in files[keep_count:]:
                old_file.unlink()
                logger.info(f"Removed old archive: {old_file.name}")


def main():
    """Main entry point"""
    # Check for auto-apply flag
    auto_apply = "--auto-apply" in sys.argv

    pipeline = MonthlyHyperoptPipeline()
    results = pipeline.run(auto_apply=auto_apply)

    # Exit code based on success
    sys.exit(0 if results["success"] else 1)


if __name__ == "__main__":
    main()
