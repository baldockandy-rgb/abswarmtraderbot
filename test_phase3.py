#!/usr/bin/env python3
"""
Phase 3 Testing Script
Tests AI agents components without requiring Claude API
"""

import sys
import logging
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(message)s'
)
logger = logging.getLogger(__name__)


class TestPhase3:
    """Test Phase 3 components"""

    def __init__(self):
        self.results = {
            'total_tests': 0,
            'passed_tests': 0,
            'failed_tests': 0,
            'errors': []
        }

    def run_all_tests(self):
        """Run all tests"""
        print("\n" + "=" * 80)
        print("PHASE 3 TEST SUITE")
        print("=" * 80)
        print()

        # Test imports
        self.test_imports()

        # Test configuration
        self.test_configuration()

        # Test database connection
        self.test_database_connection()

        # Test database methods
        self.test_database_methods()

        # Test deployment recommender (without API)
        self.test_deployment_recommender()

        # Test strategy file reading
        self.test_strategy_file_reading()

        # Print results
        self.print_results()

    def test_imports(self):
        """Test that all modules can be imported"""
        test_name = "Module Imports"
        try:
            from ai_agents import config
            from ai_agents import database
            from ai_agents import strategy_code_analyzer
            from ai_agents import performance_analyzer_ai
            from ai_agents import deployment_recommender
            from ai_agents import ai_orchestrator

            self.record_pass(test_name, "All modules imported successfully")

        except Exception as e:
            self.record_fail(test_name, str(e))

    def test_configuration(self):
        """Test configuration module"""
        test_name = "Configuration Module"
        try:
            from ai_agents.config import AI_CONFIG, RECOMMENDATION_WEIGHTS, validate_config

            # Check essential config keys
            assert 'model' in AI_CONFIG
            assert 'max_tokens' in AI_CONFIG
            assert 'require_human_approval' in AI_CONFIG

            # Check weights
            assert len(RECOMMENDATION_WEIGHTS) == 5
            weight_sum = sum(RECOMMENDATION_WEIGHTS.values())
            assert abs(weight_sum - 1.0) < 0.01, f"Weights sum to {weight_sum}, not 1.0"

            # Validate config
            validation = validate_config()
            # API key warning is ok for testing
            if not validation['valid'] and 'ANTHROPIC_API_KEY' not in str(validation['issues']):
                raise ValueError(f"Config validation failed: {validation['issues']}")

            self.record_pass(test_name, f"Config valid (weights sum: {weight_sum:.2f})")

        except Exception as e:
            self.record_fail(test_name, str(e))

    def test_database_connection(self):
        """Test database connection"""
        test_name = "Database Connection"
        try:
            from ai_agents.database import db

            # Try to connect
            db.connect()

            # Try a simple query
            with db.get_cursor() as cursor:
                cursor.execute("SELECT 1 as test")
                result = cursor.fetchone()
                assert result['test'] == 1

            self.record_pass(test_name, "Connected successfully")

        except Exception as e:
            self.record_fail(test_name, str(e))

    def test_database_methods(self):
        """Test database query methods"""
        test_name = "Database Methods"
        try:
            from ai_agents.database import db

            # Test getting strategies
            strategies = []
            with db.get_cursor() as cursor:
                cursor.execute("SELECT id, name FROM strategies WHERE id > 1 LIMIT 3")
                strategies = [dict(row) for row in cursor.fetchall()]

            assert len(strategies) > 0, "No strategies found"

            # Test get_top_ranked_strategies (may return empty if Phase 2 not run)
            top_strategies = db.get_top_ranked_strategies(limit=5)
            # This is ok to be empty if Phase 2 hasn't run

            self.record_pass(
                test_name,
                f"Found {len(strategies)} strategies, {len(top_strategies)} ranked"
            )

        except Exception as e:
            self.record_fail(test_name, str(e))

    def test_deployment_recommender(self):
        """Test deployment recommender with mock data"""
        test_name = "Deployment Recommender"
        try:
            from ai_agents.deployment_recommender import DeploymentRecommender

            recommender = DeploymentRecommender()

            # Mock analyses
            mock_code_analysis = {
                'risk_level': 'MEDIUM',
                'deployment_recommendation': 'DEPLOY',
                'strengths': ['Good risk management', 'Well-tested indicators'],
                'weaknesses': ['May struggle in choppy markets'],
                'optimal_conditions': 'Performs best in trending markets'
            }

            mock_performance_analysis = {
                'deployment_confidence': 75,
                'red_flags': [],
                'recommended_pairs': ['BTC/USDT', 'ETH/USDT'],
                'recommended_allocation': 25,
                'consistency_analysis': 'Performance is consistent across pairs'
            }

            # Generate recommendation
            recommendation = recommender.generate_recommendation(
                strategy_id=1,
                code_analysis=mock_code_analysis,
                performance_analysis=mock_performance_analysis
            )

            # Validate recommendation
            assert 'action' in recommendation
            assert 'confidence_score' in recommendation
            assert 'reasoning' in recommendation
            assert 'suggested_pairs' in recommendation
            assert 'suggested_allocation' in recommendation
            assert 'max_leverage' in recommendation

            assert recommendation['action'] in ['deploy', 'conditional_deploy', 'do_not_deploy']
            assert 0 <= recommendation['confidence_score'] <= 100
            assert recommendation['max_leverage'] >= 1.0

            self.record_pass(
                test_name,
                f"Recommendation: {recommendation['action']} "
                f"(confidence: {recommendation['confidence_score']}%)"
            )

        except Exception as e:
            self.record_fail(test_name, str(e))

    def test_strategy_file_reading(self):
        """Test reading strategy files"""
        test_name = "Strategy File Reading"
        try:
            from ai_agents.database import db
            from pathlib import Path

            # Get a strategy
            with db.get_cursor() as cursor:
                cursor.execute("""
                    SELECT id, name, file_path
                    FROM strategies
                    WHERE id > 1
                    LIMIT 1
                """)
                strategy = cursor.fetchone()

            if not strategy:
                self.record_fail(test_name, "No strategies in database")
                return

            file_path = strategy['file_path']

            # Try to find and read the file
            paths_to_try = [
                Path(file_path),
                Path.cwd() / file_path.lstrip('/'),
                Path.cwd() / file_path.replace('/app/', ''),
                Path.cwd() / 'strategies' / 'repository' / strategy['name'] / f"{strategy['name']}.py"
            ]

            code = None
            found_path = None

            for path in paths_to_try:
                if path.exists():
                    with open(path, 'r') as f:
                        code = f.read()
                    found_path = path
                    break

            if code:
                # Basic validation
                assert len(code) > 100, "File seems too short"
                assert 'IStrategy' in code or 'class' in code, "Doesn't look like a strategy file"

                self.record_pass(
                    test_name,
                    f"Read {len(code)} characters from {found_path.name}"
                )
            else:
                self.record_fail(
                    test_name,
                    f"Could not find strategy file. Tried: {[str(p) for p in paths_to_try]}"
                )

        except Exception as e:
            self.record_fail(test_name, str(e))

    def record_pass(self, test_name, details=""):
        """Record passing test"""
        self.results['total_tests'] += 1
        self.results['passed_tests'] += 1

        status = f"✅ PASS: {test_name}"
        if details:
            status += f" ({details})"
        print(status)

    def record_fail(self, test_name, error):
        """Record failing test"""
        self.results['total_tests'] += 1
        self.results['failed_tests'] += 1
        self.results['errors'].append({
            'test': test_name,
            'error': error
        })

        print(f"❌ FAIL: {test_name}")
        print(f"   Error: {error}")

    def print_results(self):
        """Print test results"""
        print("\n" + "=" * 80)
        print("TEST RESULTS")
        print("=" * 80)
        print(f"\nTotal Tests:  {self.results['total_tests']}")
        print(f"Passed:       {self.results['passed_tests']} ✅")
        print(f"Failed:       {self.results['failed_tests']} ❌")

        if self.results['total_tests'] > 0:
            pass_rate = (self.results['passed_tests'] / self.results['total_tests'] * 100)
            print(f"Pass Rate:    {pass_rate:.1f}%")

        if self.results['errors']:
            print("\n" + "-" * 80)
            print("ERROR DETAILS:")
            print("-" * 80)
            for i, error in enumerate(self.results['errors'], 1):
                print(f"\n{i}. {error['test']}")
                print(f"   {error['error']}")

        print("\n" + "=" * 80)
        if self.results['failed_tests'] == 0:
            print("✅ ALL TESTS PASSED - PHASE 3 COMPONENTS WORKING!")
        elif pass_rate >= 80:
            print("⚠️  MOST TESTS PASSED - REVIEW FAILURES")
        else:
            print("❌ MULTIPLE FAILURES - NEEDS FIXING")
        print("=" * 80 + "\n")


def main():
    """Run tests"""
    suite = TestPhase3()
    suite.run_all_tests()

    sys.exit(0 if suite.results['failed_tests'] == 0 else 1)


if __name__ == '__main__':
    main()
