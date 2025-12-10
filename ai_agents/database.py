#!/usr/bin/env python3
"""
AI Agents Database Module
Handles database operations for AI analysis and recommendations
"""

import psycopg2
import psycopg2.extras
from contextlib import contextmanager
from typing import Dict, List, Optional, Any
import json
import logging
from datetime import datetime

from ai_agents.config import DB_CONFIG

logger = logging.getLogger(__name__)


class AIDatabase:
    """Database manager for AI agents"""

    def __init__(self):
        """Initialize database connection"""
        self.connection = None
        self.connect()

    def connect(self):
        """Establish database connection"""
        try:
            self.connection = psycopg2.connect(
                host=DB_CONFIG['host'],
                port=DB_CONFIG['port'],
                database=DB_CONFIG['database'],
                user=DB_CONFIG['user'],
                password=DB_CONFIG['password']
            )
            logger.info("Connected to AI agents database")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise

    @contextmanager
    def get_cursor(self):
        """
        Context manager for database cursor

        Yields:
            Database cursor with dict factory
        """
        if not self.connection or self.connection.closed:
            self.connect()

        cursor = self.connection.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        try:
            yield cursor
            self.connection.commit()
        except Exception as e:
            self.connection.rollback()
            logger.error(f"Database error: {e}")
            raise
        finally:
            cursor.close()

    def close(self):
        """Close database connection"""
        if self.connection and not self.connection.closed:
            self.connection.close()
            logger.info("Database connection closed")

    # ========================================================================
    # Strategy Analysis Methods
    # ========================================================================

    def insert_strategy_analysis(self, analysis: Dict) -> int:
        """
        Insert AI strategy analysis

        Args:
            analysis: Analysis dictionary with keys:
                - strategy_id: int
                - code_analysis: dict
                - performance_analysis: dict
                - overall_assessment: str
                - strengths: list[str]
                - weaknesses: list[str]
                - risk_level: str
                - optimal_conditions: str
                - ai_model_version: str

        Returns:
            Analysis ID
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO ai_strategy_analysis (
                    strategy_id,
                    analysis_date,
                    code_analysis,
                    performance_analysis,
                    overall_assessment,
                    strengths,
                    weaknesses,
                    risk_level,
                    optimal_conditions,
                    ai_model_version
                ) VALUES (
                    %(strategy_id)s,
                    NOW(),
                    %(code_analysis)s,
                    %(performance_analysis)s,
                    %(overall_assessment)s,
                    %(strengths)s,
                    %(weaknesses)s,
                    %(risk_level)s,
                    %(optimal_conditions)s,
                    %(ai_model_version)s
                ) RETURNING id
            """, {
                'strategy_id': analysis['strategy_id'],
                'code_analysis': json.dumps(analysis.get('code_analysis', {})),
                'performance_analysis': json.dumps(analysis.get('performance_analysis', {})),
                'overall_assessment': analysis.get('overall_assessment', ''),
                'strengths': analysis.get('strengths', []),
                'weaknesses': analysis.get('weaknesses', []),
                'risk_level': analysis.get('risk_level', 'MEDIUM'),
                'optimal_conditions': analysis.get('optimal_conditions', ''),
                'ai_model_version': analysis.get('ai_model_version', 'unknown')
            })

            result = cursor.fetchone()
            analysis_id = result['id']

            logger.info(f"Inserted AI analysis for strategy {analysis['strategy_id']}, analysis_id={analysis_id}")
            return analysis_id

    def get_latest_analysis(self, strategy_id: int) -> Optional[Dict]:
        """
        Get latest AI analysis for a strategy

        Args:
            strategy_id: Strategy ID

        Returns:
            Analysis dictionary or None
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM ai_strategy_analysis
                WHERE strategy_id = %s
                ORDER BY analysis_date DESC
                LIMIT 1
            """, (strategy_id,))

            result = cursor.fetchone()
            if result:
                # Convert to dict and parse JSON fields
                analysis = dict(result)
                if isinstance(analysis.get('code_analysis'), str):
                    analysis['code_analysis'] = json.loads(analysis['code_analysis'])
                if isinstance(analysis.get('performance_analysis'), str):
                    analysis['performance_analysis'] = json.loads(analysis['performance_analysis'])
                return analysis

            return None

    # ========================================================================
    # Deployment Recommendation Methods
    # ========================================================================

    def insert_deployment_recommendation(self, recommendation: Dict) -> int:
        """
        Insert deployment recommendation

        Args:
            recommendation: Recommendation dictionary with keys:
                - strategy_id: int
                - analysis_id: int (optional)
                - action: str (deploy, conditional_deploy, do_not_deploy)
                - confidence_score: float
                - reasoning: str
                - suggested_pairs: list[str]
                - suggested_allocation: float
                - max_leverage: float
                - conditions: str (optional)

        Returns:
            Recommendation ID
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO ai_deployment_recommendations (
                    strategy_id,
                    analysis_id,
                    recommendation_date,
                    action,
                    confidence_score,
                    reasoning,
                    suggested_pairs,
                    suggested_allocation,
                    max_leverage,
                    conditions,
                    status
                ) VALUES (
                    %(strategy_id)s,
                    %(analysis_id)s,
                    NOW(),
                    %(action)s,
                    %(confidence_score)s,
                    %(reasoning)s,
                    %(suggested_pairs)s,
                    %(suggested_allocation)s,
                    %(max_leverage)s,
                    %(conditions)s,
                    'pending'
                ) RETURNING id
            """, {
                'strategy_id': recommendation['strategy_id'],
                'analysis_id': recommendation.get('analysis_id'),
                'action': recommendation['action'],
                'confidence_score': recommendation['confidence_score'],
                'reasoning': recommendation['reasoning'],
                'suggested_pairs': recommendation.get('suggested_pairs', []),
                'suggested_allocation': recommendation.get('suggested_allocation', 0),
                'max_leverage': recommendation.get('max_leverage', 1.0),
                'conditions': recommendation.get('conditions', '')
            })

            result = cursor.fetchone()
            recommendation_id = result['id']

            logger.info(f"Inserted deployment recommendation for strategy {recommendation['strategy_id']}, rec_id={recommendation_id}")
            return recommendation_id

    def get_pending_recommendations(self, limit: int = None) -> List[Dict]:
        """
        Get pending deployment recommendations

        Args:
            limit: Maximum number to return

        Returns:
            List of recommendation dictionaries
        """
        with self.get_cursor() as cursor:
            query = """
                SELECT
                    r.*,
                    s.name as strategy_name,
                    s.source_repo,
                    a.risk_level,
                    a.overall_assessment
                FROM ai_deployment_recommendations r
                JOIN strategies s ON r.strategy_id = s.id
                LEFT JOIN ai_strategy_analysis a ON r.analysis_id = a.id
                WHERE r.status = 'pending'
                ORDER BY r.confidence_score DESC, r.recommendation_date DESC
            """

            if limit:
                query += f" LIMIT {limit}"

            cursor.execute(query)
            return [dict(row) for row in cursor.fetchall()]

    def update_recommendation_status(self, recommendation_id: int, status: str):
        """
        Update recommendation status

        Args:
            recommendation_id: Recommendation ID
            status: New status (pending, approved, rejected)
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                UPDATE ai_deployment_recommendations
                SET status = %s
                WHERE id = %s
            """, (status, recommendation_id))

            logger.info(f"Updated recommendation {recommendation_id} status to {status}")

    # ========================================================================
    # Deployment Decision Methods
    # ========================================================================

    def insert_deployment_decision(self, decision: Dict) -> int:
        """
        Insert deployment decision

        Args:
            decision: Decision dictionary with keys:
                - recommendation_id: int
                - decision: str (approved, rejected, modified)
                - decision_reasoning: str
                - decided_by: str (human, auto)
                - modified_parameters: dict (optional)

        Returns:
            Decision ID
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO deployment_decisions (
                    recommendation_id,
                    decision,
                    decision_reasoning,
                    decided_by,
                    decided_at,
                    modified_parameters
                ) VALUES (
                    %(recommendation_id)s,
                    %(decision)s,
                    %(decision_reasoning)s,
                    %(decided_by)s,
                    NOW(),
                    %(modified_parameters)s
                ) RETURNING id
            """, {
                'recommendation_id': decision['recommendation_id'],
                'decision': decision['decision'],
                'decision_reasoning': decision.get('decision_reasoning', ''),
                'decided_by': decision.get('decided_by', 'human'),
                'modified_parameters': json.dumps(decision.get('modified_parameters', {}))
            })

            result = cursor.fetchone()
            decision_id = result['id']

            # Update recommendation status
            new_status = decision['decision']  # approved, rejected, modified
            self.update_recommendation_status(decision['recommendation_id'], new_status)

            logger.info(f"Inserted deployment decision for recommendation {decision['recommendation_id']}, decision_id={decision_id}")
            return decision_id

    # ========================================================================
    # Query Methods for Strategy Selection
    # ========================================================================

    def get_top_ranked_strategies(self, limit: int = 5, regime: str = None) -> List[Dict]:
        """
        Get top ranked strategies from Phase 2

        Args:
            limit: Number of strategies to return
            regime: Optional market regime filter

        Returns:
            List of strategy dictionaries
        """
        with self.get_cursor() as cursor:
            query = """
                SELECT
                    s.id,
                    s.name,
                    s.file_path,
                    s.source_repo,
                    sr.overall_rank,
                    sr.composite_score,
                    sr.recommendation_level,
                    sr.regime_specialist
                FROM strategy_rankings sr
                JOIN strategies s ON sr.strategy_id = s.id
                WHERE sr.ranking_date = CURRENT_DATE
            """

            if regime:
                query += f" AND sr.regime = '{regime}'"

            query += " ORDER BY sr.overall_rank LIMIT %s"

            cursor.execute(query, (limit,))
            return [dict(row) for row in cursor.fetchall()]

    def get_best_backtest_for_strategy(self, strategy_id: int) -> Optional[Dict]:
        """
        Get best backtest result for a strategy

        Args:
            strategy_id: Strategy ID

        Returns:
            Backtest result dictionary or None
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM backtest_results
                WHERE strategy_id = %s
                ORDER BY profit_total_pct DESC
                LIMIT 1
            """, (strategy_id,))

            result = cursor.fetchone()
            return dict(result) if result else None

    def get_regime_performance(self, strategy_id: int) -> List[Dict]:
        """
        Get regime-specific performance for a strategy

        Args:
            strategy_id: Strategy ID

        Returns:
            List of regime performance dictionaries
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT *
                FROM strategy_regime_performance
                WHERE strategy_id = %s
                ORDER BY profit_total_pct DESC
            """, (strategy_id,))

            return [dict(row) for row in cursor.fetchall()]


# Global database instance
db = AIDatabase()
