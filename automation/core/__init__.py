"""
Core automation components for AI Swarm Trading Bot

This package contains the fundamental building blocks for automated
backtesting, optimization, and parameter management.
"""

from .data_manager import DataManager
from .backtest_engine import BacktestEngine
from .parameter_manager import ParameterManager

__all__ = ['DataManager', 'BacktestEngine', 'ParameterManager']
__version__ = '1.0.0'
