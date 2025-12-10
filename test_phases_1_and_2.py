#!/usr/bin/env python3
"""
Comprehensive Test Suite for Phases 1 & 2
Tests all major components before proceeding to Phase 3
"""

import sys
import os
import logging
from datetime import datetime
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)


class TestSuite:
    """Comprehensive test suite for Phases 1 & 2"""

    def __init__(self):
        self.results = {
            'phase1': {},
            'phase2': {},
            'integration': {},
            'total_tests': 0,
            'passed_tests': 0,
            'failed_tests': 0,
            'errors': []
        }

    def run_all_tests(self):
        """Run all tests"""
        print("\n" + "=" * 80)
        print("COMPREHENSIVE TEST SUITE - PHASES 1 & 2")
        print("=" * 80)
        print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80 + "\n")

        # Phase 1 Tests
        print("\n" + "=" * 80)
        print("PHASE 1 TESTS: Strategy Repository Management")
        print("=" * 80 + "\n")

        self.test_database_connection()
        self.test_database_schema()
        self.test_strategy_table()
        self.test_strategy_files()
        self.test_phase1_scripts()

        # Phase 2 Tests
        print("\n" + "=" * 80)
        print("PHASE 2 TESTS: Automated Testing Pipeline")
        print("=" * 80 + "\n")

        self.test_testing_pipeline_imports()
        self.test_data_downloader()
        self.test_database_manager()
        self.test_performance_analyzer()
        self.test_regime_detector()
        self.test_strategy_ranker()
        self.test_phase2_scripts()

        # Integration Tests
        print("\n" + "=" * 80)
        print("INTEGRATION TESTS")
        print("=" * 80 + "\n")

        self.test_end_to_end_data_flow()

        # Print Results
        self.print_results()

    # ========================================================================
    # Phase 1 Tests
    # ========================================================================

    def test_database_connection(self):
        """Test 1.1: Database connection"""
        test_name = "Database Connection"
        try:
            from strategy_manager.database import db

            db.connect()

            # Try a simple query
            with db.get_cursor() as cursor:
                cursor.execute("SELECT 1")
                result = cursor.fetchone()

            if result:
                self.record_pass(test_name, "phase1")
            else:
                self.record_fail(test_name, "phase1", "Query returned no result")

        except Exception as e:
            self.record_fail(test_name, "phase1", str(e))

    def test_database_schema(self):
        """Test 1.2: Database schema exists"""
        test_name = "Database Schema"
        try:
            from strategy_manager.database import db

            required_tables = [
                'strategies',
                'strategy_versions',
                'backtest_results',
                'strategy_rankings',
                'strategy_regime_performance'
            ]

            missing_tables = []

            with db.get_cursor() as cursor:
                for table in required_tables:
                    cursor.execute("""
                        SELECT EXISTS (
                            SELECT FROM information_schema.tables
                            WHERE table_name = %s
                        );
                    """, (table,))
                    exists = cursor.fetchone()['exists']

                    if not exists:
                        missing_tables.append(table)

            if missing_tables:
                self.record_fail(
                    test_name,
                    "phase1",
                    f"Missing tables: {', '.join(missing_tables)}"
                )
            else:
                self.record_pass(test_name, "phase1")

        except Exception as e:
            self.record_fail(test_name, "phase1", str(e))

    def test_strategy_table(self):
        """Test 1.3: Strategies in database"""
        test_name = "Strategies in Database"
        try:
            from strategy_manager.database import db

            with db.get_cursor() as cursor:
                cursor.execute("SELECT COUNT(*) as count FROM strategies WHERE id > 1")
                count = cursor.fetchone()['count']

            if count >= 4:  # We should have at least 4 strategies from Phase 1
                self.record_pass(test_name, "phase1", f"Found {count} strategies")
            else:
                self.record_fail(
                    test_name,
                    "phase1",
                    f"Expected at least 4 strategies, found {count}"
                )

        except Exception as e:
            self.record_fail(test_name, "phase1", str(e))

    def test_strategy_files(self):
        """Test 1.4: Strategy files exist"""
        test_name = "Strategy Files Exist"
        try:
            strategies_dir = Path("strategies/repository")

            if not strategies_dir.exists():
                self.record_fail(test_name, "phase1", "strategies/repository directory not found")
                return

            # Look for .py files
            strategy_files = list(strategies_dir.glob("*/*.py"))

            # Filter out versions directory
            strategy_files = [f for f in strategy_files if 'versions' not in str(f)]

            if len(strategy_files) >= 3:  # We should have at least 3 strategy files
                self.record_pass(test_name, "phase1", f"Found {len(strategy_files)} strategy files")
            else:
                self.record_fail(
                    test_name,
                    "phase1",
                    f"Expected at least 3 strategy files, found {len(strategy_files)}"
                )

        except Exception as e:
            self.record_fail(test_name, "phase1", str(e))

    def test_phase1_scripts(self):
        """Test 1.5: Phase 1 scripts exist and are executable"""
        test_name = "Phase 1 Scripts"
        try:
            scripts = [
                "run_strategy_sync.sh",
                "setup_cron.sh"
            ]

            missing = []
            not_executable = []

            for script in scripts:
                script_path = Path(script)
                if not script_path.exists():
                    missing.append(script)
                elif not os.access(script_path, os.X_OK):
                    not_executable.append(script)

            if missing or not_executable:
                msg = []
                if missing:
                    msg.append(f"Missing: {', '.join(missing)}")
                if not_executable:
                    msg.append(f"Not executable: {', '.join(not_executable)}")
                self.record_fail(test_name, "phase1", "; ".join(msg))
            else:
                self.record_pass(test_name, "phase1")

        except Exception as e:
            self.record_fail(test_name, "phase1", str(e))

    # ========================================================================
    # Phase 2 Tests
    # ========================================================================

    def test_testing_pipeline_imports(self):
        """Test 2.1: Testing pipeline modules can be imported"""
        test_name = "Testing Pipeline Imports"
        try:
            modules = [
                'testing_pipeline.config',
                'testing_pipeline.database',
                'testing_pipeline.data_downloader',
                'testing_pipeline.backtest_runner',
                'testing_pipeline.performance_analyzer',
                'testing_pipeline.regime_detector',
                'testing_pipeline.strategy_ranker',
                'testing_pipeline.orchestrator'
            ]

            failed_imports = []

            for module in modules:
                try:
                    __import__(module)
                except ImportError as e:
                    failed_imports.append(f"{module}: {e}")

            if failed_imports:
                self.record_fail(
                    test_name,
                    "phase2",
                    f"Failed imports: {'; '.join(failed_imports)}"
                )
            else:
                self.record_pass(test_name, "phase2")

        except Exception as e:
            self.record_fail(test_name, "phase2", str(e))

    def test_data_downloader(self):
        """Test 2.2: Data downloader initialization"""
        test_name = "Data Downloader"
        try:
            from testing_pipeline.data_downloader import DataDownloader

            downloader = DataDownloader()

            # Check if exchange is initialized
            if downloader.exchange:
                self.record_pass(test_name, "phase2", "Exchange initialized")
            else:
                self.record_fail(test_name, "phase2", "Exchange not initialized")

        except Exception as e:
            self.record_fail(test_name, "phase2", str(e))

    def test_database_manager(self):
        """Test 2.3: Testing pipeline database manager"""
        test_name = "Testing Pipeline Database Manager"
        try:
            from testing_pipeline.database import db as testing_db

            testing_db.connect()

            # Try to get strategies
            strategies = testing_db.get_all_strategies()

            if strategies is not None:
                self.record_pass(test_name, "phase2", f"Retrieved {len(strategies)} strategies")
            else:
                self.record_fail(test_name, "phase2", "Could not retrieve strategies")

        except Exception as e:
            self.record_fail(test_name, "phase2", str(e))

    def test_performance_analyzer(self):
        """Test 2.4: Performance analyzer initialization"""
        test_name = "Performance Analyzer"
        try:
            from testing_pipeline.performance_analyzer import PerformanceAnalyzer

            analyzer = PerformanceAnalyzer()

            # Test sharpe calculation
            returns = [0.01, -0.005, 0.02, -0.01, 0.015]
            sharpe = analyzer.calculate_sharpe_ratio(returns)

            if sharpe is not None:
                self.record_pass(test_name, "phase2", f"Sharpe calculation works")
            else:
                self.record_fail(test_name, "phase2", "Sharpe calculation failed")

        except Exception as e:
            self.record_fail(test_name, "phase2", str(e))

    def test_regime_detector(self):
        """Test 2.5: Regime detector initialization"""
        test_name = "Regime Detector"
        try:
            from testing_pipeline.regime_detector import RegimeDetector

            detector = RegimeDetector()

            if detector.config:
                self.record_pass(test_name, "phase2", "Regime detector initialized")
            else:
                self.record_fail(test_name, "phase2", "Regime detector config missing")

        except Exception as e:
            self.record_fail(test_name, "phase2", str(e))

    def test_strategy_ranker(self):
        """Test 2.6: Strategy ranker initialization"""
        test_name = "Strategy Ranker"
        try:
            from testing_pipeline.strategy_ranker import StrategyRanker

            ranker = StrategyRanker()

            # Test normalization
            values = [10, 20, 30, 40, 50]
            normalized = ranker.normalize_metric(30, 'test_metric', values)

            if 0 <= normalized <= 100:
                self.record_pass(test_name, "phase2", "Normalization works")
            else:
                self.record_fail(test_name, "phase2", f"Invalid normalized value: {normalized}")

        except Exception as e:
            self.record_fail(test_name, "phase2", str(e))

    def test_phase2_scripts(self):
        """Test 2.7: Phase 2 scripts exist and are executable"""
        test_name = "Phase 2 Scripts"
        try:
            scripts = [
                "run_testing_pipeline.sh",
                "setup_testing_cron.sh"
            ]

            missing = []
            not_executable = []

            for script in scripts:
                script_path = Path(script)
                if not script_path.exists():
                    missing.append(script)
                elif not os.access(script_path, os.X_OK):
                    not_executable.append(script)

            if missing or not_executable:
                msg = []
                if missing:
                    msg.append(f"Missing: {', '.join(missing)}")
                if not_executable:
                    msg.append(f"Not executable: {', '.join(not_executable)}")
                self.record_fail(test_name, "phase2", "; ".join(msg))
            else:
                self.record_pass(test_name, "phase2")

        except Exception as e:
            self.record_fail(test_name, "phase2", str(e))

    # ========================================================================
    # Integration Tests
    # ========================================================================

    def test_end_to_end_data_flow(self):
        """Test 3.1: End-to-end data flow"""
        test_name = "End-to-End Data Flow"
        try:
            # 1. Check strategies exist in database
            from strategy_manager.database import db as phase1_db
            from testing_pipeline.database import db as phase2_db

            phase1_db.connect()
            phase2_db.connect()

            # Get strategies from Phase 1
            with phase1_db.get_cursor() as cursor:
                cursor.execute("SELECT COUNT(*) as count FROM strategies WHERE id > 1")
                strategy_count = cursor.fetchone()['count']

            if strategy_count == 0:
                self.record_fail(test_name, "integration", "No strategies in database")
                return

            # Verify Phase 2 can access same strategies
            phase2_strategies = phase2_db.get_all_strategies()

            if len(phase2_strategies) == strategy_count:
                self.record_pass(
                    test_name,
                    "integration",
                    f"Both phases can access {strategy_count} strategies"
                )
            else:
                self.record_fail(
                    test_name,
                    "integration",
                    f"Phase mismatch: Phase 1={strategy_count}, Phase 2={len(phase2_strategies)}"
                )

        except Exception as e:
            self.record_fail(test_name, "integration", str(e))

    # ========================================================================
    # Helper Methods
    # ========================================================================

    def record_pass(self, test_name, phase, details=""):
        """Record a passing test"""
        self.results['total_tests'] += 1
        self.results['passed_tests'] += 1
        self.results[phase][test_name] = 'PASS'

        status = f"✅ PASS: {test_name}"
        if details:
            status += f" ({details})"
        print(status)

    def record_fail(self, test_name, phase, error):
        """Record a failing test"""
        self.results['total_tests'] += 1
        self.results['failed_tests'] += 1
        self.results[phase][test_name] = 'FAIL'
        self.results['errors'].append({
            'test': test_name,
            'phase': phase,
            'error': error
        })

        print(f"❌ FAIL: {test_name}")
        print(f"   Error: {error}")

    def print_results(self):
        """Print comprehensive test results"""
        print("\n" + "=" * 80)
        print("TEST RESULTS SUMMARY")
        print("=" * 80)

        # Overall stats
        print(f"\nTotal Tests:  {self.results['total_tests']}")
        print(f"Passed:       {self.results['passed_tests']} ✅")
        print(f"Failed:       {self.results['failed_tests']} ❌")

        pass_rate = (self.results['passed_tests'] / self.results['total_tests'] * 100) if self.results['total_tests'] > 0 else 0
        print(f"Pass Rate:    {pass_rate:.1f}%")

        # Phase breakdown
        print("\n" + "-" * 80)
        print("PHASE 1 RESULTS:")
        print("-" * 80)
        for test, result in self.results['phase1'].items():
            symbol = "✅" if result == "PASS" else "❌"
            print(f"  {symbol} {test}: {result}")

        print("\n" + "-" * 80)
        print("PHASE 2 RESULTS:")
        print("-" * 80)
        for test, result in self.results['phase2'].items():
            symbol = "✅" if result == "PASS" else "❌"
            print(f"  {symbol} {test}: {result}")

        # Integration results
        if 'integration' in self.results:
            print("\n" + "-" * 80)
            print("INTEGRATION RESULTS:")
            print("-" * 80)
            for test, result in self.results.get('integration', {}).items():
                symbol = "✅" if result == "PASS" else "❌"
                print(f"  {symbol} {test}: {result}")

        # Error details
        if self.results['errors']:
            print("\n" + "-" * 80)
            print("ERROR DETAILS:")
            print("-" * 80)
            for i, error in enumerate(self.results['errors'], 1):
                print(f"\n{i}. {error['test']} ({error['phase'].upper()})")
                print(f"   {error['error']}")

        # Final verdict
        print("\n" + "=" * 80)
        if self.results['failed_tests'] == 0:
            print("✅ ALL TESTS PASSED - READY FOR PHASE 3!")
        elif pass_rate >= 80:
            print("⚠️  MOST TESTS PASSED - REVIEW FAILURES BEFORE PHASE 3")
        else:
            print("❌ MULTIPLE FAILURES - FIX ISSUES BEFORE PHASE 3")
        print("=" * 80)
        print(f"\nEnd Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 80 + "\n")


def main():
    """Run test suite"""
    suite = TestSuite()
    suite.run_all_tests()

    # Exit code based on results
    sys.exit(0 if suite.results['failed_tests'] == 0 else 1)


if __name__ == '__main__':
    main()
