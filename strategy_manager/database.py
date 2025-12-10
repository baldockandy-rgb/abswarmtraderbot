"""
Database utilities for Strategy Manager
"""

import psycopg2
from psycopg2.extras import RealDictCursor, Json
from contextlib import contextmanager
from typing import Dict, List, Optional, Any
import logging
from .config import DB_CONFIG

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Handle database operations for strategy repository"""

    def __init__(self, config: Dict = None):
        self.config = config or DB_CONFIG
        self._connection = None

    def connect(self):
        """Establish database connection"""
        try:
            self._connection = psycopg2.connect(**self.config)
            logger.info("Database connection established")
            return self._connection
        except Exception as e:
            logger.error(f"Database connection failed: {e}")
            raise

    def close(self):
        """Close database connection"""
        if self._connection:
            self._connection.close()
            logger.info("Database connection closed")

    @contextmanager
    def get_cursor(self, dict_cursor=True):
        """Context manager for database cursor"""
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

    def insert_strategy(self, strategy_data: Dict) -> int:
        """
        Insert new strategy into database
        Returns: strategy_id
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO strategies (
                    name, display_name, source_repo, repo_path, category,
                    status, file_path, metadata
                )
                VALUES (%(name)s, %(display_name)s, %(source_repo)s, %(repo_path)s,
                        %(category)s, %(status)s, %(file_path)s, %(metadata)s)
                ON CONFLICT (name)
                DO UPDATE SET
                    display_name = EXCLUDED.display_name,
                    last_updated = NOW()
                RETURNING id
            """, strategy_data)

            result = cursor.fetchone()
            strategy_id = result['id']
            logger.info(f"Strategy '{strategy_data['name']}' inserted with ID {strategy_id}")
            return strategy_id

    def update_strategy_version(self, strategy_id: int, version_data: Dict) -> int:
        """
        Insert new version for strategy
        Returns: version_id
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO strategy_versions (
                    strategy_id, version, commit_hash, changes_summary,
                    breaking_changes, validation_status
                )
                VALUES (%(strategy_id)s, %(version)s, %(commit_hash)s,
                        %(changes_summary)s, %(breaking_changes)s, %(validation_status)s)
                ON CONFLICT (strategy_id, commit_hash)
                DO UPDATE SET
                    changes_summary = EXCLUDED.changes_summary,
                    validation_status = EXCLUDED.validation_status
                RETURNING id
            """, {**version_data, 'strategy_id': strategy_id})

            result = cursor.fetchone()
            version_id = result['id']
            logger.info(f"Version added for strategy {strategy_id}, version_id {version_id}")
            return version_id

    def get_strategy_by_name(self, name: str) -> Optional[Dict]:
        """Get strategy by name"""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM strategies WHERE name = %s
            """, (name,))
            return cursor.fetchone()

    def get_current_commit_hash(self, strategy_id: int) -> Optional[str]:
        """Get current commit hash for strategy"""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT commit_hash FROM strategy_versions
                WHERE strategy_id = %s
                ORDER BY discovered_at DESC
                LIMIT 1
            """, (strategy_id,))

            result = cursor.fetchone()
            return result['commit_hash'] if result else None

    def update_strategy_status(self, strategy_id: int, status: str,
                              commit_hash: str = None, version: str = None):
        """Update strategy status and version info"""
        with self.get_cursor() as cursor:
            update_fields = ["status = %s", "last_updated = NOW()"]
            params = [status]

            if commit_hash:
                update_fields.append("current_commit_hash = %s")
                params.append(commit_hash)

            if version:
                update_fields.append("current_version = %s")
                params.append(version)

            params.append(strategy_id)

            query = f"""
                UPDATE strategies
                SET {', '.join(update_fields)}
                WHERE id = %s
            """

            cursor.execute(query, params)
            logger.info(f"Strategy {strategy_id} status updated to '{status}'")

    def get_all_strategies(self, status: str = None) -> List[Dict]:
        """Get all strategies, optionally filtered by status"""
        with self.get_cursor() as cursor:
            if status:
                cursor.execute("""
                    SELECT * FROM strategies WHERE status = %s
                    ORDER BY name
                """, (status,))
            else:
                cursor.execute("""
                    SELECT * FROM strategies ORDER BY name
                """)

            return cursor.fetchall()

    def insert_backtest_result(self, backtest_data: Dict) -> int:
        """
        Insert backtest result
        Returns: backtest_id
        """
        with self.get_cursor() as cursor:
            cursor.execute("""
                INSERT INTO backtest_results (
                    strategy_id, version, timeframe, pairs,
                    start_date, end_date, total_trades, winning_trades, losing_trades,
                    win_rate, profit_total_pct, sharpe_ratio, max_drawdown_pct,
                    profit_factor, expectancy, avg_trade_duration_min,
                    parameters, raw_results
                )
                VALUES (
                    %(strategy_id)s, %(version)s, %(timeframe)s, %(pairs)s,
                    %(start_date)s, %(end_date)s, %(total_trades)s,
                    %(winning_trades)s, %(losing_trades)s,
                    %(win_rate)s, %(profit_total_pct)s, %(sharpe_ratio)s,
                    %(max_drawdown_pct)s, %(profit_factor)s, %(expectancy)s,
                    %(avg_trade_duration_min)s, %(parameters)s, %(raw_results)s
                )
                RETURNING id
            """, backtest_data)

            result = cursor.fetchone()
            backtest_id = result['id']
            logger.info(f"Backtest result inserted with ID {backtest_id}")
            return backtest_id

    def get_latest_backtest(self, strategy_id: int) -> Optional[Dict]:
        """Get most recent backtest for strategy"""
        with self.get_cursor() as cursor:
            cursor.execute("""
                SELECT * FROM backtest_results
                WHERE strategy_id = %s
                ORDER BY run_date DESC
                LIMIT 1
            """, (strategy_id,))

            return cursor.fetchone()


# Global database instance
db = DatabaseManager()
