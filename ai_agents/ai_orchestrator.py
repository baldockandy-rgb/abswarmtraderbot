#!/usr/bin/env python3
"""
AI Orchestrator
Coordinates the complete AI analysis pipeline for strategy evaluation
"""

import logging
import sys
from typing import Dict, List, Optional, Any
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor, as_completed

from ai_agents.config import AI_CONFIG
from ai_agents.database import db
from ai_agents.strategy_code_analyzer import StrategyCodeAnalyzer
from ai_agents.performance_analyzer_ai import PerformanceAnalyzerAI
from ai_agents.deployment_recommender import DeploymentRecommender

logger = logging.getLogger(__name__)


class AIOrchestrator:
    """Orchestrates AI analysis pipeline"""

    def __init__(self):
        """Initialize AI orchestrator"""
        self.code_analyzer = StrategyCodeAnalyzer()
        self.performance_analyzer = PerformanceAnalyzerAI()
        self.recommender = DeploymentRecommender()

        self.top_strategies_count = AI_CONFIG['top_strategies_to_analyze']
        self.max_concurrent = AI_CONFIG['max_concurrent_analyses']

        logger.info("Initialized AIOrchestrator")

    def run_ai_analysis_pipeline(self, strategy_ids: Optional[List[int]] = None) -> Dict[str, Any]:
        """
        Run complete AI analysis pipeline

        Args:
            strategy_ids: Optional list of specific strategy IDs to analyze.
                         If None, analyzes top ranked strategies.

        Returns:
            Results dictionary with summary statistics
        """
        start_time = datetime.now()
        logger.info("=" * 80)
        logger.info("STARTING AI ANALYSIS PIPELINE")
        logger.info("=" * 80)

        results = {
            'start_time': start_time.isoformat(),
            'strategies_analyzed': 0,
            'recommendations_generated': 0,
            'deploy_recommended': 0,
            'conditional_deploy': 0,
            'do_not_deploy': 0,
            'errors': [],
            'strategy_results': []
        }

        try:
            # Get strategies to analyze
            if strategy_ids:
                strategies = self._get_strategies_by_ids(strategy_ids)
            else:
                strategies = db.get_top_ranked_strategies(
                    limit=self.top_strategies_count
                )

            if not strategies:
                logger.warning("No strategies found to analyze")
                return results

            logger.info(f"Found {len(strategies)} strategies to analyze")

            # Analyze each strategy
            for strategy in strategies:
                strategy_id = strategy['id']
                strategy_name = strategy['name']

                logger.info(f"\nAnalyzing strategy: {strategy_name} (ID: {strategy_id})")
                logger.info("-" * 80)

                try:
                    strategy_result = self._analyze_single_strategy(strategy_id, strategy_name)

                    results['strategies_analyzed'] += 1
                    results['strategy_results'].append(strategy_result)

                    # Update counters
                    if strategy_result['recommendation']:
                        results['recommendations_generated'] += 1
                        action = strategy_result['recommendation']['action']

                        if action == 'deploy':
                            results['deploy_recommended'] += 1
                        elif action == 'conditional_deploy':
                            results['conditional_deploy'] += 1
                        else:
                            results['do_not_deploy'] += 1

                        logger.info(
                            f"✓ Recommendation: {action.upper()} "
                            f"(Confidence: {strategy_result['recommendation']['confidence_score']}%)"
                        )

                except Exception as e:
                    logger.error(f"Error analyzing strategy {strategy_id}: {e}")
                    results['errors'].append({
                        'strategy_id': strategy_id,
                        'strategy_name': strategy_name,
                        'error': str(e)
                    })

            # Summary
            end_time = datetime.now()
            duration = (end_time - start_time).total_seconds()

            results['end_time'] = end_time.isoformat()
            results['duration_seconds'] = duration

            logger.info("\n" + "=" * 80)
            logger.info("AI ANALYSIS PIPELINE COMPLETE")
            logger.info("=" * 80)
            logger.info(f"Duration: {duration:.1f} seconds")
            logger.info(f"Strategies Analyzed: {results['strategies_analyzed']}")
            logger.info(f"Recommendations Generated: {results['recommendations_generated']}")
            logger.info(f"  - Deploy: {results['deploy_recommended']}")
            logger.info(f"  - Conditional Deploy: {results['conditional_deploy']}")
            logger.info(f"  - Do Not Deploy: {results['do_not_deploy']}")

            if results['errors']:
                logger.warning(f"Errors: {len(results['errors'])}")

            return results

        except Exception as e:
            logger.error(f"Fatal error in AI pipeline: {e}")
            results['fatal_error'] = str(e)
            return results

    def _get_strategies_by_ids(self, strategy_ids: List[int]) -> List[Dict]:
        """Get strategies by specific IDs"""
        with db.get_cursor() as cursor:
            placeholders = ','.join(['%s'] * len(strategy_ids))
            cursor.execute(f"""
                SELECT id, name, file_path
                FROM strategies
                WHERE id IN ({placeholders})
            """, strategy_ids)

            return [dict(row) for row in cursor.fetchall()]

    def _analyze_single_strategy(self, strategy_id: int, strategy_name: str) -> Dict[str, Any]:
        """
        Analyze a single strategy through complete pipeline

        Args:
            strategy_id: Strategy ID
            strategy_name: Strategy name

        Returns:
            Result dictionary
        """
        result = {
            'strategy_id': strategy_id,
            'strategy_name': strategy_name,
            'code_analysis_id': None,
            'recommendation_id': None,
            'recommendation': None,
            'error': None
        }

        try:
            # Step 1: Code Analysis
            logger.info(f"[1/3] Running code analysis...")
            code_analysis = self.code_analyzer.analyze_strategy(strategy_id)

            # Store code analysis
            analysis_id = db.insert_strategy_analysis(code_analysis)
            result['code_analysis_id'] = analysis_id
            logger.info(f"✓ Code analysis complete (ID: {analysis_id})")

            # Step 2: Performance Analysis
            logger.info(f"[2/3] Running performance analysis...")
            performance_analysis = self.performance_analyzer.analyze_performance(strategy_id)
            logger.info(f"✓ Performance analysis complete")

            # Update code analysis with performance data
            code_analysis['performance_analysis'] = performance_analysis

            # Step 3: Generate Recommendation
            logger.info(f"[3/3] Generating deployment recommendation...")
            recommendation = self.recommender.generate_recommendation(
                strategy_id,
                code_analysis,
                performance_analysis
            )

            # Add analysis ID to recommendation
            recommendation['analysis_id'] = analysis_id

            # Store recommendation
            rec_id = db.insert_deployment_recommendation(recommendation)
            result['recommendation_id'] = rec_id
            result['recommendation'] = recommendation
            logger.info(f"✓ Recommendation generated (ID: {rec_id})")

            return result

        except Exception as e:
            logger.error(f"Error in strategy analysis: {e}")
            result['error'] = str(e)
            return result

    def get_pending_recommendations_summary(self) -> str:
        """
        Get summary of pending recommendations for notification

        Returns:
            Formatted summary string
        """
        recommendations = db.get_pending_recommendations()

        if not recommendations:
            return "No new recommendations at this time."

        lines = []
        lines.append("=" * 80)
        lines.append("AI DEPLOYMENT RECOMMENDATIONS")
        lines.append("=" * 80)
        lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        lines.append(f"Total Recommendations: {len(recommendations)}")
        lines.append("")

        for i, rec in enumerate(recommendations, 1):
            action_icon = {
                'deploy': '✅',
                'conditional_deploy': '⚠️',
                'do_not_deploy': '❌'
            }

            icon = action_icon.get(rec['action'], '?')
            action_text = rec['action'].replace('_', ' ').upper()

            lines.append(f"[{i}] {rec['strategy_name']} - {action_text} {icon}")
            lines.append(f"    Confidence: {rec['confidence_score']}%")
            lines.append(f"    Risk: {rec['risk_level']}")

            if rec.get('suggested_pairs'):
                pairs = ', '.join(rec['suggested_pairs'][:3])
                lines.append(f"    Pairs: {pairs}")

            if rec.get('suggested_allocation'):
                lines.append(f"    Allocation: {rec['suggested_allocation']}%")

            lines.append("")

        lines.append("=" * 80)
        lines.append("Run approval interface to review and approve/reject recommendations:")
        lines.append("  python3 -m ai_agents.approval_interface")
        lines.append("=" * 80)

        return "\n".join(lines)


