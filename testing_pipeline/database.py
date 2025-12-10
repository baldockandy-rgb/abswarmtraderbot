"""
Database Manager for Testing Pipeline
Handles all database operations for backtest results, rankings, etc.
"""

import logging
import psycopg2
from psycopg2.extras import RealDictCursor, Json
from contextlib import contextmanager
from typing import Dict, List, Optional
from datetime import datetime

from .config import DB_CONFIG

logger = logging.getLogger('testing_pipeline.database')


class DatabaseManager:
    """
    Manages database connections and operations for testing pipeline
    """

    def __init__(self, config: Dict = None):
        """
        Initialize database manager

        Args:
            config: Database configuration (default: from config.py)
        """
        self.config = config or DB_CONFIG
        self._connection = None
        logger.info(f"DatabaseManager initialized for {self.config['host']}:{self.config['port']}")

    def connect(self):
        """Establish database connection"""
        try:
            self._connection = psycopg2.connect(**self.config)
            logger.info("Database connected successfully")
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise

    def disconnect(self):
        """Close database connection"""
        if self._connection:
            self._connection.close()
            logger.info("Database disconnected")

    @contextmanager
    def get_cursor(self, dict_cursor=True):
        """
        Context manager for database cursor

        Args:
            dict_cursor: Return results as dictionaries

        Yields:
            Database cursor
        """
        if not self._connection or self._connection.closed:
            self.connect()

        cursor_factory = RealDictCursor if dict_cursor else None
        cursor = self._connection.cursor(cursor_factory=cursor_factory)

        try:
            yield cursor
            self._connection.commit()
        except Exception as e:
            self._connection.rollback()
            logger.error(f"Database operation failed: {e}")
            raise
        finally:
            cursor.close()

    # ============================================================
    # Strategy Operations
    # ============================================================

    def get_all_strategies(self, status: str = None) -> List[Dict]:
        """
        Get all strategies from database

        Args:
            status: Filter by status (discovered, tested, active, etc.)

        Returns:
            List of strategy dictionaries
        """
        with self.get_cursor() as cursor:
            if status:
                cursor.execute("""
                    SELECT * FROM strategies
                    WHERE status = %s AND id > 1
                    ORDER BY name
                """, (status,))
            else:
                cursor.execute("""
                    SELECT * FROM strategies
                    WHERE id > 1
                    ORDER BY name
                """)
            return list(cursor.fetchall())

    def get_strategy_by_id(self, strategy_id: int) -> Optional[Dict]:
        """Get single strategy by ID"""
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM strategies WHERE id = %s", (strategy_id,))
            return cursor.fetchone()

    def get_strategy_by_name(self, name: str) -> Optional[Dict]:
        """Get single strategy by name"""
        with self.get_cursor() as cursor:
            cursor.execute("SELECT * FROM strategies WHERE name = %s", (name,))
            return cursor.fetchone()

    # ============================================================
    # Backtest Results Operations
    # ============================================================

    def insert_backtest_result(self, result: Dict) -> int:
        """
        Insert backtest result

        Args:
            result: Backtest result dictionary

        Returns:
            ID of inserted result
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO backtest_results (
                    strategy_id, pair, timeframe, start_date, end_date,
                    total_trades, winning_trades, losing_trades,
                    win_rate, total_profit_pct, total_profit_abs,
                    avg_profit_pct, avg_win_pct, avg_loss_pct,
                    profit_factor, sharpe_ratio, sortino_ratio,
                    max_drawdown_pct, max_drawdown_abs, max_drawdown_duration_days,
                    avg_trade_duration_minutes, market_exposure_pct,
                    best_trade_pct, worst_trade_pct,
                    calmar_ratio, expectancy,
                    backtest_config, raw_results
                ) VALUES (
                    %(strategy_id)s, %(pair)s, %(timeframe)s, %(start_date)s, %(end_date)s,
                    %(total_trades)s, %(winning_trades)s, %(losing_trades)s,
                    %(win_rate)s, %(total_profit_pct)s, %(total_profit_abs)s,
                    %(avg_profit_pct)s, %(avg_win_pct)s, %(avg_loss_pct)s,
                    %(profit_factor)s, %(sharpe_ratio)s, %(sortino_ratio)s,
                    %(max_drawdown_pct)s, %(max_drawdown_abs)s, %(max_drawdown_duration_days)s,
                    %(avg_trade_duration_minutes)s, %(market_exposure_pct)s,
                    %(best_trade_pct)s, %(worst_trade_pct)s,
                    %(calmar_ratio)s, %(expectancy)s,
                    %(backtest_config)s, %(raw_results)s
                )
                RETURNING id
            """, result)
            return cursor.fetchone()['id']

    def get_backtest_results(
        self,
        strategy_id: int = None,
        pair: str = None,
        limit: int = None
    ) -> List[Dict]:
        """
        Get backtest results with optional filters

        Args:
            strategy_id: Filter by strategy
            pair: Filter by pair
            limit: Maximum results

        Returns:
            List of backtest results
        """
        query = "SELECT * FROM backtest_results WHERE 1=1"
        params = []

        if strategy_id:
            query += " AND strategy_id = %s"
            params.append(strategy_id)

        if pair:
            query += " AND pair = %s"
            params.append(pair)

        query += " ORDER BY run_date DESC"

        if limit:
            query += " LIMIT %s"
            params.append(limit)

        with self.get_cursor() as cursor:
            cursor.execute(query, params)
            return list(cursor.fetchall())

    def get_best_backtest_for_strategy(self, strategy_id: int, metric: str = 'sharpe_ratio') -> Optional[Dict]:
        """
        Get best backtest result for a strategy

        Args:
            strategy_id: Strategy ID
            metric: Metric to sort by (sharpe_ratio, total_profit_pct, etc.)

        Returns:
            Best backtest result
        """
        with self.get_cursor() as cursor:
            cursor.execute(f"""
                SELECT * FROM backtest_results
                WHERE strategy_id = %s
                ORDER BY {metric} DESC NULLS LAST
                LIMIT 1
            """, (strategy_id,))
            return cursor.fetchone()

    # ============================================================
    # Hyperopt Results Operations
    # ============================================================

    def insert_hyperopt_result(self, result: Dict) -> int:
        """Insert hyperopt optimization result"""
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO hyperopt_results (
                    strategy_id, pair, timeframe, optimization_date,
                    epochs, loss_function, best_epoch, best_loss,
                    roi_table, stoploss, trailing_stop, trailing_stop_positive,
                    trailing_stop_positive_offset, trailing_only_offset_is_reached,
                    buy_params, sell_params, protection_params,
                    total_profit, sharpe_ratio, trades, avg_profit,
                    median_profit, total_volume, avg_duration,
                    objective_value, raw_results
                ) VALUES (
                    %(strategy_id)s, %(pair)s, %(timeframe)s, %(optimization_date)s,
                    %(epochs)s, %(loss_function)s, %(best_epoch)s, %(best_loss)s,
                    %(roi_table)s, %(stoploss)s, %(trailing_stop)s, %(trailing_stop_positive)s,
                    %(trailing_stop_positive_offset)s, %(trailing_only_offset_is_reached)s,
                    %(buy_params)s, %(sell_params)s, %(protection_params)s,
                    %(total_profit)s, %(sharpe_ratio)s, %(trades)s, %(avg_profit)s,
                    %(median_profit)s, %(total_volume)s, %(avg_duration)s,
                    %(objective_value)s, %(raw_results)s
                )
                RETURNING id
            """, result)
            return cursor.fetchone()['id']

    def get_latest_hyperopt_result(self, strategy_id: int, pair: str = None) -> Optional[Dict]:
        """Get latest hyperopt result for strategy"""
        with self.get_cursor() as cursor:
            if pair:
                cursor.execute("""
                    SELECT * FROM hyperopt_results
                    WHERE strategy_id = %s AND pair = %s
                    ORDER BY optimization_date DESC
                    LIMIT 1
                """, (strategy_id, pair))
            else:
                cursor.execute("""
                    SELECT * FROM hyperopt_results
                    WHERE strategy_id = %s
                    ORDER BY optimization_date DESC
                    LIMIT 1
                """, (strategy_id,))
            return cursor.fetchone()

    # ============================================================
    # Regime Performance Operations
    # ============================================================

    def insert_regime_performance(self, performance: Dict) -> int:
        """Insert regime-specific performance data"""
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO strategy_regime_performance (
                    strategy_id, pair, timeframe, regime,
                    total_trades, win_rate, total_profit_pct,
                    sharpe_ratio, max_drawdown_pct, avg_trade_duration_minutes,
                    profit_factor, calculated_at
                ) VALUES (
                    %(strategy_id)s, %(pair)s, %(timeframe)s, %(regime)s,
                    %(total_trades)s, %(win_rate)s, %(total_profit_pct)s,
                    %(sharpe_ratio)s, %(max_drawdown_pct)s, %(avg_trade_duration_minutes)s,
                    %(profit_factor)s, NOW()
                )
                RETURNING id
            """, performance)
            return cursor.fetchone()['id']

    def get_regime_performance(self, strategy_id: int, regime: str = None) -> List[Dict]:
        """Get regime performance for strategy"""
        with self.get_cursor() as cursor:
            if regime:
                cursor.execute("""
                    SELECT * FROM strategy_regime_performance
                    WHERE strategy_id = %s AND regime = %s
                    ORDER BY calculated_at DESC
                """, (strategy_id, regime))
            else:
                cursor.execute("""
                    SELECT * FROM strategy_regime_performance
                    WHERE strategy_id = %s
                    ORDER BY regime, calculated_at DESC
                """, (strategy_id,))
            return list(cursor.fetchall())

    # ============================================================
    # Strategy Rankings Operations
    # ============================================================

    def upsert_strategy_ranking(self, ranking: Dict) -> int:
        """Insert or update strategy ranking"""
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO strategy_rankings (
                    strategy_id, overall_rank, composite_score,
                    profit_score, risk_score, consistency_score,
                    versatility_score, ranking_date,
                    best_regime, worst_regime, best_pair, worst_pair,
                    best_backtest_id, score_components
                ) VALUES (
                    %(strategy_id)s, %(overall_rank)s, %(composite_score)s,
                    %(profit_score)s, %(risk_score)s, %(consistency_score)s,
                    %(versatility_score)s, %(ranking_date)s,
                    %(best_regime)s, %(worst_regime)s, %(best_pair)s, %(worst_pair)s,
                    %(best_backtest_id)s, %(score_components)s
                )
                ON CONFLICT (strategy_id, ranking_date)
                DO UPDATE SET
                    overall_rank = EXCLUDED.overall_rank,
                    composite_score = EXCLUDED.composite_score,
                    profit_score = EXCLUDED.profit_score,
                    risk_score = EXCLUDED.risk_score,
                    consistency_score = EXCLUDED.consistency_score,
                    versatility_score = EXCLUDED.versatility_score,
                    best_regime = EXCLUDED.best_regime,
                    worst_regime = EXCLUDED.worst_regime,
                    best_pair = EXCLUDED.best_pair,
                    worst_pair = EXCLUDED.worst_pair,
                    best_backtest_id = EXCLUDED.best_backtest_id,
                    score_components = EXCLUDED.score_components
                RETURNING id
            """, ranking)
            return cursor.fetchone()['id']

    def get_top_strategies(self, limit: int = 10, regime: str = None) -> List[Dict]:
        """
        Get top-ranked strategies

        Args:
            limit: Number of strategies to return
            regime: Filter by best regime

        Returns:
            List of ranked strategies with details
        """
        with self.get_cursor() as cursor:
            if regime:
                cursor.execute("""
                    SELECT sr.*, s.name, s.display_name, s.category
                    FROM strategy_rankings sr
                    JOIN strategies s ON sr.strategy_id = s.id
                    WHERE sr.ranking_date = (SELECT MAX(ranking_date) FROM strategy_rankings)
                      AND sr.best_regime = %s
                    ORDER BY sr.overall_rank
                    LIMIT %s
                """, (regime, limit))
            else:
                cursor.execute("""
                    SELECT sr.*, s.name, s.display_name, s.category
                    FROM strategy_rankings sr
                    JOIN strategies s ON sr.strategy_id = s.id
                    WHERE sr.ranking_date = (SELECT MAX(ranking_date) FROM strategy_rankings)
                    ORDER BY sr.overall_rank
                    LIMIT %s
                """, (limit,))
            return list(cursor.fetchall())

    # ============================================================
    # Pipeline Run Tracking
    # ============================================================

    def start_pipeline_run(self, run_type: str = 'full') -> int:
        """
        Start a new pipeline run

        Args:
            run_type: Type of run (full, update, partial)

        Returns:
            Run ID
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO pipeline_runs (run_type, status, started_at)
                VALUES (%s, 'running', NOW())
                RETURNING id
            """, (run_type,))
            return cursor.fetchone()['id']

    def update_pipeline_run(
        self,
        run_id: int,
        status: str = None,
        progress: Dict = None,
        error_message: str = None
    ):
        """Update pipeline run status"""
        updates = []
        params = []

        if status:
            updates.append("status = %s")
            params.append(status)

            if status in ['completed', 'failed', 'cancelled']:
                updates.append("ended_at = NOW()")

        if progress:
            updates.append("progress = %s")
            params.append(Json(progress))

        if error_message:
            updates.append("error_message = %s")
            params.append(error_message)

        if not updates:
            return

        params.append(run_id)

        with self.get_cursor() as cursor:
            query = f"""
                UPDATE pipeline_runs
                SET {', '.join(updates)}
                WHERE id = %s
            """
            cursor.execute(query, params)

    def get_latest_pipeline_run(self) -> Optional[Dict]:
        """Get latest pipeline run"""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM pipeline_runs
                ORDER BY started_at DESC
                LIMIT 1
            """)
            return cursor.fetchone()

# Global database instance
db = DatabaseManager()
