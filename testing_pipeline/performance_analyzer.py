"""
Performance Analysis System
Calculates advanced metrics and performance statistics
"""

import logging
import numpy as np
import pandas as pd
from typing import Dict, List, Optional
from datetime import datetime

from .database import db
from .config import PERFORMANCE_THRESHOLDS

logger = logging.getLogger('testing_pipeline.performance_analyzer')


class PerformanceAnalyzer:
    """
    Analyzes backtest results and calculates performance metrics
    """

    def __init__(self):
        """Initialize performance analyzer"""
        db.connect()
        logger.info("PerformanceAnalyzer initialized")

    def calculate_sharpe_ratio(self, returns: List[float], risk_free_rate: float = 0.0) -> Optional[float]:
        """
        Calculate Sharpe ratio

        Args:
            returns: List of returns
            risk_free_rate: Risk-free rate (default: 0)

        Returns:
            Sharpe ratio or None
        """
        if not returns or len(returns) < 2:
            return None

        returns_array = np.array(returns)
        excess_returns = returns_array - risk_free_rate

        if np.std(excess_returns) == 0:
            return None

        sharpe = np.mean(excess_returns) / np.std(excess_returns)

        # Annualize (assuming daily returns)
        sharpe_annual = sharpe * np.sqrt(252)

        return sharpe_annual

    def calculate_sortino_ratio(
        self,
        returns: List[float],
        target_return: float = 0.0
    ) -> Optional[float]:
        """
        Calculate Sortino ratio (downside deviation)

        Args:
            returns: List of returns
            target_return: Target return (default: 0)

        Returns:
            Sortino ratio or None
        """
        if not returns or len(returns) < 2:
            return None

        returns_array = np.array(returns)
        excess_returns = returns_array - target_return

        # Downside deviation (only negative returns)
        downside_returns = excess_returns[excess_returns < 0]

        if len(downside_returns) == 0 or np.std(downside_returns) == 0:
            return None

        sortino = np.mean(excess_returns) / np.std(downside_returns)

        # Annualize
        sortino_annual = sortino * np.sqrt(252)

        return sortino_annual

    def calculate_calmar_ratio(
        self,
        total_return: float,
        max_drawdown: float,
        periods: int = 252
    ) -> Optional[float]:
        """
        Calculate Calmar ratio (return / max drawdown)

        Args:
            total_return: Total return percentage
            max_drawdown: Maximum drawdown percentage (positive)
            periods: Number of periods (default: 252 for annual)

        Returns:
            Calmar ratio or None
        """
        if max_drawdown == 0:
            return None

        annualized_return = total_return * (periods / max(periods, 1))
        calmar = annualized_return / max_drawdown

        return calmar

    def calculate_profit_factor(
        self,
        winning_trades_profit: float,
        losing_trades_loss: float
    ) -> Optional[float]:
        """
        Calculate profit factor (gross profit / gross loss)

        Args:
            winning_trades_profit: Total profit from winning trades
            losing_trades_loss: Total loss from losing trades (absolute)

        Returns:
            Profit factor or None
        """
        if losing_trades_loss == 0:
            return None

        profit_factor = winning_trades_profit / abs(losing_trades_loss)
        return profit_factor

    def calculate_expectancy(
        self,
        win_rate: float,
        avg_win: float,
        avg_loss: float
    ) -> float:
        """
        Calculate expectancy per trade

        Args:
            win_rate: Win rate (0-1)
            avg_win: Average winning trade
            avg_loss: Average losing trade (positive)

        Returns:
            Expectancy
        """
        expectancy = (win_rate * avg_win) - ((1 - win_rate) * abs(avg_loss))
        return expectancy

    def analyze_backtest_result(self, result_id: int) -> Dict:
        """
        Perform comprehensive analysis on backtest result

        Args:
            result_id: Backtest result ID

        Returns:
            Analysis dict with metrics
        """
        # Get backtest result
        results = db.get_backtest_results()
        result = next((r for r in results if r['id'] == result_id), None)

        if not result:
            logger.error(f"Backtest result {result_id} not found")
            return {}

        analysis = {
            'result_id': result_id,
            'strategy_id': result['strategy_id'],
            'pair': result['pair'],
            'timeframe': result['timeframe'],
            'analyzed_at': datetime.utcnow()
        }

        # Basic metrics
        analysis['total_trades'] = result.get('total_trades', 0)
        analysis['win_rate'] = result.get('win_rate', 0.0)
        analysis['total_profit_pct'] = result.get('total_profit_pct', 0.0)
        analysis['max_drawdown_pct'] = result.get('max_drawdown_pct', 0.0)

        # Risk-adjusted returns
        analysis['sharpe_ratio'] = result.get('sharpe_ratio')
        analysis['sortino_ratio'] = result.get('sortino_ratio')
        analysis['calmar_ratio'] = result.get('calmar_ratio')

        # Profitability
        analysis['profit_factor'] = result.get('profit_factor')
        analysis['expectancy'] = result.get('expectancy')

        # Performance rating
        analysis['performance_rating'] = self._calculate_performance_rating(result)

        # Pass/fail based on thresholds
        analysis['passes_thresholds'] = self._check_thresholds(result)

        return analysis

    def _calculate_performance_rating(self, result: Dict) -> str:
        """
        Calculate overall performance rating

        Args:
            result: Backtest result

        Returns:
            Rating: excellent, good, average, poor, failed
        """
        score = 0
        total_checks = 0

        # Profit check
        if result.get('total_profit_pct', 0) > 50:
            score += 2
        elif result.get('total_profit_pct', 0) > 20:
            score += 1
        total_checks += 2

        # Sharpe check
        sharpe = result.get('sharpe_ratio')
        if sharpe:
            if sharpe > 1.5:
                score += 2
            elif sharpe > 0.8:
                score += 1
            total_checks += 2

        # Win rate check
        if result.get('win_rate', 0) > 0.6:
            score += 2
        elif result.get('win_rate', 0) > 0.5:
            score += 1
        total_checks += 2

        # Drawdown check
        if result.get('max_drawdown_pct', 1.0) < 0.10:
            score += 2
        elif result.get('max_drawdown_pct', 1.0) < 0.15:
            score += 1
        total_checks += 2

        # Trade count check
        if result.get('total_trades', 0) >= 100:
            score += 1
        elif result.get('total_trades', 0) >= 50:
            score += 0.5
        total_checks += 1

        # Calculate percentage
        percentage = (score / total_checks) * 100 if total_checks > 0 else 0

        if percentage >= 80:
            return 'excellent'
        elif percentage >= 60:
            return 'good'
        elif percentage >= 40:
            return 'average'
        elif percentage >= 20:
            return 'poor'
        else:
            return 'failed'

    def _check_thresholds(self, result: Dict) -> bool:
        """
        Check if result passes minimum thresholds

        Args:
            result: Backtest result

        Returns:
            True if passes all thresholds
        """
        thresholds = PERFORMANCE_THRESHOLDS

        checks = [
            result.get('win_rate', 0) >= thresholds['min_win_rate'],
            result.get('max_drawdown_pct', 1.0) <= thresholds['max_drawdown'],
            result.get('total_trades', 0) >= thresholds['min_trades']
        ]

        # Sharpe check if available
        sharpe = result.get('sharpe_ratio')
        if sharpe is not None:
            checks.append(sharpe >= thresholds['min_sharpe'])

        # Profit factor check if available
        profit_factor = result.get('profit_factor')
        if profit_factor is not None:
            checks.append(profit_factor >= thresholds['min_profit_factor'])

        return all(checks)

    def compare_strategies(self, strategy_ids: List[int]) -> Dict:
        """
        Compare multiple strategies

        Args:
            strategy_ids: List of strategy IDs to compare

        Returns:
            Comparison dict
        """
        comparison = {
            'strategies': [],
            'best_profit': None,
            'best_sharpe': None,
            'best_drawdown': None,
            'best_win_rate': None
        }

        for strategy_id in strategy_ids:
            # Get best backtest for strategy
            best_result = db.get_best_backtest_for_strategy(strategy_id, 'sharpe_ratio')

            if not best_result:
                continue

            strategy = db.get_strategy_by_id(strategy_id)

            strategy_data = {
                'id': strategy_id,
                'name': strategy['name'] if strategy else 'Unknown',
                'total_profit_pct': best_result.get('total_profit_pct', 0),
                'sharpe_ratio': best_result.get('sharpe_ratio'),
                'max_drawdown_pct': best_result.get('max_drawdown_pct', 0),
                'win_rate': best_result.get('win_rate', 0),
                'total_trades': best_result.get('total_trades', 0)
            }

            comparison['strategies'].append(strategy_data)

            # Track bests
            if (comparison['best_profit'] is None or
                strategy_data['total_profit_pct'] > comparison['best_profit']['total_profit_pct']):
                comparison['best_profit'] = strategy_data

            if (strategy_data['sharpe_ratio'] and
                (comparison['best_sharpe'] is None or
                 strategy_data['sharpe_ratio'] > comparison['best_sharpe'].get('sharpe_ratio', 0))):
                comparison['best_sharpe'] = strategy_data

            if (comparison['best_drawdown'] is None or
                strategy_data['max_drawdown_pct'] < comparison['best_drawdown']['max_drawdown_pct']):
                comparison['best_drawdown'] = strategy_data

            if (comparison['best_win_rate'] is None or
                strategy_data['win_rate'] > comparison['best_win_rate']['win_rate']):
                comparison['best_win_rate'] = strategy_data

        return comparison

    def generate_performance_report(self, strategy_id: int) -> str:
        """
        Generate text performance report for a strategy

        Args:
            strategy_id: Strategy ID

        Returns:
            Text report
        """
        strategy = db.get_strategy_by_id(strategy_id)
        if not strategy:
            return "Strategy not found"

        results = db.get_backtest_results(strategy_id=strategy_id)

        if not results:
            return f"No backtest results found for {strategy['name']}"

        # Calculate aggregate statistics
        total_backtests = len(results)
        profitable_backtests = sum(1 for r in results if r.get('total_profit_pct', 0) > 0)
        avg_profit = np.mean([r.get('total_profit_pct', 0) for r in results])
        avg_sharpe = np.mean([r.get('sharpe_ratio', 0) for r in results if r.get('sharpe_ratio')])
        avg_drawdown = np.mean([r.get('max_drawdown_pct', 0) for r in results])
        avg_win_rate = np.mean([r.get('win_rate', 0) for r in results])

        # Best result
        best_result = max(results, key=lambda x: x.get('sharpe_ratio', -999) if x.get('sharpe_ratio') else -999)

        report = f"""
Performance Report: {strategy['name']}
{'=' * 60}

OVERVIEW:
  Total Backtests: {total_backtests}
  Profitable: {profitable_backtests} ({profitable_backtests/total_backtests*100:.1f}%)
  Average Profit: {avg_profit:.2f}%
  Average Sharpe: {avg_sharpe:.2f}
  Average Drawdown: {avg_drawdown*100:.2f}%
  Average Win Rate: {avg_win_rate*100:.1f}%

BEST RESULT ({best_result['pair']} {best_result['timeframe']}):
  Total Profit: {best_result.get('total_profit_pct', 0):.2f}%
  Sharpe Ratio: {best_result.get('sharpe_ratio', 0):.2f}
  Max Drawdown: {best_result.get('max_drawdown_pct', 0)*100:.2f}%
  Win Rate: {best_result.get('win_rate', 0)*100:.1f}%
  Total Trades: {best_result.get('total_trades', 0)}
  Profit Factor: {best_result.get('profit_factor', 'N/A')}

PERFORMANCE BY PAIR:
"""

        # Group by pair
        pairs = {}
        for result in results:
            pair = result['pair']
            if pair not in pairs:
                pairs[pair] = []
            pairs[pair].append(result)

        for pair, pair_results in pairs.items():
            avg_pair_profit = np.mean([r.get('total_profit_pct', 0) for r in pair_results])
            report += f"  {pair}: {avg_pair_profit:.2f}% avg profit ({len(pair_results)} backtests)\n"

        report += f"\n{'=' * 60}\n"

        return report


def main():
    """Test performance analyzer"""
    import logging
    logging.basicConfig(level=logging.INFO)

    analyzer = PerformanceAnalyzer()

    # Get all strategies
    strategies = db.get_all_strategies()

    if strategies:
        for strategy in strategies[:1]:  # Test first strategy
            print(analyzer.generate_performance_report(strategy['id']))


if __name__ == '__main__':
    main()
