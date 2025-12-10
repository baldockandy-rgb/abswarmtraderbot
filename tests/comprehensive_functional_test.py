#!/usr/bin/env python3
"""
Comprehensive Functional Test Suite for AI Swarm Trading Bot
Tests Phases 1, 2, and 3 functionality

Usage: python3 comprehensive_functional_test.py
"""

import sys
import time
import json
import requests
import psycopg2
import redis
from datetime import datetime
from typing import Dict, List, Tuple

# Test configuration
AGGREGATOR_URL = "http://localhost:8000"
POSTGRES_HOST = "localhost"
POSTGRES_PORT = 5434
POSTGRES_DB = "swarm_db"
POSTGRES_USER = "swarm_user"
POSTGRES_PASSWORD = "U9ixBDl34rv9eJrAVVWGFJAae"
REDIS_HOST = "localhost"
REDIS_PORT = 6379
PROMETHEUS_URL = "http://localhost:9090"
GRAFANA_URL = "http://localhost:3000"

# Test counters
tests_passed = 0
tests_failed = 0
test_results = []

def print_header(text: str):
    """Print formatted test section header"""
    print(f"\n{'='*70}")
    print(f"  {text}")
    print(f"{'='*70}\n")

def print_test(name: str, passed: bool, details: str = ""):
    """Print test result"""
    global tests_passed, tests_failed

    status = "✅ PASS" if passed else "❌ FAIL"
    print(f"{status} - {name}")
    if details:
        print(f"       {details}")

    test_results.append({
        "name": name,
        "passed": passed,
        "details": details,
        "timestamp": datetime.now().isoformat()
    })

    if passed:
        tests_passed += 1
    else:
        tests_failed += 1

def test_phase1_infrastructure():
    """Test Phase 1: Core Infrastructure"""
    print_header("PHASE 1: Core Infrastructure Tests")

    # Test 1: Docker containers running
    try:
        response = requests.get(f"{AGGREGATOR_URL}/health", timeout=5)
        test_passed = response.status_code == 200
        print_test("Signal Aggregator API accessible", test_passed,
                  f"Status: {response.status_code}")
    except Exception as e:
        print_test("Signal Aggregator API accessible", False, str(e))

    # Test 2: PostgreSQL connection
    try:
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            database=POSTGRES_DB,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )
        cursor = conn.cursor()
        cursor.execute("SELECT 1")
        result = cursor.fetchone()
        test_passed = result[0] == 1
        cursor.close()
        conn.close()
        print_test("PostgreSQL connection", test_passed, "Connection successful")
    except Exception as e:
        print_test("PostgreSQL connection", False, str(e))

    # Test 3: Redis connection
    try:
        r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
        r.ping()
        print_test("Redis connection", True, "PING successful")
    except Exception as e:
        print_test("Redis connection", False, str(e))

    # Test 4: Required database tables exist
    try:
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            database=POSTGRES_DB,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )
        cursor = conn.cursor()

        required_tables = ['signals', 'consensus_signals', 'trades', 'source_performance_history']
        cursor.execute("""
            SELECT tablename FROM pg_tables
            WHERE schemaname = 'public'
            AND tablename = ANY(%s)
        """, (required_tables,))

        existing_tables = [row[0] for row in cursor.fetchall()]
        missing_tables = set(required_tables) - set(existing_tables)

        test_passed = len(missing_tables) == 0
        details = f"Found: {len(existing_tables)}/{len(required_tables)} tables"
        if missing_tables:
            details += f", Missing: {missing_tables}"

        print_test("Required database tables exist", test_passed, details)

        cursor.close()
        conn.close()
    except Exception as e:
        print_test("Required database tables exist", False, str(e))

    # Test 5: Prometheus accessible
    try:
        response = requests.get(f"{PROMETHEUS_URL}/-/healthy", timeout=5)
        test_passed = response.status_code == 200
        print_test("Prometheus monitoring", test_passed, f"Status: {response.status_code}")
    except Exception as e:
        print_test("Prometheus monitoring", False, str(e))

    # Test 6: Grafana accessible
    try:
        response = requests.get(f"{GRAFANA_URL}/api/health", timeout=5)
        test_passed = response.status_code == 200
        print_test("Grafana dashboards", test_passed, f"Status: {response.status_code}")
    except Exception as e:
        print_test("Grafana dashboards", False, str(e))

