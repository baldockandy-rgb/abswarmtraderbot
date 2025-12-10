#!/usr/bin/env python3
"""
Comprehensive Backtesting Runner for AI Swarm Trading Bot
Downloads data and runs backtests with detailed reporting
"""

import os
import sys
import json
import subprocess
from datetime import datetime, timedelta
from pathlib import Path

# Paths
VENV_FREQTRADE = "./venv/bin/freqtrade"
STRATEGY_FILE = "strategies/AISwarmStrategy.py"
CONFIG_FILE = "backtesting/backtest_config.json"
DATA_DIR = "backtesting/data"
RESULTS_DIR = "backtesting/results"

# Backtest parameters
PAIRS = [
    "BTC/USDT:USDT",
    "ETH/USDT:USDT",
    "SOL/USDT:USDT",
    "BNB/USDT:USDT",
    "XRP/USDT:USDT"
]

TIMEFRAME = "5m"
DAYS_HISTORY = 30
STAKE_AMOUNT = 100

def run_command(cmd, description):
    """Run a command and handle output"""
    print(f"\n{'='*70}")
    print(f"🔄 {description}")
    print(f"{'='*70}")
    print(f"Command: {' '.join(cmd)}\n")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=1800  # 30 minute timeout
        )

        print(result.stdout)

        if result.returncode != 0:
            print(f"❌ ERROR:")
            print(result.stderr)
            return False
        else:
            print(f"✅ {description} completed successfully")
            return True

    except subprocess.TimeoutExpired:
        print(f"❌ ERROR: Command timed out after 30 minutes")
        return False
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

def download_data():
    """Download historical data for backtesting"""
    # Create data directory
    Path(DATA_DIR).mkdir(parents=True, exist_ok=True)

    cmd = [
        VENV_FREQTRADE,
        "download-data",
        "--exchange", "binance",
        "--pairs", *PAIRS,
        "--timeframes", TIMEFRAME,
        "--days", str(DAYS_HISTORY),
        "--datadir", DATA_DIR,
        "--config", CONFIG_FILE,
        "--trading-mode", "futures"  # Use futures for backtesting
    ]

    return run_command(cmd, f"Downloading {DAYS_HISTORY} days of data for {len(PAIRS)} pairs")

def run_backtest():
    """Run the backtest"""
    # Create results directory
    Path(RESULTS_DIR).mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    results_file = f"{RESULTS_DIR}/backtest_{timestamp}.json"

    # Calculate date range for timerange
    end_date = datetime.now()
    start_date = end_date - timedelta(days=DAYS_HISTORY)
    timerange = f"{start_date.strftime('%Y%m%d')}-{end_date.strftime('%Y%m%d')}"

    cmd = [
        VENV_FREQTRADE,
        "backtesting",
        "--config", CONFIG_FILE,
        "--strategy", "AISwarmStrategy",
        "--strategy-path", "strategies",
        "--datadir", DATA_DIR,
        "--timeframe", TIMEFRAME,
        "--timerange", timerange,
        "--export", "trades",
        "--export-filename", results_file,
        "--breakdown", "day",
        "--cache", "none"  # Don't use cache for fresh results
    ]

    success = run_command(cmd, "Running backtest with AISwarmStrategy")

    if success:
        print(f"\n📊 Results saved to: {results_file}")

    return success

def run_backtest_plot():
    """Generate backtest plots"""
    cmd = [
        VENV_FREQTRADE,
        "plot-dataframe",
        "--config", CONFIG_FILE,
        "--strategy", "AISwarmStrategy",
        "--strategy-path", "strategies",
        "--datadir", DATA_DIR,
        "--timeframe", TIMEFRAME,
        "--pairs", PAIRS[0],  # Plot only BTC/USDT for now
        "--indicators1", "ema20,ema50",
        "--indicators2", "rsi,macd"
    ]

    return run_command(cmd, "Generating backtest plots")

def print_summary():
    """Print backtest summary"""
    print(f"\n{'='*70}")
    print("📊 BACKTESTING SUMMARY")
    print(f"{'='*70}")
    print(f"Strategy: AISwarmStrategy")
    print(f"Pairs: {', '.join(PAIRS)}")
    print(f"Timeframe: {TIMEFRAME}")
    print(f"History: {DAYS_HISTORY} days")
    print(f"Stake Amount: ${STAKE_AMOUNT}")
    print(f"Results Directory: {RESULTS_DIR}")
    print(f"{'='*70}\n")

if __name__ == "__main__":
    print("="*70)
    print("🧪 AI SWARM TRADING BOT - COMPREHENSIVE BACKTESTING")
    print("="*70)
    print(f"Started: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")

    # Step 1: Download data
    if not download_data():
        print("\n❌ Data download failed. Exiting.")
        sys.exit(1)

    # Step 2: Run backtest
    if not run_backtest():
        print("\n❌ Backtest failed. Exiting.")
        sys.exit(1)

    # Step 3: Optional - Generate plots (may fail if plotly not installed)
    print("\n📈 Attempting to generate plots (optional)...")
    run_backtest_plot()  # Don't fail if this doesn't work

    # Print summary
    print_summary()

    print(f"Completed: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*70)
    print("✅ BACKTESTING COMPLETE")
    print("="*70)
    print("\n💡 Next Steps:")
    print("1. Review results in backtesting/results/ directory")
    print("2. Check key metrics: win rate, profit factor, Sharpe ratio")
    print("3. If results are good (>50% win rate, >0 total profit):")
    print("   - Proceed to paper trading for 24-72 hours")
    print("   - Monitor quality scores and conflict ratios")
    print("4. Only after successful paper trading, consider live deployment")
    print("="*70)
