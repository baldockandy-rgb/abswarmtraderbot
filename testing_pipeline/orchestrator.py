"""
Testing Pipeline Orchestrator
Coordinates the entire testing workflow
"""

import logging
from typing import Dict
from datetime import datetime
import time

from .config import ORCHESTRATOR_CONFIG
from .database import db
from .data_downloader import DataDownloader
from .backtest_runner import BacktestRunner
from .performance_analyzer import PerformanceAnalyzer
from .regime_detector import RegimeDetector
from .strategy_ranker import StrategyRanker

logger = logging.getLogger('testing_pipeline.orchestrator')


class TestingOrchestrator:
    """
    Orchestrates the complete testing pipeline
    """

    def __init__(self):
        """Initialize orchestrator"""
        self.config = ORCHESTRATOR_CONFIG
        self.run_id = None

        # Initialize components
        self.data_downloader = DataDownloader()
        self.backtest_runner = BacktestRunner()
        self.performance_analyzer = PerformanceAnalyzer()
        self.regime_detector = RegimeDetector()
        self.strategy_ranker = StrategyRanker()

        logger.info("TestingOrchestrator initialized")

    def run_full_pipeline(self) -> Dict:
        """
        Run the complete testing pipeline

        Returns:
            Dict with pipeline results
        """
        logger.info("=" * 80)
        logger.info("Starting Full Testing Pipeline")
        logger.info("=" * 80)

        start_time = datetime.utcnow()

        # Start pipeline run tracking
        self.run_id = db.start_pipeline_run('full')

        results = {
            'run_id': self.run_id,
            'start_time': start_time,
            'steps_completed': [],
            'steps_failed': [],
            'data_downloaded': False,
            'backtests_completed': 0,
            'regimes_analyzed': 0,
            'strategies_ranked': 0,
            'errors': []
        }

        # Execute pipeline steps
        steps = self.config['steps']
        critical_steps = self.config['critical_steps']

        for step_name in steps:
            try:
                logger.info(f"\n{'=' * 60}")
                logger.info(f"Step: {step_name}")
                logger.info(f"{'=' * 60}")

                step_result = self._run_step(step_name)

                if step_result.get('success', False):
                    results['steps_completed'].append(step_name)
                    self._update_results(results, step_name, step_result)

                    db.update_pipeline_run(
                        self.run_id,
                        progress={
                            'current_step': step_name,
                            'completed_steps': results['steps_completed']
                        }
                    )
                else:
                    results['steps_failed'].append(step_name)
                    error_msg = step_result.get('error', 'Unknown error')
                    results['errors'].append(f"{step_name}: {error_msg}")

                    logger.error(f"Step {step_name} failed: {error_msg}")

                    # If critical step failed and continue_on_failure is False, stop
                    if step_name in critical_steps and not self.config['continue_on_failure']:
                        logger.error(f"Critical step {step_name} failed, stopping pipeline")
                        break

            except Exception as e:
                logger.error(f"Exception in step {step_name}: {e}", exc_info=True)
                results['steps_failed'].append(step_name)
                results['errors'].append(f"{step_name}: {str(e)}")

                if step_name in critical_steps and not self.config['continue_on_failure']:
                    break

        # Calculate duration
        end_time = datetime.utcnow()
        results['end_time'] = end_time
        results['duration_seconds'] = (end_time - start_time).total_seconds()

        # Determine final status
        if len(results['steps_failed']) == 0:
            results['status'] = 'completed'
        elif len(results['steps_completed']) > 0:
            results['status'] = 'partial'
        else:
            results['status'] = 'failed'

        # Update database
        db.update_pipeline_run(
            self.run_id,
            status=results['status'],
            progress=results
        )

        logger.info(f"\n{'=' * 80}")
        logger.info(f"Pipeline {results['status'].upper()}")
        logger.info(f"Duration: {results['duration_seconds']:.0f} seconds")
        logger.info(f"Completed: {len(results['steps_completed'])}/{len(steps)} steps")
        logger.info(f"{'=' * 80}\n")

        return results

    def _run_step(self, step_name: str) -> Dict:
        """
        Run a single pipeline step

        Args:
            step_name: Name of step to run

        Returns:
            Step result dict
        """
        max_retries = self.config['max_retries']
        retry_delay = self.config['retry_delay_seconds']

        for attempt in range(max_retries):
            try:
                if step_name == 'download_data':
                    return self._step_download_data()
                elif step_name == 'run_backtests':
                    return self._step_run_backtests()
                elif step_name == 'analyze_performance':
                    return self._step_analyze_performance()
                elif step_name == 'detect_regimes':
                    return self._step_detect_regimes()
                elif step_name == 'calculate_regime_performance':
                    return self._step_calculate_regime_performance()
                elif step_name == 'run_hyperopt':
                    return self._step_run_hyperopt()
                elif step_name == 'update_rankings':
                    return self._step_update_rankings()
                elif step_name == 'generate_report':
                    return self._step_generate_report()
                elif step_name == 'send_notification':
                    return self._step_send_notification()
                else:
                    return {'success': False, 'error': f'Unknown step: {step_name}'}

            except Exception as e:
                logger.warning(f"Step {step_name} attempt {attempt+1} failed: {e}")

                if attempt < max_retries - 1:
                    logger.info(f"Retrying in {retry_delay} seconds...")
                    time.sleep(retry_delay)
                else:
                    return {'success': False, 'error': str(e)}

        return {'success': False, 'error': 'Max retries exceeded'}

    def _step_download_data(self) -> Dict:
        """Download historical data"""
        logger.info("Downloading/updating historical data...")

        results = self.data_downloader.download_all_configured_data(update_only=True)

        return {
            'success': len(results['failed']) == 0,
            'data': results,
            'updated': len(results['updated']),
            'failed': len(results['failed'])
        }

    def _step_run_backtests(self) -> Dict:
        """Run backtests for all strategies"""
        logger.info("Running backtests for all strategies...")

        summary = self.backtest_runner.run_all_backtests(
            parallel=True,
            max_workers=4
        )

        return {
            'success': len(summary['success']) > 0,
            'data': summary,
            'backtests_completed': summary['total'],
            'strategies_tested': len(summary['success'])
        }

    def _step_analyze_performance(self) -> Dict:
        """Analyze performance of all backtests"""
        logger.info("Analyzing backtest performance...")

        # This step is mostly done during backtest storage
        # Just return success
        return {
            'success': True,
            'message': 'Performance metrics calculated during backtest storage'
        }

    def _step_detect_regimes(self) -> Dict:
        """Detect current market regimes"""
        logger.info("Detecting current market regimes...")

        from .config import DATA_CONFIG

        regimes_detected = []
        pairs = DATA_CONFIG.get('pairs', [])

        for pair in pairs:
            try:
                regime_info = self.regime_detector.get_current_regime(pair, '1h')
                regimes_detected.append(regime_info)
                logger.info(f"{pair}: {regime_info['regime']}")
            except Exception as e:
                logger.warning(f"Failed to detect regime for {pair}: {e}")

        return {
            'success': len(regimes_detected) > 0,
            'data': regimes_detected,
            'regimes_detected': len(regimes_detected)
        }

    def _step_calculate_regime_performance(self) -> Dict:
        """Calculate regime-specific performance for all strategies"""
        logger.info("Calculating regime-specific performance...")

        strategies = db.get_all_strategies()
        performance_calculated = 0

        for strategy in strategies:
            try:
                self.regime_detector.calculate_regime_performance(strategy['id'])
                performance_calculated += 1
            except Exception as e:
                logger.warning(f"Failed to calculate regime performance for {strategy['name']}: {e}")

        return {
            'success': performance_calculated > 0,
            'strategies_analyzed': performance_calculated
        }

    def _step_run_hyperopt(self) -> Dict:
        """Run hyperparameter optimization for top strategies"""
        logger.info("Running hyperparameter optimization...")

        # Hyperopt is resource-intensive, so we skip it in the basic implementation
        # It would be implemented similarly to backtests
        logger.info("Hyperopt skipped in basic implementation (Phase 2.5 feature)")

        return {
            'success': True,
            'message': 'Hyperopt skipped - Phase 2.5 feature',
            'strategies_optimized': 0
        }

    def _step_update_rankings(self) -> Dict:
        """Update strategy rankings"""
        logger.info("Updating strategy rankings...")

        count = self.strategy_ranker.update_rankings()

        return {
            'success': count > 0,
            'strategies_ranked': count
        }

    def _step_generate_report(self) -> Dict:
        """Generate summary report"""
        logger.info("Generating summary report...")

        report = self.strategy_ranker.generate_ranking_report(limit=10)

        # Save report to file
        from .config import BASE_DIR
        report_file = BASE_DIR / 'logs' / f'testing_report_{datetime.utcnow().strftime("%Y%m%d_%H%M%S")}.txt'

        try:
            report_file.parent.mkdir(parents=True, exist_ok=True)
            with open(report_file, 'w') as f:
                f.write(report)

            logger.info(f"Report saved to {report_file}")

            return {
                'success': True,
                'report_file': str(report_file),
                'report_preview': report[:500]
            }

        except Exception as e:
            logger.error(f"Failed to save report: {e}")
            return {
                'success': False,
                'error': str(e)
            }

    def _step_send_notification(self) -> Dict:
        """Send completion notification"""
        logger.info("Sending notification...")

        # Import here to avoid circular dependency
        try:
            from strategy_manager.notifications import TelegramNotifier

            notifier = TelegramNotifier()

            if notifier.enabled:
                top_strategies = self.strategy_ranker.get_top_strategies(limit=5)

                message = f"""
🤖 *Testing Pipeline Complete*

✅ *Status:* Completed
📊 *Strategies Ranked:* {len(top_strategies)}

*Top 3 Strategies:*
"""
                for i, strategy in enumerate(top_strategies[:3], 1):
                    message += f"\n{i}. {strategy['name']} (Score: {strategy['composite_score']:.1f})"

                message += f"\n\n📅 {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}"

                notifier.send_message(message)

                return {
                    'success': True,
                    'notification_sent': True
                }
            else:
                logger.info("Telegram notifications disabled")
                return {
                    'success': True,
                    'notification_sent': False,
                    'message': 'Notifications disabled'
                }

        except Exception as e:
            logger.warning(f"Failed to send notification: {e}")
            return {
                'success': True,  # Don't fail pipeline for notification failure
                'notification_sent': False,
                'error': str(e)
            }

    def _update_results(self, results: Dict, step_name: str, step_result: Dict):
        """Update results dict with step data"""
        if step_name == 'download_data':
            results['data_downloaded'] = step_result.get('success', False)

        elif step_name == 'run_backtests':
            results['backtests_completed'] = step_result.get('backtests_completed', 0)

        elif step_name == 'detect_regimes' or step_name == 'calculate_regime_performance':
            results['regimes_analyzed'] += step_result.get('strategies_analyzed', 0)

        elif step_name == 'update_rankings':
            results['strategies_ranked'] = step_result.get('strategies_ranked', 0)


def main():
    """Run testing pipeline"""
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    )

    orchestrator = TestingOrchestrator()

    results = orchestrator.run_full_pipeline()

    print("\n" + "=" * 80)
    print("PIPELINE RESULTS")
    print("=" * 80)
    print(f"Status: {results['status']}")
    print(f"Duration: {results['duration_seconds']:.0f} seconds")
    print(f"Backtests: {results['backtests_completed']}")
    print(f"Strategies Ranked: {results['strategies_ranked']}")
    print(f"Steps Completed: {len(results['steps_completed'])}")
    print(f"Steps Failed: {len(results['steps_failed'])}")

    if results['errors']:
        print("\nErrors:")
        for error in results['errors']:
            print(f"  - {error}")

    print("=" * 80)


if __name__ == '__main__':
    main()