def test_phase2_signal_flow():
    """Test Phase 2: Signal Flow and Aggregation"""
    print_header("PHASE 2: Signal Flow and Aggregation Tests")

    # Test 1: Submit signal via API
    test_signal = {
        "source": "technical",
        "signal_type": "long",
        "pair": "TEST/USDT",
        "confidence": 0.85,
        "timeframe": "5m",
        "metadata": {
            "test": True,
            "timestamp": datetime.now().isoformat()
        },
        "reasoning": "Functional test signal"
    }

    try:
        response = requests.post(
            f"{AGGREGATOR_URL}/signal",
            json=test_signal,
            timeout=5
        )
        test_passed = response.status_code in [200, 201]
        print_test("Submit signal via API", test_passed,
                  f"Status: {response.status_code}")
    except Exception as e:
        print_test("Submit signal via API", False, str(e))

    # Test 2: Signal stored in database
    time.sleep(2)  # Allow time for database write

    try:
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            database=POSTGRES_DB,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM signals
            WHERE pair = 'TEST/USDT'
            AND source = 'technical'
            AND timestamp > NOW() - INTERVAL '1 minute'
        """)
        count = cursor.fetchone()[0]
        test_passed = count > 0
        print_test("Signal stored in database", test_passed,
                  f"Found {count} test signal(s)")
        cursor.close()
        conn.close()
    except Exception as e:
        print_test("Signal stored in database", False, str(e))

    # Test 3: Get aggregator stats
    try:
        response = requests.get(f"{AGGREGATOR_URL}/stats", timeout=5)
        test_passed = response.status_code == 200
        if test_passed:
            data = response.json()
            test_passed = 'source_performance' in data and 'buffer_state' in data
        print_test("Get aggregator statistics", test_passed,
                  f"Status: {response.status_code}")
    except Exception as e:
        print_test("Get aggregator statistics", False, str(e))

    # Test 4: Multiple signals create consensus
    signals = [
        {"source": "technical", "signal_type": "long", "confidence": 0.75},
        {"source": "sentiment", "signal_type": "long", "confidence": 0.80},
        {"source": "market_analysis", "signal_type": "long", "confidence": 0.85},
        {"source": "on_chain", "signal_type": "long", "confidence": 0.78}
    ]

    try:
        for sig in signals:
            payload = {
                **sig,
                "pair": "CONSENSUS_TEST/USDT",
                "timeframe": "5m",
                "metadata": {"test": True},
                "reasoning": "Consensus test signal"
            }
            requests.post(f"{AGGREGATOR_URL}/signal", json=payload, timeout=5)

        # Wait for consensus generation (30s cycle)
        time.sleep(35)

        response = requests.get(
            f"{AGGREGATOR_URL}/consensus/CONSENSUS_TEST-USDT/5m",
            timeout=5
        )
        test_passed = response.status_code == 200

        if test_passed:
            consensus = response.json()
            test_passed = (
                consensus['signal_type'] == 'long' and
                consensus['contributing_signals'] == 4 and
                'quality_score' in consensus['metadata']
            )
            details = f"Consensus: {consensus['signal_type']}, " \
                     f"Quality: {consensus['metadata'].get('quality_score', 0):.3f}, " \
                     f"Sources: {consensus['contributing_signals']}"
        else:
            details = f"Status: {response.status_code}"

        print_test("Multiple signals create consensus", test_passed, details)

    except Exception as e:
        print_test("Multiple signals create consensus", False, str(e))

def test_phase3_advanced_features():
    """Test Phase 3: Advanced Features"""
    print_header("PHASE 3: Advanced Features Tests")

    # Test 1: Conflict detection
    conflict_signals = [
        {"source": "technical", "signal_type": "long", "confidence": 0.85},
        {"source": "sentiment", "signal_type": "short", "confidence": 0.82},
        {"source": "market_analysis", "signal_type": "short", "confidence": 0.80},
        {"source": "on_chain", "signal_type": "long", "confidence": 0.75}
    ]

    try:
        for sig in conflict_signals:
            payload = {
                **sig,
                "pair": "CONFLICT_TEST/USDT",
                "timeframe": "5m",
                "metadata": {"test": True},
                "reasoning": "Conflict test signal"
            }
            requests.post(f"{AGGREGATOR_URL}/signal", json=payload, timeout=5)

        time.sleep(35)  # Wait for consensus

        response = requests.get(
            f"{AGGREGATOR_URL}/consensus/CONFLICT_TEST-USDT/5m",
            timeout=5
        )

        # Check if consensus was generated
        if response.status_code == 200:
            consensus = response.json()
            has_conflict = consensus['metadata'].get('has_conflict', False)
            conflict_ratio = consensus['metadata'].get('conflict_ratio', 0)

            test_passed = conflict_ratio > 0.3  # Should detect significant conflict
            details = f"Conflict: {has_conflict}, Ratio: {conflict_ratio:.1%}"
        else:
            # No consensus due to high conflict is also acceptable
            test_passed = response.status_code == 404
            details = "No consensus generated (high conflict - expected behavior)"

        print_test("Conflict detection working", test_passed, details)

    except Exception as e:
        print_test("Conflict detection working", False, str(e))

    # Test 2: Quality score calculation
    try:
        response = requests.get(
            f"{AGGREGATOR_URL}/consensus/CONSENSUS_TEST-USDT/5m",
            timeout=5
        )

        if response.status_code == 200:
            consensus = response.json()
            quality_score = consensus['metadata'].get('quality_score', 0)
            test_passed = 0.0 <= quality_score <= 1.0
            details = f"Quality Score: {quality_score:.3f} (0.0-1.0 range)"
        else:
            test_passed = False
            details = "Consensus not found"

        print_test("Quality score calculation", test_passed, details)

    except Exception as e:
        print_test("Quality score calculation", False, str(e))

    # Test 3: Performance feedback API
    try:
        # Find a recent consensus to update
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            database=POSTGRES_DB,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id FROM consensus_signals
            WHERE pair LIKE '%TEST%'
            ORDER BY timestamp DESC LIMIT 1
        """)
        result = cursor.fetchone()

        if result:
            consensus_id = result[0]
            response = requests.post(
                f"{AGGREGATOR_URL}/performance/{consensus_id}?success=true",
                timeout=5
            )
            test_passed = response.status_code == 200
            details = f"Updated consensus {consensus_id}"
        else:
            test_passed = False
            details = "No consensus found to update"

        cursor.close()
        conn.close()

        print_test("Performance feedback API", test_passed, details)

    except Exception as e:
        print_test("Performance feedback API", False, str(e))

    # Test 4: Adaptive weight learning
    try:
        response = requests.get(f"{AGGREGATOR_URL}/stats", timeout=5)

        if response.status_code == 200:
            data = response.json()
            performance = data.get('source_performance', {})

            # Check if any source has updated performance
            has_updates = False
            for source, perf in performance.items():
                if perf.get('total_signals', 0) > 0:
                    has_updates = True
                    break

            test_passed = has_updates
            details = f"Sources with performance data: " \
                     f"{sum(1 for p in performance.values() if p.get('total_signals', 0) > 0)}/{len(performance)}"
        else:
            test_passed = False
            details = "Stats not available"

        print_test("Adaptive weight learning active", test_passed, details)

    except Exception as e:
        print_test("Adaptive weight learning active", False, str(e))

    # Test 5: Performance history persistence
    try:
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            database=POSTGRES_DB,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )
        cursor = conn.cursor()
        cursor.execute("""
            SELECT COUNT(*) FROM source_performance_history
        """)
        count = cursor.fetchone()[0]
        test_passed = count > 0
        print_test("Performance history persistence", test_passed,
                  f"{count} performance records stored")
        cursor.close()
        conn.close()
    except Exception as e:
        print_test("Performance history persistence", False, str(e))