def main():
    """Main entry point for AI pipeline"""
    # Setup logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s: %(message)s'
    )

    # Parse command line args
    strategy_ids = None
    if len(sys.argv) > 1:
        try:
            strategy_ids = [int(arg) for arg in sys.argv[1:]]
            logger.info(f"Analyzing specific strategies: {strategy_ids}")
        except ValueError:
            logger.error("Invalid strategy IDs provided")
            print("Usage: python3 -m ai_agents.ai_orchestrator [strategy_id1 strategy_id2 ...]")
            sys.exit(1)

    # Check API key
    try:
        from ai_agents.config import get_claude_api_key
        get_claude_api_key()
    except ValueError as e:
        logger.error(str(e))
        print("\nError: ANTHROPIC_API_KEY environment variable not set")
        print("Please set your Claude API key before running AI analysis:")
        print("  export ANTHROPIC_API_KEY='your-api-key-here'")
        sys.exit(1)

    # Run pipeline
    orchestrator = AIOrchestrator()

    try:
        results = orchestrator.run_ai_analysis_pipeline(strategy_ids)

        # Print summary
        print("\n" + "=" * 80)
        print("PIPELINE RESULTS SUMMARY")
        print("=" * 80)
        print(f"Strategies Analyzed: {results['strategies_analyzed']}")
        print(f"Recommendations Generated: {results['recommendations_generated']}")
        print(f"  - Deploy: {results['deploy_recommended']}")
        print(f"  - Conditional: {results['conditional_deploy']}")
        print(f"  - Do Not Deploy: {results['do_not_deploy']}")
        print(f"Duration: {results['duration_seconds']:.1f} seconds")

        if results['errors']:
            print(f"\nErrors: {len(results['errors'])}")
            for error in results['errors']:
                print(f"  - {error['strategy_name']}: {error['error']}")

        # Print pending recommendations summary
        print("\n")
        summary = orchestrator.get_pending_recommendations_summary()
        print(summary)

        sys.exit(0 if not results['errors'] else 1)

    except Exception as e:
        logger.error(f"Fatal error: {e}")
        print(f"\nFatal Error: {e}")
        sys.exit(1)


if __name__ == '__main__':
    main()
