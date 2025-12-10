#!/usr/bin/env python3
"""
Weekly Backtest Pipeline

Automated weekly backtesting workflow:
1. Download fresh historical data (last 7 days)
2. Run backtest on configured pairs
3. Generate HTML report
4. Compare with previous week
5. Send alerts if performance degraded
6. Archive results

Run weekly via cron:
    0 2 * * 1 cd /path/to/automation && python3 pipelines/weekly_backtest.py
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
from core.report_generator import ReportGenerator
from core.alerter import Alerter, AlertLevel

# Logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("/home/amdb/Desktop/abswarmtraderbot/automation/reports/weekly_backtest.log"),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class WeeklyBacktestPipeline:
    """Orchestrates weekly backtesting workflow"""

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
            "backtest_days": 7,
            "thresholds": {
                "min_win_rate": 45.0,
                "min_profit_pct": -5.0,
                "max_drawdown_pct": 15.0
            },
            "notifications": {
                "telegram": {"enabled": False},
                "email": {"enabled": False}
            }
        }

    def run(self) -> Dict:
        """
        Execute weekly backtest pipeline

        Returns:
            Results dict with status and metrics
        """
        logger.info("=" * 60)
        logger.info("🚀 Starting Weekly Backtest Pipeline")
        logger.info("=" * 60)

        start_time = datetime.utcnow()
        results = {
            "success": False,
            "timestamp": start_time.isoformat(),
            "metrics": {},
            "alerts": []
        }

        try:
            # Step 1: Download fresh data
            logger.info("\n📥 Step 1: Downloading historical data")
            self._download_data()

            # Step 2: Run backtest
            logger.info("\n📊 Step 2: Running backtest")
            backtest_result = self._run_backtest()

            if not backtest_result:
                raise Exception("Backtest execution failed")

            results["metrics"] = backtest_result

            # Step 3: Generate report
            logger.info("\n📝 Step 3: Generating HTML report")
            report_path = self._generate_report(backtest_result)
            results["report_path"] = report_path

            # Step 4: Compare with previous week
            logger.info("\n📈 Step 4: Comparing with previous week")
            comparison = self._compare_with_previous(backtest_result)
            results["comparison"] = comparison

            # Step 5: Send alerts
            logger.info("\n🔔 Step 5: Sending alerts")
            alerts = self._send_alerts(backtest_result, comparison)
            results["alerts"] = alerts

            # Step 6: Archive results
            logger.info("\n💾 Step 6: Archiving results")
            self._archive_results(backtest_result, report_path)

            # Success
            results["success"] = True
            duration = (datetime.utcnow() - start_time).total_seconds()
            results["duration_seconds"] = duration

            logger.info("\n" + "=" * 60)
            logger.info(f"✅ Weekly Backtest Pipeline Complete ({duration:.1f}s)")
            logger.info("=" * 60)

            return results

        except Exception as e:
            logger.exception("❌ Pipeline failed")
            results["error"] = str(e)

            # Send critical alert
            self.alerter.critical(
                title="Weekly Backtest Pipeline Failed",
                message=f"The automated weekly backtest pipeline encountered an error: {str(e)}",
                action_required="Check logs and investigate issue",
                details={
                    "Timestamp": datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC"),
                    "Config": str(self.config_path)
                }
            )

            return results

    def _download_data(self):
        """Download fresh historical data"""
        days = self.config.get("backtest_days", 7)
        timeframes = self.config.get("timeframes", ["5m", "15m", "1h", "4h", "1d"])

        logger.info(f"Downloading {days} days for {len(self.backtest_runner.pairs)} pairs")
        logger.info(f"Timeframes: {', '.join(timeframes)}")

        self.backtest_runner.download_data(
            days=days,
            timeframes=timeframes
        )

        logger.info("✅ Data download complete")

    def _run_backtest(self) -> Optional[Dict]:
        """Run backtest and parse results"""
        # Calculate timerange (last 7 days)
        end_date = datetime.utcnow().date()
        start_date = end_date - timedelta(days=self.config.get("backtest_days", 7))

        timerange = f"{start_date.strftime('%Y%m%d')}-{end_date.strftime('%Y%m%d')}"

        logger.info(f"Backtesting period: {start_date} to {end_date}")

        # Run backtest
        return self.backtest_runner.run_backtest(
            timerange=timerange,
            stake_amount=100,  # Fixed for consistency
            export_trades=True
        )

    def _generate_report(self, backtest_result: Dict) -> str:
        """Generate HTML report"""
        report_path = self.report_generator.generate_backtest_report(
            backtest_result=backtest_result,
            title=f"Weekly Backtest - {datetime.utcnow().strftime('%Y-%m-%d')}"
        )

        logger.info(f"✅ Report generated: {report_path}")
        return report_path

    def _compare_with_previous(self, current_result: Dict) -> Dict:
        """Compare current results with previous week"""
        comparison = {
            "has_previous": False,
            "improved": False,
            "changes": {}
        }

        try:
            # Find most recent archived result
            archived_files = sorted(
                self.archive_dir.glob("backtest_*.json"),
                reverse=True
            )

            if not archived_files or len(archived_files) < 2:
                logger.info("No previous results for comparison")
                return comparison

            # Load previous result (second most recent, since most recent is current)
            with open(archived_files[1]) as f:
                previous_result = json.load(f)

            comparison["has_previous"] = True

            # Compare key metrics
            metrics_to_compare = [
                "total_profit_pct",
                "win_rate",
                "total_trades",
                "avg_profit_pct",
                "max_drawdown_pct"
            ]

            for metric in metrics_to_compare:
                current_val = current_result.get(metric, 0)
                previous_val = previous_result.get(metric, 0)

                if previous_val != 0:
                    change_pct = ((current_val - previous_val) / abs(previous_val)) * 100
                else:
                    change_pct = 0

                comparison["changes"][metric] = {
                    "current": current_val,
                    "previous": previous_val,
                    "change": current_val - previous_val,
                    "change_pct": change_pct
                }

            # Determine if improved (profit increased AND drawdown didn't worsen significantly)
            profit_improved = comparison["changes"]["total_profit_pct"]["change"] > 0
            drawdown_stable = comparison["changes"]["max_drawdown_pct"]["change"] <= 5.0

            comparison["improved"] = profit_improved and drawdown_stable

            logger.info(f"Comparison: {'Improved ✅' if comparison['improved'] else 'Degraded ⚠️'}")

        except Exception as e:
            logger.warning(f"Comparison failed: {e}")

        return comparison

    def _send_alerts(self, backtest_result: Dict, comparison: Dict) -> List[str]:
        """Send appropriate alerts based on results"""
        alerts = []
        thresholds = self.config.get("thresholds", {})

        # Always send success notification
        self.alerter.success(
            title="Weekly Backtest Complete",
            message=f"Completed backtest on {len(self.backtest_runner.pairs)} pairs",
            details={
                "Total Profit": f"{backtest_result.get('total_profit_pct', 0):.2f}%",
                "Win Rate": f"{backtest_result.get('win_rate', 0):.1f}%",
                "Total Trades": backtest_result.get('total_trades', 0),
                "Max Drawdown": f"{backtest_result.get('max_drawdown_pct', 0):.2f}%",
                "Report": backtest_result.get('report_path', 'N/A')
            }
        )
        alerts.append("success_notification")

        # Check performance thresholds
        win_rate = backtest_result.get("win_rate", 0)
        min_win_rate = thresholds.get("min_win_rate", 45.0)
        if win_rate < min_win_rate:
            self.alerter.warning(
                title="Low Win Rate Detected",
                message=f"Win rate ({win_rate:.1f}%) is below threshold ({min_win_rate}%)",
                action_required="Review strategy parameters and market conditions",
                details={
                    "Current Win Rate": f"{win_rate:.1f}%",
                    "Threshold": f"{min_win_rate}%",
                    "Losing Trades": backtest_result.get('losing_trades', 0),
                    "Total Trades": backtest_result.get('total_trades', 0)
                }
            )
            alerts.append("low_win_rate")

        total_profit = backtest_result.get("total_profit_pct", 0)
        min_profit = thresholds.get("min_profit_pct", -5.0)
        if total_profit < min_profit:
            self.alerter.error(
                title="Negative Profit Detected",
                message=f"Total profit ({total_profit:.2f}%) below threshold ({min_profit}%)",
                details={
                    "Total Profit": f"{total_profit:.2f}%",
                    "Threshold": f"{min_profit}%",
                    "Losing Trades": backtest_result.get('losing_trades', 0),
                    "Avg Loss": f"{backtest_result.get('avg_loss_pct', 0):.2f}%"
                }
            )
            alerts.append("negative_profit")

        max_drawdown = backtest_result.get("max_drawdown_pct", 0)
        max_dd_threshold = thresholds.get("max_drawdown_pct", 15.0)
        if max_drawdown > max_dd_threshold:
            self.alerter.warning(
                title="High Drawdown Detected",
                message=f"Max drawdown ({max_drawdown:.2f}%) exceeds threshold ({max_dd_threshold}%)",
                action_required="Consider reducing position sizes or adjusting stop loss",
                details={
                    "Max Drawdown": f"{max_drawdown:.2f}%",
                    "Threshold": f"{max_dd_threshold}%",
                    "Risk Management": "Review position sizing"
                }
            )
            alerts.append("high_drawdown")

        # Week-over-week comparison
        if comparison.get("has_previous"):
            if not comparison.get("improved"):
                changes = comparison["changes"]
                profit_change = changes.get("total_profit_pct", {}).get("change", 0)

                self.alerter.warning(
                    title="Performance Degradation",
                    message="Performance worse than previous week",
                    action_required="Review strategy effectiveness",
                    details={
                        "Profit Change": f"{profit_change:+.2f}%",
                        "Win Rate Change": f"{changes.get('win_rate', {}).get('change', 0):+.1f}%",
                        "Drawdown Change": f"{changes.get('max_drawdown_pct', {}).get('change', 0):+.2f}%"
                    }
                )
                alerts.append("performance_degraded")

        return alerts

    def _archive_results(self, backtest_result: Dict, report_path: str):
        """Archive results for historical tracking"""
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")

        # Save JSON result
        json_path = self.archive_dir / f"backtest_{timestamp}.json"
        with open(json_path, 'w') as f:
            json.dump(backtest_result, f, indent=2, default=str)

        # Copy HTML report
        import shutil
        html_archive_path = self.archive_dir / f"report_{timestamp}.html"
        shutil.copy2(report_path, html_archive_path)

        logger.info(f"✅ Results archived: {json_path.name}, {html_archive_path.name}")

        # Cleanup old archives (keep last 12 weeks = 3 months)
        self._cleanup_old_archives(keep_count=12)

    def _cleanup_old_archives(self, keep_count: int = 12):
        """Remove old archived files, keeping only most recent"""
        for pattern in ["backtest_*.json", "report_*.html"]:
            files = sorted(self.archive_dir.glob(pattern), reverse=True)

            if len(files) > keep_count:
                for old_file in files[keep_count:]:
                    old_file.unlink()
                    logger.info(f"Removed old archive: {old_file.name}")


def main():
    """Main entry point"""
    pipeline = WeeklyBacktestPipeline()
    results = pipeline.run()

    # Exit code based on success
    sys.exit(0 if results["success"] else 1)


if __name__ == "__main__":
    main()