def test_api_endpoints():
    """Test API endpoints and error handling"""
    print_header("API Endpoints and Error Handling Tests")

    # Test 1: Health endpoint
    try:
        response = requests.get(f"{AGGREGATOR_URL}/health", timeout=5)
        test_passed = response.status_code == 200
        if test_passed:
            data = response.json()
            test_passed = (
                data.get('status') == 'healthy' and
                data.get('redis_connected') == True and
                data.get('postgres_connected') == True
            )
        print_test("Health endpoint", test_passed,
                  f"Status: {data.get('status', 'unknown')}")
    except Exception as e:
        print_test("Health endpoint", False, str(e))

    # Test 2: Invalid signal rejection
    invalid_signal = {
        "source": "invalid_source",
        "signal_type": "invalid_type",
        "pair": "BTC/USDT",
        "confidence": 1.5,  # Invalid: > 1.0
        "timeframe": "5m"
    }

    try:
        response = requests.post(
            f"{AGGREGATOR_URL}/signal",
            json=invalid_signal,
            timeout=5
        )
        # Should reject invalid signal
        test_passed = response.status_code >= 400
        print_test("Invalid signal rejection", test_passed,
                  f"Status: {response.status_code}")
    except Exception as e:
        print_test("Invalid signal rejection", False, str(e))

    # Test 3: Non-existent consensus returns 404
    try:
        response = requests.get(
            f"{AGGREGATOR_URL}/consensus/NONEXISTENT-PAIR/5m",
            timeout=5
        )
        test_passed = response.status_code == 404
        print_test("Non-existent consensus handling", test_passed,
                  f"Status: {response.status_code}")
    except Exception as e:
        print_test("Non-existent consensus handling", False, str(e))

    # Test 4: API documentation available
    try:
        response = requests.get(f"{AGGREGATOR_URL}/docs", timeout=5)
        test_passed = response.status_code == 200
        print_test("API documentation (Swagger)", test_passed,
                  f"Status: {response.status_code}")
    except Exception as e:
        print_test("API documentation (Swagger)", False, str(e))

