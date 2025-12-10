"""
Custom RPC Package for AI Swarm Trading Bot

This package contains enhanced RPC handlers that extend Freqtrade's
default functionality with custom commands and detailed information display.
"""

from .enhanced_telegram import EnhancedTelegram

__all__ = ['EnhancedTelegram']
__version__ = '1.0.0'
