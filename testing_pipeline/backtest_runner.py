"""
Automated Backtest Runner
Executes Freqtrade backtests and stores results
"""

import logging
import subprocess
import json
import shutil
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import tempfile

from .config import (
    BACKTEST_CONFIG, FREQTRADE_BINARY, USER_DATA_DIR,
    STRATEGIES_DIR, STRATEGY_TIMEFRAME_MAP, BASE_DIR
)
from .database import db

logger = logging.getLogger('testing_pipeline.backtest_runner')


class BacktestRunner:
    """
    Manages automated backtest execution for all strategies
    """

    def __init__(self):
        """Initialize backtest runner"""
        self.user_data_dir = USER_DATA_DIR
        self.strategies_dir = STRATEGIES_DIR
        self.backtest_results_dir = USER_DATA_DIR / "backtest_results"
        self.backtest_results_dir.mkdir(parents=True, exist_ok=True)

        # Connect to database
        db.connect()

        logger.info("BacktestRunner initialized")

    def create_backtest_config(self, strategy_name: str, pair: str, timeframe: str) -> Path:
        """
        Create temporary config file for backtest

        Args:
            strategy_name: Strategy to test
            pair: Trading pair
            timeframe: Timeframe

        Returns:
            Path to config file
        """
        config = {
            "max_open_trades": BACKTEST_CONFIG['max_open_trades'],
            "stake_currency": BACKTEST_CONFIG['stake_currency'],
            "stake_amount": BACKTEST_CONFIG['stake_amount'],
            "dry_run_wallet": BACKTEST_CONFIG['dry_run_wallet'],
            "tradable_balance_ratio": 1.0,
            "fiat_display_currency": "USD",
            "timeframe": timeframe,
            "dry_run": True,
            "cancel_open_orders_on_exit": False,
            "trading_mode": "spot",
            "margin_mode": "",
            "unfilledtimeout": {
                "entry": 10,
                "exit": 10,
                "exit_timeout_count": 0,
                "unit": "minutes"
            },
            "entry_pricing": {
                "price_side": "same",
                "use_order_book": True,
                "order_book_top": 1,
                "price_last_balance": 0.0,
                "check_depth_of_market": {
                    "enabled": False,
                    "bids_to_ask_delta": 1
                }
            },
            "exit_pricing": {
                "price_side": "same",
                "use_order_book": True,
                "order_book_top": 1
            },
            "exchange": {
                "name": "binance",
                "key": "",
                "secret": "",
                "ccxt_config": {},
                "ccxt_async_config": {},
                "pair_whitelist": [pair],
                "pair_blacklist": []
            },
            "pairlists": [
                {"method": "StaticPairList"}
            ],
            "edge": {
                "enabled": False
            },
            "telegram": {
                "enabled": False
            },
            "api_server": {
                "enabled": False
            },
            "bot_name": f"backtest_{strategy_name}",
            "initial_state": "running",
            "force_entry_enable": False,
            "internals": {
                "process_throttle_secs": 5
            }
        }

        # Save to temp file
        config_path = self.backtest_results_dir / f"config_{strategy_name}_{pair.replace('/', '_')}_{timeframe}.json"
        with open(config_path, 'w') as f:
            json.dump(config, f, indent=2)

        return config_path

    def run_backtest(
        self,
        strategy_id: int,
        strategy_name: str,
        pair: str,
        timeframe: str,
        start_date: str = None,
        end_date: str = None
    ) -> Optional[Dict]:
        """
        Run single backtest

        Args:
            strategy_id: Strategy database ID
            strategy_name: Strategy name
            pair: Trading pair
            timeframe: Timeframe
            start_date: Start date (YYYYMMDD)
            end_date: End date (YYYYMMDD)

        Returns:
            Backtest results dict or None if failed
        """
        logger.info(f"Running backtest: {strategy_name} on {pair} {timeframe}")

        try:
            # Create config
            config_path = self.create_backtest_config(strategy_name, pair, timeframe)

            # Build command
            cmd = [
                FREQTRADE_BINARY,
                "backtesting",
                "--config", str(config_path),
                "--strategy", strategy_name,
                "--strategy-path", str(self.strategies_dir),
                "--datadir", str(USER_DATA_DIR / "data" / "binance"),
                "--timeframe", timeframe,
                "--timerange", f"{start_date or ''}-{end_date or ''}",
                "--export", "trades",
                "--export-filename", f"{self.backtest_results_dir}/backtest-result-{strategy_name}-{pair.replace('/', '_')}-{timeframe}.json"
            ]

            # Run backtest
            logger.debug(f"Running command: {' '.join(cmd)}")

            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=BACKTEST_CONFIG['timeout_minutes'] * 60,
                cwd=BASE_DIR
            )

            if result.returncode != 0:
                logger.error(f"Backtest failed for {strategy_name}: {result.stderr}")
                return None

            # Parse results
            backtest_data = self._parse_backtest_output(result.stdout, strategy_name, pair, timeframe)

            if not backtest_data:
                logger.warning(f"No results parsed for {strategy_name} {pair} {timeframe}")
                return None

            # Add strategy_id and metadata
            backtest_data['strategy_id'] = strategy_id
            backtest_data['pair'] = pair
            backtest_data['timeframe'] = timeframe

            # Store in database
            result_id = db.insert_backtest_result(backtest_data)
            backtest_data['id'] = result_id

            logger.info(f"Backtest completed: {strategy_name} on {pair} {timeframe} - "
                       f"Profit: {backtest_data.get('total_profit_pct', 0):.2f}%, "
                       f"Trades: {backtest_data.get('total_trades', 0)}")

            # Cleanup config
            config_path.unlink(missing_ok=True)

            return backtest_data

        except subprocess.TimeoutExpired:
            logger.error(f"Backtest timeout for {strategy_name} {pair} {timeframe}")
            return None
        except Exception as e:
            logger.error(f"Backtest error for {strategy_name} {pair} {timeframe}: {e}")
            return None

    def _parse_backtest_output(self, output: str, strategy_name: str, pair: str, timeframe: str) -> Optional[Dict]:
        """
        Parse Freqtrade backtest output

        Args:
            output: Command output
            strategy_name: Strategy name
            pair: Trading pair
            timeframe: Timeframe

        Returns:
            Parsed results dict
        """
        try:
            # Look for results table in output
            lines = output.split('\n')

            # Find the results section
            results = {}
            in_results = False

            for line in lines:
                # Parse summary statistics
                if 'Total/Daily Avg' in line:
                    in_results = True

                if in_results:
                    # Parse profit
                    if 'Abs profit' in line and 'USDT' in line:
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if 'USDT' in part and i > 0:
                                results['total_profit_abs'] = float(parts[i-1])

                    if 'Total profit %' in line or 'Tot Profit %' in line:
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if '%' in part:
                                results['total_profit_pct'] = float(part.replace('%', ''))

                    # Parse trades
                    if 'Total trades' in line:
                        parts = line.split(':')
                        if len(parts) > 1:
                            results['total_trades'] = int(parts[1].strip().split()[0])

                    if 'Wins' in line or 'winning trades' in line:
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if part.isdigit():
                                results['winning_trades'] = int(part)
                                break

                    if 'Losses' in line or 'losing trades' in line:
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if part.isdigit():
                                results['losing_trades'] = int(part)
                                break

                    # Parse win rate
                    if 'Win %' in line or 'Winrate' in line:
                        parts = line.split()
                        for part in parts:
                            if '%' in part:
                                results['win_rate'] = float(part.replace('%', '')) / 100.0

                    # Parse drawdown
                    if 'Max Drawdown' in line or 'Drawdown' in line:
                        parts = line.split()
                        for i, part in enumerate(parts):
                            if '%' in part:
                                results['max_drawdown_pct'] = abs(float(part.replace('%', ''))) / 100.0

                    # Parse Sharpe ratio
                    if 'Sharpe' in line:
                        parts = line.split(':')
                        if len(parts) > 1:
                            try:
                                results['sharpe_ratio'] = float(parts[1].strip().split()[0])
                            except:
                                pass

                    # Parse average profit
                    if 'Avg profit' in line or 'Avg. profit' in line:
                        parts = line.split()
                        for part in parts:
                            if '%' in part:
                                results['avg_profit_pct'] = float(part.replace('%', ''))

            # Try to load exported JSON for detailed results
            export_file = self.backtest_results_dir / f"backtest-result-{strategy_name}-{pair.replace('/', '_')}-{timeframe}.json"
            if export_file.exists():
                with open(export_file, 'r') as f:
                    raw_results = json.load(f)

                # Extract additional metrics from JSON
                if 'strategy' in raw_results and strategy_name in raw_results['strategy']:
                    strategy_results = raw_results['strategy'][strategy_name]

                    results.update({
                        'total_trades': strategy_results.get('total_trades', results.get('total_trades', 0)),
                        'total_profit_pct': strategy_results.get('profit_total', results.get('total_profit_pct', 0)),
                        'total_profit_abs': strategy_results.get('profit_total_abs', results.get('total_profit_abs', 0)),
                        'winning_trades': strategy_results.get('wins', results.get('winning_trades', 0)),
                        'losing_trades': strategy_results.get('losses', results.get('losing_trades', 0)),
                        'win_rate': strategy_results.get('winrate', results.get('win_rate', 0)),
                        'avg_profit_pct': strategy_results.get('profit_mean', results.get('avg_profit_pct', 0)),
                        'max_drawdown_pct': abs(strategy_results.get('max_drawdown', results.get('max_drawdown_pct', 0))),
                        'sharpe_ratio': strategy_results.get('sharpe', results.get('sharpe_ratio')),
                        'sortino_ratio': strategy_results.get('sortino'),
                        'calmar_ratio': strategy_results.get('calmar'),
                        'profit_factor': strategy_results.get('profit_factor'),
                        'expectancy': strategy_results.get('expectancy'),
                    })

                    results['raw_results'] = raw_results

            # Calculate derived metrics
            if results.get('winning_trades') and results.get('losing_trades'):
                total = results['winning_trades'] + results['losing_trades']
                results['win_rate'] = results['winning_trades'] / total if total > 0 else 0

            # Set defaults for missing values
            results.setdefault('total_trades', 0)
            results.setdefault('winning_trades', 0)
            results.setdefault('losing_trades', 0)
            results.setdefault('win_rate', 0.0)
            results.setdefault('total_profit_pct', 0.0)
            results.setdefault('total_profit_abs', 0.0)
            results.setdefault('avg_profit_pct', 0.0)
            results.setdefault('avg_win_pct', 0.0)
            results.setdefault('avg_loss_pct', 0.0)
            results.setdefault('max_drawdown_pct', 0.0)
            results.setdefault('max_drawdown_abs', 0.0)
            results.setdefault('max_drawdown_duration_days', 0)
            results.setdefault('avg_trade_duration_minutes', 0)
            results.setdefault('market_exposure_pct', 0.0)
            results.setdefault('best_trade_pct', 0.0)
            results.setdefault('worst_trade_pct', 0.0)
            results.setdefault('sharpe_ratio', None)
            results.setdefault('sortino_ratio', None)
            results.setdefault('calmar_ratio', None)
            results.setdefault('profit_factor', None)
            results.setdefault('expectancy', None)

            # Add dates
            results['start_date'] = datetime.utcnow() - timedelta(days=90)
            results['end_date'] = datetime.utcnow()

            # Add backtest config
            results['backtest_config'] = {
                'stake_amount': BACKTEST_CONFIG['stake_amount'],
                'max_open_trades': BACKTEST_CONFIG['max_open_trades'],
                'fee': BACKTEST_CONFIG['fee']
            }

            if results.get('total_trades', 0) == 0:
                logger.warning(f"No trades found in backtest results for {strategy_name}")
                return None

            return results

        except Exception as e:
            logger.error(f"Failed to parse backtest output: {e}")
            return None

    def run_strategy_backtests(
        self,
        strategy_id: int,
        strategy_name: str,
        pairs: List[str] = None,
        timeframes: List[str] = None
    ) -> List[Dict]:
        """
        Run backtests for a strategy across multiple pairs/timeframes

        Args:
            strategy_id: Strategy database ID
            strategy_name: Strategy name
            pairs: List of pairs (default: from config)
            timeframes: List of timeframes (default: from config)

        Returns:
            List of backtest results
        """
        from .config import DATA_CONFIG

        pairs = pairs or DATA_CONFIG['pairs']

        # Get strategy-specific timeframe if available
        if strategy_name in STRATEGY_TIMEFRAME_MAP:
            timeframes = [STRATEGY_TIMEFRAME_MAP[strategy_name]]
        else:
            timeframes = timeframes or DATA_CONFIG['timeframes']

        results = []
        total = len(pairs) * len(timeframes)
        current = 0

        for pair in pairs:
            for timeframe in timeframes:
                current += 1
                logger.info(f"Backtesting {strategy_name} ({current}/{total}): {pair} {timeframe}")

                result = self.run_backtest(strategy_id, strategy_name, pair, timeframe)
                if result:
                    results.append(result)

        logger.info(f"Completed {len(results)}/{total} backtests for {strategy_name}")
        return results

    def run_all_backtests(self, parallel: bool = True, max_workers: int = None) -> Dict:
        """
        Run backtests for all strategies

        Args:
            parallel: Run backtests in parallel
            max_workers: Number of parallel workers

        Returns:
            Dict with results summary
        """
        # Get all strategies
        strategies = db.get_all_strategies(status='discovered')

        if not strategies:
            logger.warning("No strategies found to backtest")
            return {'success': [], 'failed': [], 'total': 0}

        max_workers = max_workers or BACKTEST_CONFIG['parallel_workers']

        summary = {
            'success': [],
            'failed': [],
            'total': 0,
            'results': []
        }

        if parallel and max_workers > 1:
            logger.info(f"Running backtests in parallel with {max_workers} workers")

            with ThreadPoolExecutor(max_workers=max_workers) as executor:
                futures = {}

                for strategy in strategies:
                    future = executor.submit(
                        self.run_strategy_backtests,
                        strategy['id'],
                        strategy['name']
                    )
                    futures[future] = strategy['name']

                for future in as_completed(futures):
                    strategy_name = futures[future]
                    try:
                        results = future.result()
                        summary['success'].append(strategy_name)
                        summary['results'].extend(results)
                        summary['total'] += len(results)
                    except Exception as e:
                        logger.error(f"Failed to backtest {strategy_name}: {e}")
                        summary['failed'].append(strategy_name)
        else:
            logger.info("Running backtests sequentially")

            for strategy in strategies:
                try:
                    results = self.run_strategy_backtests(strategy['id'], strategy['name'])
                    summary['success'].append(strategy['name'])
                    summary['results'].extend(results)
                    summary['total'] += len(results)
                except Exception as e:
                    logger.error(f"Failed to backtest {strategy['name']}: {e}")
                    summary['failed'].append(strategy['name'])

        logger.info(f"Backtesting complete: {len(summary['success'])} strategies, "
                   f"{summary['total']} total backtests, {len(summary['failed'])} failed")

        return summary


def main():
    """Test backtest runner"""
    import logging
    logging.basicConfig(level=logging.INFO)

    runner = BacktestRunner()

    # Get first strategy
    strategies = db.get_all_strategies()
    if strategies:
        strategy = strategies[0]
        print(f"Testing backtest for: {strategy['name']}")

        results = runner.run_strategy_backtests(
            strategy['id'],
            strategy['name'],
            pairs=['BTC/USDT'],
            timeframes=['5m']
        )

        print(f"\nResults: {len(results)} backtests completed")
        for result in results:
            print(f"  {result['pair']} {result['timeframe']}: "
                  f"{result['total_profit_pct']:.2f}% profit, "
                  f"{result['total_trades']} trades")


if __name__ == '__main__':
    main()