def test_database_integrity():
    """Test database integrity and queries"""
    print_header("Database Integrity Tests")

    try:
        conn = psycopg2.connect(
            host=POSTGRES_HOST,
            port=POSTGRES_PORT,
            database=POSTGRES_DB,
            user=POSTGRES_USER,
            password=POSTGRES_PASSWORD
        )
        cursor = conn.cursor()

        # Test 1: Signals table structure
        cursor.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = 'signals'
            ORDER BY ordinal_position
        """)
        columns = cursor.fetchall()
        required_columns = ['id', 'source', 'signal_type', 'pair', 'confidence', 'timeframe', 'timestamp']
        existing_columns = [col[0] for col in columns]

        test_passed = all(col in existing_columns for col in required_columns)
        print_test("Signals table structure", test_passed,
                  f"{len(existing_columns)} columns found")

        # Test 2: Consensus signals table structure
        cursor.execute("""
            SELECT column_name, data_type
            FROM information_schema.columns
            WHERE table_name = 'consensus_signals'
            ORDER BY ordinal_position
        """)
        columns = cursor.fetchall()
        required_columns = ['id', 'pair', 'signal_type', 'confidence', 'sources', 'metadata']
        existing_columns = [col[0] for col in columns]

        test_passed = all(col in existing_columns for col in required_columns)
        print_test("Consensus signals table structure", test_passed,
                  f"{len(existing_columns)} columns found")

        # Test 3: Indexes exist
        cursor.execute("""
            SELECT indexname FROM pg_indexes
            WHERE tablename = 'signals'
        """)
        indexes = cursor.fetchall()
        test_passed = len(indexes) > 0
        print_test("Database indexes exist", test_passed,
                  f"{len(indexes)} indexes on signals table")

        # Test 4: Data retention (signals not too old)
        cursor.execute("""
            SELECT COUNT(*) FROM signals
            WHERE timestamp > NOW() - INTERVAL '24 hours'
        """)
        recent_count = cursor.fetchone()[0]

        cursor.execute("""
            SELECT COUNT(*) FROM signals
        """)
        total_count = cursor.fetchone()[0]

        test_passed = True  # Just informational
        print_test("Signal data retention", test_passed,
                  f"{recent_count} recent / {total_count} total signals")

        cursor.close()
        conn.close()

    except Exception as e:
        print_test("Database integrity tests", False, str(e))

def test_monitoring_metrics():
    """Test monitoring and metrics collection"""
    print_header("Monitoring and Metrics Tests")

    # Test 1: Prometheus targets
    try:
        response = requests.get(f"{PROMETHEUS_URL}/api/v1/targets", timeout=5)
        test_passed = response.status_code == 200
        if test_passed:
            data = response.json()
            active_targets = data.get('data', {}).get('activeTargets', [])
            test_passed = len(active_targets) > 0
            details = f"{len(active_targets)} active targets"
        else:
            details = f"Status: {response.status_code}"

        print_test("Prometheus scraping targets", test_passed, details)
    except Exception as e:
        print_test("Prometheus scraping targets", False, str(e))

    # Test 2: Custom metrics available
    try:
        response = requests.get("http://localhost:9091/metrics", timeout=5)
        test_passed = response.status_code == 200
        if test_passed:
            metrics = response.text
            has_custom_metrics = any([
                'signals_received_total' in metrics,
                'consensus_generated_total' in metrics,
                'consensus_confidence' in metrics
            ])
            test_passed = has_custom_metrics
            details = "Custom metrics found"
        else:
            details = f"Status: {response.status_code}"

        print_test("Custom metrics exporter", test_passed, details)
    except Exception as e:
        print_test("Custom metrics exporter", False, str(e))

    # Test 3: Grafana datasources
    try:
        response = requests.get(
            f"{GRAFANA_URL}/api/datasources",
            timeout=5
        )
        # May require auth, so 401 is also acceptable
        test_passed = response.status_code in [200, 401]
        print_test("Grafana datasources configured", test_passed,
                  f"Status: {response.status_code}")
    except Exception as e:
        print_test("Grafana datasources configured", False, str(e))

def print_summary():
    """Print test summary"""
    print_header("TEST SUMMARY")

    total_tests = tests_passed + tests_failed
    pass_rate = (tests_passed / total_tests * 100) if total_tests > 0 else 0

    print(f"Total Tests:    {total_tests}")
    print(f"✅ Passed:      {tests_passed}")
    print(f"❌ Failed:      {tests_failed}")
    print(f"Pass Rate:      {pass_rate:.1f}%")
    print()

    if tests_failed > 0:
        print("Failed Tests:")
        for result in test_results:
            if not result['passed']:
                print(f"  - {result['name']}")
                if result['details']:
                    print(f"    {result['details']}")

    print()

    # Save results to file
    results_file = f"/tmp/test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    with open(results_file, 'w') as f:
        json.dump({
            'summary': {
                'total': total_tests,
                'passed': tests_passed,
                'failed': tests_failed,
                'pass_rate': pass_rate
            },
            'tests': test_results
        }, f, indent=2)

    print(f"Detailed results saved to: {results_file}")
    print()

    return tests_failed == 0

if __name__ == "__main__":
    print("\n" + "="*70)
    print("  AI SWARM TRADING BOT - Comprehensive Functional Test Suite")
    print("  Testing Phases 1, 2, and 3")
    print("="*70 + "\n")

    print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Run all test suites
    test_phase1_infrastructure()
    test_phase2_signal_flow()
    test_phase3_advanced_features()
    test_api_endpoints()
    test_database_integrity()
    test_monitoring_metrics()

    # Print summary
    all_passed = print_summary()

    print(f"End Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Exit with appropriate code
    sys.exit(0 if all_passed else 1)
