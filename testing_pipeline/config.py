"""
Testing Pipeline Configuration
Centralized configuration for all testing components
"""

import os
from pathlib import Path
from typing import Dict, List

# Base paths
BASE_DIR = Path(__file__).parent.parent
TESTING_DIR = BASE_DIR / "testing_pipeline"
USER_DATA_DIR = BASE_DIR / "user_data"
DATA_DIR = USER_DATA_DIR / "data" / "binance"
STRATEGIES_DIR = BASE_DIR / "strategies" / "repository"
CONFIG_DIR = BASE_DIR / "config"

# Ensure directories exist
DATA_DIR.mkdir(parents=True, exist_ok=True)
(USER_DATA_DIR / "backtest_results").mkdir(parents=True, exist_ok=True)

# Database configuration
DB_CONFIG = {
    'host': os.getenv('POSTGRES_HOST', 'localhost'),
    'port': int(os.getenv('POSTGRES_PORT', 5434)),
    'database': os.getenv('POSTGRES_DB', 'swarm_db'),
    'user': os.getenv('POSTGRES_USER', 'swarm_user'),
    'password': os.getenv('POSTGRES_PASSWORD', 'changeme')
}

# Data download configuration
DATA_CONFIG = {
    'exchange': 'binance',
    'pairs': [
        'BTC/USDT',
        'ETH/USDT',
        'BNB/USDT',
        'SOL/USDT',
        'ADA/USDT',
        'DOT/USDT'
    ],
    'timeframes': ['5m', '15m', '1h'],
    'lookback_days': 90,
    'update_existing': True,
    'validate_data': True
}

# Backtest configuration
BACKTEST_CONFIG = {
    'parallel_workers': 4,
    'timeout_minutes': 30,
    'retry_attempts': 2,
    'starting_balance': 10000,
    'stake_amount': 1000,
    'stake_currency': 'USDT',
    'fee': 0.001,
    'dry_run_wallet': 10000,
    'max_open_trades': 3
}

# Hyperopt configuration
HYPEROPT_CONFIG = {
    'enabled': True,
    'epochs': 500,
    'min_trades': 50,
    'objective': 'SharpeHyperOptLoss',
    'parallel_jobs': 4,
    'spaces': ['buy', 'sell', 'roi', 'stoploss', 'trailing'],
    'only_top_strategies': True,
    'top_count': 3,
    'loss_functions': {
        'sharpe': 'SharpeHyperOptLoss',
        'sortino': 'SortinoHyperOptLoss',
        'profit': 'OnlyProfitHyperOptLoss',
        'drawdown': 'MaxDrawDownHyperOptLoss'
    }
}

# Market regime detection configuration
REGIME_CONFIG = {
    'enabled': True,
    'regimes': [
        'trending_bull',
        'trending_bear',
        'ranging',
        'volatile_bull',
        'volatile_bear',
        'choppy'
    ],
    'indicators': {
        'adx_period': 14,
        'adx_trend_threshold': 25,
        'adx_weak_threshold': 20,
        'ema_period': 200,
        'atr_period': 14,
        'volatility_lookback': 30
    }
}

# Strategy ranking configuration
RANKING_CONFIG = {
    'weights': {
        'total_profit': 0.20,
        'sharpe_ratio': 0.20,
        'max_drawdown': 0.15,
        'win_rate': 0.10,
        'profit_factor': 0.10,
        'avg_trade_duration': 0.05,
        'trade_count': 0.05,
        'regime_versatility': 0.10,
        'stability': 0.05
    },
    'min_trades_for_ranking': 30,
    'min_sharpe_ratio': 0.5,
    'max_drawdown_threshold': 0.25
}

# Telegram notifications
TELEGRAM_CONFIG = {
    'enabled': os.getenv('TELEGRAM_ENABLED', 'true').lower() == 'true',
    'bot_token': os.getenv('TELEGRAM_BOT_TOKEN', ''),
    'chat_id': os.getenv('TELEGRAM_CHAT_ID', ''),
    'notify_on_start': True,
    'notify_on_completion': True,
    'notify_on_failure': True,
    'notify_on_milestone': True,
    'include_summary': True,
    'include_charts': False  # Future: attach performance charts
}

# Logging configuration
LOGGING_CONFIG = {
    'version': 1,
    'disable_existing_loggers': False,
    'formatters': {
        'standard': {
            'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
        },
        'detailed': {
            'format': '%(asctime)s [%(levelname)s] %(name)s - %(filename)s:%(lineno)d - %(message)s'
        }
    },
    'handlers': {
        'console': {
            'class': 'logging.StreamHandler',
            'formatter': 'standard',
            'level': 'INFO'
        },
        'file': {
            'class': 'logging.FileHandler',
            'filename': str(BASE_DIR / 'logs' / 'testing_pipeline.log'),
            'formatter': 'detailed',
            'level': 'DEBUG'
        }
    },
    'loggers': {
        'testing_pipeline': {
            'handlers': ['console', 'file'],
            'level': 'DEBUG',
            'propagate': False
        }
    }
}

# Freqtrade paths
FREQTRADE_BINARY = os.getenv('FREQTRADE_BINARY', 'freqtrade')
FREQTRADE_CONFIG_BACKTEST = CONFIG_DIR / "freqtrade_backtest.json"

# Strategy mapping
STRATEGY_TIMEFRAME_MAP = {
    'BinHV45': '1m',
    'BigZ04': '5m',
    'BigZ07': '5m',
    'MultiMA_TSL': '5m',
    'NostalgiaForInfinityX7': '5m',
    'NostalgiaForInfinityX5': '5m'
}

# Performance thresholds
PERFORMANCE_THRESHOLDS = {
    'min_sharpe': 0.5,
    'min_win_rate': 0.45,
    'max_drawdown': 0.20,
    'min_profit_factor': 1.2,
    'min_trades': 30,
    'max_avg_duration_hours': 48
}

# Orchestrator configuration
ORCHESTRATOR_CONFIG = {
    'max_retries': 3,
    'retry_delay_seconds': 60,
    'continue_on_failure': True,
    'save_partial_results': True,
    'steps': [
        'download_data',
        'run_backtests',
        'analyze_performance',
        'detect_regimes',
        'calculate_regime_performance',
        'run_hyperopt',
        'update_rankings',
        'generate_report',
        'send_notification'
    ],
    'critical_steps': [
        'download_data',
        'run_backtests'
    ]
}

# Pipeline run tracking
PIPELINE_CONFIG = {
    'run_id_format': 'pipeline_%Y%m%d_%H%M%S',
    'keep_last_n_runs': 10,
    'compress_old_results': True,
    'backup_database': True
}
