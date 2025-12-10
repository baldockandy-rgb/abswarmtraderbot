"""
Strategy Ranking System
Multi-factor ranking and scoring of trading strategies
"""

import logging
import numpy as np
from typing import Dict, List, Optional
from datetime import datetime, date

from .config import RANKING_CONFIG
from .database import db

logger = logging.getLogger('testing_pipeline.strategy_ranker')


class StrategyRanker:
    """
    Ranks strategies based on multiple performance factors
    """

    def __init__(self):
        """Initialize strategy ranker"""
        self.weights = RANKING_CONFIG['weights']
        db.connect()
        logger.info("StrategyRanker initialized")

    def normalize_metric(self, value: float, metric_name: str, all_values: List[float]) -> float:
        """
        Normalize metric to 0-100 scale

        Args:
            value: Metric value to normalize
            metric_name: Name of metric
            all_values: All values for this metric

        Returns:
            Normalized score (0-100)
        """
        if not all_values or len(all_values) == 0:
            return 50.0  # Default middle value

        # Remove None values
        valid_values = [v for v in all_values if v is not None]

        if not valid_values:
            return 50.0

        min_val = min(valid_values)
        max_val = max(valid_values)

        if max_val == min_val:
            return 50.0  # All values are the same

        # For metrics where lower is better (e.g., drawdown)
        if metric_name in ['max_drawdown', 'avg_trade_duration']:
            # Invert: lower values get higher scores
            normalized = 100 - ((value - min_val) / (max_val - min_val) * 100)
        else:
            # Higher values get higher scores
            normalized = ((value - min_val) / (max_val - min_val) * 100)

        return max(0, min(100, normalized))  # Clamp to 0-100

    def calculate_composite_score(self, strategy_id: int) -> Optional[Dict]:
        """
        Calculate composite ranking score for a strategy

        Args:
            strategy_id: Strategy ID

        Returns:
            Dict with scores and ranking data
        """
        # Get all backtest results for this strategy
        results = db.get_backtest_results(strategy_id=strategy_id)

        if not results:
            logger.warning(f"No backtest results for strategy {strategy_id}")
            return None

        # Calculate aggregate metrics
        total_trades = sum(r.get('total_trades', 0) for r in results)

        if total_trades < RANKING_CONFIG['min_trades_for_ranking']:
            logger.info(f"Strategy {strategy_id} has insufficient trades ({total_trades})")
            return None

        # Average metrics across all backtests
        metrics = {
            'total_profit': np.mean([r.get('total_profit_pct', 0) for r in results]),
            'sharpe_ratio': np.mean([r.get('sharpe_ratio', 0) for r in results if r.get('sharpe_ratio')]),
            'max_drawdown': np.mean([r.get('max_drawdown_pct', 0) for r in results]),
            'win_rate': np.mean([r.get('win_rate', 0) for r in results]),
            'profit_factor': np.mean([r.get('profit_factor', 1) for r in results if r.get('profit_factor')]),
            'avg_trade_duration': np.mean([r.get('avg_trade_duration_minutes', 0) for r in results]),
            'trade_count': total_trades
        }

        # Calculate regime versatility (how many regimes the strategy performs well in)
        regime_performance = db.get_regime_performance(strategy_id)
        profitable_regimes = sum(1 for rp in regime_performance if rp.get('total_profit_pct', 0) > 5)
        metrics['regime_versatility'] = profitable_regimes / max(len(regime_performance), 1) if regime_performance else 0

        # Calculate stability (low variance across pairs)
        pair_profits = [r.get('total_profit_pct', 0) for r in results]
        metrics['stability'] = 1 / (1 + np.std(pair_profits)) if len(pair_profits) > 1 else 0.5

        return metrics

    def rank_all_strategies(self) -> List[Dict]:
        """
        Rank all strategies

        Returns:
            List of ranked strategies with scores
        """
        # Get all strategies
        strategies = db.get_all_strategies()

        if not strategies:
            logger.warning("No strategies found to rank")
            return []

        # Calculate composite scores for all strategies
        strategy_scores = []
        all_metrics = {key: [] for key in self.weights.keys()}

        # First pass: collect metrics
        for strategy in strategies:
            metrics = self.calculate_composite_score(strategy['id'])

            if not metrics:
                continue

            strategy_scores.append({
                'strategy_id': strategy['id'],
                'strategy_name': strategy['name'],
                'metrics': metrics
            })

            # Collect values for normalization
            for metric_name in self.weights.keys():
                value = metrics.get(metric_name, 0)
                if value is not None:
                    all_metrics[metric_name].append(value)

        if not strategy_scores:
            logger.warning("No strategies with sufficient data to rank")
            return []

        # Second pass: normalize and calculate composite scores
        for strategy_data in strategy_scores:
            metrics = strategy_data['metrics']
            normalized_scores = {}
            composite_score = 0

            for metric_name, weight in self.weights.items():
                value = metrics.get(metric_name, 0)
                if value is None:
                    value = 0

                normalized = self.normalize_metric(
                    value,
                    metric_name,
                    all_metrics.get(metric_name, [])
                )

                normalized_scores[metric_name] = normalized
                composite_score += normalized * weight

            strategy_data['normalized_scores'] = normalized_scores
            strategy_data['composite_score'] = composite_score

            # Calculate component scores
            strategy_data['profit_score'] = normalized_scores.get('total_profit', 0)
            strategy_data['risk_score'] = (
                normalized_scores.get('sharpe_ratio', 0) * 0.6 +
                normalized_scores.get('max_drawdown', 0) * 0.4
            )
            strategy_data['consistency_score'] = (
                normalized_scores.get('win_rate', 0) * 0.5 +
                normalized_scores.get('stability', 0) * 0.5
            )
            strategy_data['versatility_score'] = normalized_scores.get('regime_versatility', 0)

        # Sort by composite score
        strategy_scores.sort(key=lambda x: x['composite_score'], reverse=True)

        # Assign ranks
        for rank, strategy_data in enumerate(strategy_scores, 1):
            strategy_data['overall_rank'] = rank

        # Find best/worst regimes and pairs for each strategy
        for strategy_data in strategy_scores:
            strategy_id = strategy_data['strategy_id']

            # Best/worst regime
            regime_perf = db.get_regime_performance(strategy_id)
            if regime_perf:
                best_regime = max(regime_perf, key=lambda x: x.get('total_profit_pct', 0))
                worst_regime = min(regime_perf, key=lambda x: x.get('total_profit_pct', 0))
                strategy_data['best_regime'] = best_regime.get('regime')
                strategy_data['worst_regime'] = worst_regime.get('regime')
            else:
                strategy_data['best_regime'] = None
                strategy_data['worst_regime'] = None

            # Best/worst pair
            backtest_results = db.get_backtest_results(strategy_id=strategy_id)
            if backtest_results:
                best_result = max(backtest_results, key=lambda x: x.get('total_profit_pct', 0))
                worst_result = min(backtest_results, key=lambda x: x.get('total_profit_pct', 0))
                strategy_data['best_pair'] = best_result.get('pair')
                strategy_data['worst_pair'] = worst_result.get('pair')
                strategy_data['best_backtest_id'] = best_result.get('id')
            else:
                strategy_data['best_pair'] = None
                strategy_data['worst_pair'] = None
                strategy_data['best_backtest_id'] = None

        logger.info(f"Ranked {len(strategy_scores)} strategies")

        return strategy_scores

    def update_rankings(self) -> int:
        """
        Update strategy rankings in database

        Returns:
            Number of strategies ranked
        """
        rankings = self.rank_all_strategies()

        ranking_date = date.today()
        count = 0

        for ranking_data in rankings:
            try:
                ranking_record = {
                    'strategy_id': ranking_data['strategy_id'],
                    'overall_rank': ranking_data['overall_rank'],
                    'composite_score': ranking_data['composite_score'],
                    'profit_score': ranking_data['profit_score'],
                    'risk_score': ranking_data['risk_score'],
                    'consistency_score': ranking_data['consistency_score'],
                    'versatility_score': ranking_data['versatility_score'],
                    'ranking_date': ranking_date,
                    'best_regime': ranking_data.get('best_regime'),
                    'worst_regime': ranking_data.get('worst_regime'),
                    'best_pair': ranking_data.get('best_pair'),
                    'worst_pair': ranking_data.get('worst_pair'),
                    'best_backtest_id': ranking_data.get('best_backtest_id'),
                    'score_components': ranking_data.get('normalized_scores', {})
                }

                db.upsert_strategy_ranking(ranking_record)
                count += 1

            except Exception as e:
                logger.error(f"Failed to save ranking for strategy {ranking_data['strategy_id']}: {e}")

        logger.info(f"Updated rankings for {count} strategies")

        return count

    def get_top_strategies(
        self,
        limit: int = 10,
        regime: str = None,
        pair: str = None
    ) -> List[Dict]:
        """
        Get top-ranked strategies

        Args:
            limit: Number of strategies to return
            regime: Filter by best regime
            pair: Filter by pair

        Returns:
            List of top strategies
        """
        return db.get_top_strategies(limit=limit, regime=regime)

    def get_strategy_rank(self, strategy_id: int) -> Optional[Dict]:
        """
        Get ranking for a specific strategy

        Args:
            strategy_id: Strategy ID

        Returns:
            Ranking dict or None
        """
        top_strategies = db.get_top_strategies(limit=100)

        for strategy_data in top_strategies:
            if strategy_data['strategy_id'] == strategy_id:
                return strategy_data

        return None

    def generate_ranking_report(self, limit: int = 10) -> str:
        """
        Generate text ranking report

        Args:
            limit: Number of strategies to include

        Returns:
            Text report
        """
        top_strategies = self.get_top_strategies(limit=limit)

        if not top_strategies:
            return "No strategy rankings available"

        report = f"""
Strategy Rankings - {datetime.utcnow().strftime('%Y-%m-%d')}
{'=' * 80}

Top {len(top_strategies)} Strategies:

"""

        for strategy_data in top_strategies:
            report += f"""
{strategy_data['overall_rank']}. {strategy_data['name']} ({strategy_data.get('category', 'N/A')})
   Composite Score: {strategy_data['composite_score']:.2f}
   Profit Score: {strategy_data['profit_score']:.2f} | Risk Score: {strategy_data['risk_score']:.2f}
   Consistency: {strategy_data['consistency_score']:.2f} | Versatility: {strategy_data['versatility_score']:.2f}
   Best Regime: {strategy_data.get('best_regime', 'N/A')} | Best Pair: {strategy_data.get('best_pair', 'N/A')}
   ---
"""

        report += f"\n{'=' * 80}\n"

        return report


def main():
    """Test strategy ranker"""
    import logging
    logging.basicConfig(level=logging.INFO)

    ranker = StrategyRanker()

    # Update rankings
    print("Updating strategy rankings...")
    count = ranker.update_rankings()
    print(f"Updated rankings for {count} strategies")

    # Generate report
    print("\n" + ranker.generate_ranking_report(limit=5))


if __name__ == '__main__':
    main()
