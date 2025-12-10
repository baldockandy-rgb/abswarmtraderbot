#!/usr/bin/env python3
"""
Deployment Recommender
Combines AI analyses with backtest data to generate deployment recommendations
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

from ai_agents.config import (
    AI_CONFIG,
    RECOMMENDATION_WEIGHTS,
    RISK_THRESHOLDS
)
from ai_agents.database import db

logger = logging.getLogger(__name__)


class DeploymentRecommender:
    """Generates deployment recommendations based on AI analysis and backtest data"""

    def __init__(self):
        """Initialize deployment recommender"""
        self.weights = RECOMMENDATION_WEIGHTS
        self.min_confidence_deploy = AI_CONFIG['min_confidence_for_deploy']
        self.min_confidence_conditional = AI_CONFIG['min_confidence_for_conditional']

        logger.info("Initialized DeploymentRecommender")

    def generate_recommendation(
        self,
        strategy_id: int,
        code_analysis: Dict,
        performance_analysis: Dict
    ) -> Dict[str, Any]:
        """
        Generate deployment recommendation

        Args:
            strategy_id: Strategy ID
            code_analysis: Code analysis results
            performance_analysis: Performance analysis results

        Returns:
            Recommendation dictionary
        """
        logger.info(f"Generating recommendation for strategy {strategy_id}")

        try:
            # Get strategy ranking
            ranking = self._get_strategy_ranking(strategy_id)

            # Get backtest results
            backtest = db.get_best_backtest_for_strategy(strategy_id)

            # Get current market regime
            current_regime = self._get_current_market_regime()

            # Calculate confidence score
            confidence_score = self._calculate_confidence_score(
                code_analysis,
                performance_analysis,
                ranking,
                backtest,
                current_regime
            )

            # Determine action based on confidence
            action = self._determine_action(
                confidence_score,
                code_analysis,
                performance_analysis,
                ranking
            )

            # Generate reasoning
            reasoning = self._generate_reasoning(
                action,
                confidence_score,
                code_analysis,
                performance_analysis,
                ranking,
                backtest
            )

            # Extract recommended pairs
            recommended_pairs = self._determine_recommended_pairs(
                performance_analysis,
                backtest
            )

            # Calculate capital allocation
            allocation = self._calculate_capital_allocation(
                confidence_score,
                code_analysis,
                performance_analysis
            )

            # Determine max leverage
            max_leverage = self._determine_max_leverage(
                code_analysis,
                performance_analysis,
                confidence_score
            )

            # Build recommendation
            recommendation = {
                'strategy_id': strategy_id,
                'action': action,
                'confidence_score': round(confidence_score, 2),
                'reasoning': reasoning,
                'suggested_pairs': recommended_pairs,
                'suggested_allocation': round(allocation, 2),
                'max_leverage': round(max_leverage, 1),
                'conditions': self._generate_conditions(action, code_analysis)
            }

            logger.info(
                f"Generated recommendation for strategy {strategy_id}: "
                f"{action} with {confidence_score:.1f}% confidence"
            )

            return recommendation

        except Exception as e:
            logger.error(f"Error generating recommendation for strategy {strategy_id}: {e}")
            raise

    def _get_strategy_ranking(self, strategy_id: int) -> Optional[Dict]:
        """Get strategy ranking from Phase 2"""
        with db.get_cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM strategy_rankings
                WHERE strategy_id = %s AND ranking_date = CURRENT_DATE
                ORDER BY ranking_date DESC
                LIMIT 1
            """, (strategy_id,))

            result = cursor.fetchone()
            return dict(result) if result else None

    def _get_current_market_regime(self) -> str:
        """Get current market regime (placeholder - would query market data)"""
        # In a real implementation, this would analyze current market conditions
        # For now, return a default regime
        return 'trending_bull'

    def _calculate_confidence_score(
        self,
        code_analysis: Dict,
        performance_analysis: Dict,
        ranking: Optional[Dict],
        backtest: Optional[Dict],
        current_regime: str
    ) -> float:
        """
        Calculate overall confidence score (0-100)

        Uses weighted scoring based on multiple factors
        """
        scores = {}

        # 1. Code Quality Score (25%)
        scores['code_quality'] = self._score_code_quality(code_analysis)

        # 2. Performance Score (35%)
        scores['performance'] = self._score_performance(performance_analysis, backtest)

        # 3. Ranking Score (20%)
        scores['ranking'] = self._score_ranking(ranking)

        # 4. Regime Match Score (10%)
        scores['regime_match'] = self._score_regime_match(code_analysis, current_regime)

        # 5. Consistency Score (10%)
        scores['consistency'] = self._score_consistency(performance_analysis)

        # Calculate weighted confidence
        confidence = sum(
            scores[factor] * weight
            for factor, weight in self.weights.items()
            if factor in scores
        )

        logger.debug(f"Confidence components: {scores}")
        logger.debug(f"Final confidence: {confidence:.2f}")

        return max(0, min(100, confidence))  # Clamp to 0-100

    def _score_code_quality(self, code_analysis: Dict) -> float:
        """Score code quality (0-100)"""
        risk_level = code_analysis.get('risk_level', 'MEDIUM')
        recommendation = code_analysis.get('deployment_recommendation', 'CONDITIONAL_DEPLOY')

        # Base score on risk level
        risk_scores = {'LOW': 90, 'MEDIUM': 70, 'HIGH': 40}
        score = risk_scores.get(risk_level, 60)

        # Adjust based on deployment recommendation
        if recommendation == 'DEPLOY':
            score += 10
        elif recommendation == 'DO_NOT_DEPLOY':
            score -= 20

        # Consider strengths vs weaknesses
        strengths = len(code_analysis.get('strengths', []))
        weaknesses = len(code_analysis.get('weaknesses', []))

        if strengths > weaknesses:
            score += 5
        elif weaknesses > strengths + 2:
            score -= 10

        return max(0, min(100, score))

    def _score_performance(self, performance_analysis: Dict, backtest: Optional[Dict]) -> float:
        """Score performance quality (0-100)"""
        # Start with deployment confidence from AI
        base_score = performance_analysis.get('deployment_confidence', 50)

        # Adjust based on backtest metrics
        if backtest:
            # Profit factor
            profit_factor = backtest.get('profit_factor', 0)
            if profit_factor > 2.0:
                base_score += 10
            elif profit_factor < 1.2:
                base_score -= 15

            # Sharpe ratio
            sharpe = backtest.get('sharpe_ratio', 0)
            if sharpe > 2.0:
                base_score += 10
            elif sharpe < 0.8:
                base_score -= 15

            # Win rate
            win_rate = backtest.get('win_rate', 0)
            if win_rate > 60:
                base_score += 5
            elif win_rate < 45:
                base_score -= 10

        # Red flags penalty
        red_flags = len(performance_analysis.get('red_flags', []))
        base_score -= (red_flags * 5)

        return max(0, min(100, base_score))

    def _score_ranking(self, ranking: Optional[Dict]) -> float:
        """Score based on strategy ranking (0-100)"""
        if not ranking:
            return 50  # Neutral score if no ranking

        # Convert rank to score (rank 1 = 100, rank 10 = 10)
        rank = ranking.get('overall_rank', 10)
        rank_score = max(0, 100 - (rank - 1) * 10)

        # Boost based on composite score
        composite = ranking.get('composite_score', 50)
        if composite > 80:
            rank_score += 10
        elif composite < 40:
            rank_score -= 10

        return max(0, min(100, rank_score))

    def _score_regime_match(self, code_analysis: Dict, current_regime: str) -> float:
        """Score how well strategy matches current regime (0-100)"""
        optimal_conditions = code_analysis.get('optimal_conditions', '').lower()

        # Check if current regime mentioned in optimal conditions
        regime_keywords = {
            'trending_bull': ['trend', 'trending', 'bull', 'uptrend'],
            'trending_bear': ['trend', 'trending', 'bear', 'downtrend'],
            'ranging': ['range', 'ranging', 'sideways', 'consolidat'],
            'volatile': ['volatile', 'volatility']
        }

        keywords = regime_keywords.get(current_regime, [])
        matches = sum(1 for keyword in keywords if keyword in optimal_conditions)

        if matches > 0:
            return 80 + (matches * 5)
        else:
            return 50  # Neutral if unclear

    def _score_consistency(self, performance_analysis: Dict) -> float:
        """Score performance consistency (0-100)"""
        consistency_text = performance_analysis.get('consistency_analysis', '').lower()

        # Look for positive consistency indicators
        positive_keywords = ['consistent', 'stable', 'reliable', 'uniform']
        negative_keywords = ['inconsistent', 'erratic', 'variable', 'discrepancy']

        positive_count = sum(1 for keyword in positive_keywords if keyword in consistency_text)
        negative_count = sum(1 for keyword in negative_keywords if keyword in consistency_text)

        base_score = 60
        base_score += (positive_count * 10)
        base_score -= (negative_count * 10)

        return max(0, min(100, base_score))

    def _determine_action(
        self,
        confidence_score: float,
        code_analysis: Dict,
        performance_analysis: Dict,
        ranking: Optional[Dict]
    ) -> str:
        """Determine deployment action based on confidence and analysis"""
        # High confidence and top rank = deploy
        if confidence_score >= self.min_confidence_deploy:
            if ranking and ranking.get('overall_rank', 100) <= 3:
                return 'deploy'

        # Medium confidence = conditional deploy
        if confidence_score >= self.min_confidence_conditional:
            return 'conditional_deploy'

        # Low confidence = do not deploy
        return 'do_not_deploy'

    def _generate_reasoning(
        self,
        action: str,
        confidence_score: float,
        code_analysis: Dict,
        performance_analysis: Dict,
        ranking: Optional[Dict],
        backtest: Optional[Dict]
    ) -> str:
        """Generate human-readable reasoning for recommendation"""
        parts = []

        # Action statement
        action_text = {
            'deploy': "RECOMMENDED FOR DEPLOYMENT",
            'conditional_deploy': "CONDITIONAL DEPLOYMENT RECOMMENDED",
            'do_not_deploy': "NOT RECOMMENDED FOR DEPLOYMENT"
        }
        parts.append(action_text.get(action, "UNKNOWN"))

        # Confidence
        parts.append(f"Confidence Score: {confidence_score:.1f}/100")

        # Key factors
        factors = []

        # Risk level
        risk = code_analysis.get('risk_level', 'MEDIUM')
        factors.append(f"Risk Level: {risk}")

        # Ranking
        if ranking:
            factors.append(f"Overall Rank: #{ranking.get('overall_rank', 'N/A')}")

        # Performance
        if backtest:
            factors.append(f"Profit: {backtest.get('total_profit', 0):.1f}%")
            factors.append(f"Sharpe: {backtest.get('sharpe_ratio', 0):.2f}")

        parts.append("Key Factors: " + " | ".join(factors))

        # Strengths
        strengths = code_analysis.get('strengths', [])
        if strengths:
            parts.append(f"Strengths: {len(strengths)} identified")
            parts.append("  - " + "\n  - ".join(strengths[:3]))  # Top 3

        # Risks/Weaknesses
        weaknesses = code_analysis.get('weaknesses', [])
        red_flags = performance_analysis.get('red_flags', [])
        if weaknesses or red_flags:
            parts.append(f"Concerns: {len(weaknesses) + len(red_flags)} identified")
            all_concerns = weaknesses[:2] + red_flags[:2]  # Top 2 of each
            parts.append("  - " + "\n  - ".join(all_concerns))

        # Performance assessment
        perf_assessment = performance_analysis.get('performance_assessment', '')
        if perf_assessment:
            parts.append(f"Performance: {perf_assessment[:150]}...")

        return "\n\n".join(parts)

    def _determine_recommended_pairs(
        self,
        performance_analysis: Dict,
        backtest: Optional[Dict]
    ) -> List[str]:
        """Determine which pairs to deploy on"""
        # Get AI-recommended pairs
        recommended = performance_analysis.get('recommended_pairs', [])

        if recommended:
            return recommended

        # Fallback: use pair from best backtest
        if backtest:
            pair = backtest.get('pair')
            if pair:
                return [pair]

        # Default pairs
        return ['BTC/USDT', 'ETH/USDT']

    def _calculate_capital_allocation(
        self,
        confidence_score: float,
        code_analysis: Dict,
        performance_analysis: Dict
    ) -> float:
        """Calculate recommended capital allocation percentage"""
        # Get AI recommendation if available
        ai_allocation = performance_analysis.get('recommended_allocation', 0)

        if ai_allocation > 0:
            base_allocation = ai_allocation
        else:
            # Calculate based on confidence
            # 50% confidence = 10%, 100% confidence = 30%
            base_allocation = 10 + ((confidence_score - 50) / 50) * 20

        # Adjust for risk
        risk = code_analysis.get('risk_level', 'MEDIUM')
        if risk == 'HIGH':
            base_allocation *= 0.7  # Reduce by 30%
        elif risk == 'LOW':
            base_allocation *= 1.2  # Increase by 20%

        # Cap at reasonable limits
        return max(5, min(40, base_allocation))

    def _determine_max_leverage(
        self,
        code_analysis: Dict,
        performance_analysis: Dict,
        confidence_score: float
    ) -> float:
        """Determine maximum leverage for strategy"""
        # Start conservative
        base_leverage = 1.0

        # Increase based on confidence
        if confidence_score >= 80:
            base_leverage = 2.0
        elif confidence_score >= 70:
            base_leverage = 1.5

        # Adjust for risk
        risk = code_analysis.get('risk_level', 'MEDIUM')
        if risk == 'HIGH':
            base_leverage = 1.0  # Force 1x for high risk
        elif risk == 'LOW' and confidence_score >= 85:
            base_leverage = min(base_leverage * 1.5, 3.0)

        return max(1.0, min(3.0, base_leverage))  # Cap at 1x-3x

    def _generate_conditions(self, action: str, code_analysis: Dict) -> str:
        """Generate deployment conditions"""
        if action == 'deploy':
            return "Monitor closely for first 7 days. Confirm strategy performs as expected."

        elif action == 'conditional_deploy':
            conditions = []
            conditions.append("Deploy with reduced capital allocation initially")
            conditions.append("Monitor performance closely")

            risk = code_analysis.get('risk_level', 'MEDIUM')
            if risk == 'HIGH':
                conditions.append("Use tighter stoploss settings")

            return " | ".join(conditions)

        else:  # do_not_deploy
            return "Address identified weaknesses before considering deployment"


