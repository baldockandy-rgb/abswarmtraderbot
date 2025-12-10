#!/usr/bin/env python3
"""
Test script for core automation components

Verifies that all core classes can be imported and basic
functionality works correctly.
"""

import sys
import json
from pathlib import Path

# Add automation directory to path
sys.path.insert(0, str(Path(__file__).parent))

# Import our modules
from core.logger import setup_logging, get_logger
from core.data_manager import DataManager
from core.backtest_engine import BacktestEngine
from core.parameter_manager import ParameterManager


def test_logging():
    """Test logging setup"""
    print("🧪 Testing logging system...")

    logger = setup_logging(log_level="DEBUG", console_output=False)
    test_logger = get_logger(__name__)

    test_logger.debug("Debug test message")
    test_logger.info("Info test message")
    test_logger.warning("Warning test message")

    print("✅ Logging system works")
    return True


def test_data_manager():
    """Test DataManager"""
    print("\n🧪 Testing DataManager...")

    try:
        dm = DataManager()

        # Test data coverage check
        coverage = dm.get_data_coverage("BNB/USDT:USDT", "5m")
        print(f"   Data coverage: {json.dumps(coverage, indent=2)}")

        if coverage.get("exists"):
            print("✅ DataManager works - data found")
        else:
            print("⚠️  DataManager works - no data found (this is OK)")

        return True

    except Exception as e:
        print(f"❌ DataManager error: {e}")
        return False


def test_backtest_engine():
    """Test BacktestEngine"""
    print("\n🧪 Testing BacktestEngine...")

    try:
        be = BacktestEngine()

        # Test metric calculation (with dummy data)
        dummy_results = {
            "total_trades": 6,
            "winning_trades": 6,
            "losing_trades": 0,
            "total_profit_pct": 2.03,
            "avg_profit_pct": 9.06,
            "sharpe": 1.55,
            "sortino": 2.0,
            "calmar": 1.2,
            "max_drawdown_pct": 0.0,
            "avg_duration_minutes": 38,
            "trades_per_day": 0.069
        }

        metrics = be.calculate_metrics(dummy_results)
        print(f"   Calculated metrics: {len(metrics)} metrics")
        print(f"   Win rate: {metrics.get('win_rate', 0)*100:.1f}%")

        print("✅ BacktestEngine works")
        return True

    except Exception as e:
        print(f"❌ BacktestEngine error: {e}")
        return False


def test_parameter_manager():
    """Test ParameterManager"""
    print("\n🧪 Testing ParameterManager...")

    try:
        pm = ParameterManager()

        # Test loading current parameters
        params = pm.get_current_params("NostalgiaForInfinityX7")

        if params:
            print(f"   Loaded parameters: {list(params.get('params', {}).keys())}")
            print("✅ ParameterManager works - parameters loaded")
        else:
            print("⚠️  ParameterManager works - no parameters found (this is OK)")

        # Test parameter comparison
        dummy_params1 = {"params": {"roi": {"0": 0.15}, "stoploss": {"stoploss": -0.03}}}
        dummy_params2 = {"params": {"roi": {"0": 0.20}, "stoploss": {"stoploss": -0.03}}}

        comparison = pm.compare_params(dummy_params1, dummy_params2)
        print(f"   Parameter comparison: {len(comparison['changed'])} changed")

        return True

    except Exception as e:
        print(f"❌ ParameterManager error: {e}")
        return False


def main():
    """Run all tests"""
    print("=" * 60)
    print("AUTOMATION SYSTEM - CORE COMPONENT TESTS")
    print("=" * 60)

    results = []

    # Run tests
    results.append(("Logging", test_logging()))
    results.append(("DataManager", test_data_manager()))
    results.append(("BacktestEngine", test_backtest_engine()))
    results.append(("ParameterManager", test_parameter_manager()))

    # Summary
    print("\n" + "=" * 60)
    print("TEST SUMMARY")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✅ PASS" if result else "❌ FAIL"
        print(f"{name:20s}: {status}")

    print(f"\n{passed}/{total} tests passed")

    if passed == total:
        print("\n🎉 All core components working correctly!")
        return 0
    else:
        print("\n⚠️  Some tests failed - check errors above")
        return 1


if __name__ == "__main__":
    sys.exit(main())
