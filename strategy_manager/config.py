"""
Configuration for Strategy Repository Manager
"""

import os
from pathlib import Path
from typing import Dict, List

# Base paths
BASE_DIR = Path(__file__).parent.parent
# Use /strategies if it exists (mounted volume in Docker), otherwise use relative path
STRATEGIES_DIR = Path("/strategies") if Path("/strategies").exists() else (BASE_DIR / "strategies")
REPO_DIR = STRATEGIES_DIR / "repository"
OPTIMIZED_DIR = STRATEGIES_DIR / "optimized"
DESCRIPTIONS_DIR = STRATEGIES_DIR / "descriptions"
ACTIVE_DIR = STRATEGIES_DIR / "active"

# Database configuration
# Load environment variables
from dotenv import load_dotenv
load_dotenv()

DB_CONFIG = {
    "host": os.getenv("POSTGRES_HOST", "postgres"),  # Docker service name
    "port": int(os.getenv("POSTGRES_PORT", "5432")),  # Internal port when in Docker
    "database": os.getenv("POSTGRES_DB", "swarm_db"),
    "user": os.getenv("POSTGRES_USER", "swarm_user"),
    "password": os.getenv("POSTGRES_PASSWORD")
}

# GitHub configuration
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN", None)  # Optional, for higher rate limits

# Strategy repository definitions
STRATEGY_REPOS: List[Dict] = [
    {
        "name": "NostalgiaForInfinityX7",
        "display_name": "Nostalgia For Infinity X7",
        "repo": "iterativv/NostalgiaForInfinity",
        "file_path": "NostalgiaForInfinityX7.py",
        "category": "hybrid",
        "description": "Multi-timeframe adaptive strategy with extensive indicator analysis (latest version)"
    },
    {
        "name": "BinHV45",
        "display_name": "BinH Volume 45",
        "repo": "freqtrade/freqtrade-strategies",
        "file_path": "user_data/strategies/berlinguyinca/BinHV45.py",
        "category": "scalping",
        "description": "Fast scalping strategy optimized for 1m timeframe"
    },
    {
        "name": "BigZ04",
        "display_name": "BigZ04",
        "repo": "i1ya/freqtrade-strategies",
        "file_path": "BigZ04/BigZ04.py",
        "category": "momentum",
        "description": "Momentum-based strategy with trailing stop loss"
    },
    {
        "name": "BigZ07",
        "display_name": "BigZ07",
        "repo": "i1ya/freqtrade-strategies",
        "file_path": "BigZ07/BigZ07.py",
        "category": "momentum",
        "description": "Updated BigZ strategy with improved entry/exit logic"
    },
    {
        "name": "MultiMA_TSL",
        "display_name": "Multi-MA TSL",
        "repo": "stash86/MultiMA_TSL",
        "file_path": "user_data/strategies/MultiMA_TSL.py",
        "category": "trend",
        "description": "Multiple moving average crossover with trailing stop loss"
    },
    {
        "name": "NostalgiaForInfinityX5",
        "display_name": "Nostalgia For Infinity X5",
        "repo": "iterativv/NostalgiaForInfinity",
        "file_path": "NostalgiaForInfinityX5.py",
        "category": "hybrid",
        "description": "Alternative version of NFI with different parameter tuning"
    }
]

# Telegram configuration
TELEGRAM_ENABLED = os.getenv("TELEGRAM_ENABLED", "true").lower() == "true"
TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN", "")
TELEGRAM_CHAT_ID = os.getenv("TELEGRAM_CHAT_ID", "")

# Logging
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")

# Validation settings
DANGEROUS_PATTERNS = [
    'os.system',
    'subprocess.call',
    'subprocess.run',
    'subprocess.Popen',
    'eval(',
    'exec(',
    '__import__',
    'compile(',
    'open(',  # File operations should be reviewed
    'file(',
    'input(',  # User input in strategies is suspicious
    'raw_input(',
]

# Required patterns for valid Freqtrade strategies
REQUIRED_PATTERNS = [
    'class',
    'IStrategy',
    'populate_indicators',
    'populate_entry_trend',
]

# Backtest settings (Phase 2)
BACKTEST_PAIRS = [
    'BTC/USDT',
    'ETH/USDT',
    'BNB/USDT',
    'SOL/USDT',
    'MATIC/USDT',
    'LINK/USDT',
    'AVAX/USDT'
]

BACKTEST_DAYS = 90
BACKTEST_TIMEFRAME = "5m"

# Ranking weights for composite score
RANKING_WEIGHTS = {
    "sharpe": 0.30,
    "win_rate": 0.20,
    "profit_factor": 0.30,
    "drawdown": 0.20  # Inverted: (1 - max_dd/100)
}