if __name__ == '__main__':
    # Test deployment recommender
    logging.basicConfig(level=logging.INFO)

    recommender = DeploymentRecommender()

    # Test with sample data
    sample_code_analysis = {
        'risk_level': 'MEDIUM',
        'deployment_recommendation': 'DEPLOY',
        'strengths': ['Good risk management', 'Well-tested indicators'],
        'weaknesses': ['May struggle in choppy markets'],
        'optimal_conditions': 'Performs best in trending markets'
    }

    sample_performance_analysis = {
        'deployment_confidence': 75,
        'red_flags': [],
        'recommended_pairs': ['BTC/USDT', 'ETH/USDT'],
        'recommended_allocation': 25,
        'consistency_analysis': 'Performance is consistent across pairs'
    }

    print("\nTesting Deployment Recommender with sample data\n")
    print("=" * 80)

    recommendation = recommender.generate_recommendation(
        strategy_id=1,
        code_analysis=sample_code_analysis,
        performance_analysis=sample_performance_analysis
    )

    print(f"Action: {recommendation['action']}")
    print(f"Confidence: {recommendation['confidence_score']}%")
    print(f"Pairs: {', '.join(recommendation['suggested_pairs'])}")
    print(f"Allocation: {recommendation['suggested_allocation']}%")
    print(f"Max Leverage: {recommendation['max_leverage']}x")
    print(f"\nReasoning:\n{recommendation['reasoning']}")
    print(f"\nConditions:\n{recommendation['conditions']}")
