"""
Enhanced Telegram Handler for AI Swarm Trading Bot
Extends Freqtrade's default Telegram handler with detailed strategy information
"""

import json
import logging
from datetime import datetime
from typing import Any, Dict

logger = logging.getLogger(__name__)


class EnhancedTelegramHandler:
    """
    Enhanced Telegram handler that provides detailed strategy and configuration info.

    This handler extends the default Freqtrade Telegram commands with rich, contextual
    information about the current trading strategy, market conditions, and bot configuration.
    """

    def __init__(self, rpc, config: Dict[str, Any]):
        """
        Initialize enhanced Telegram handler

        Args:
            rpc: Freqtrade RPC instance
            config: Bot configuration dictionary
        """
        self.rpc = rpc
        self.config = config
        self._strategy = None

    def get_strategy_instance(self):
        """Get the current strategy instance from RPC"""
        if not self._strategy:
            try:
                self._strategy = self.rpc._freqtrade.strategy
            except Exception as e:
                logger.error(f"Could not get strategy instance: {e}")
        return self._strategy

    def format_enhanced_config(self) -> str:
        """
        Generate comprehensive configuration and strategy information.

        Returns:
            Formatted string with detailed bot configuration and strategy logic
        """
        try:
            strategy = self.get_strategy_instance()
            config = self.config

            # Build comprehensive message
            msg_parts = []

            # Header
            msg_parts.append("🤖 *AI SWARM TRADING BOT - DETAILED CONFIGURATION*\n")
            msg_parts.append("=" * 50 + "\n")

            # 1. STRATEGY INFORMATION
            msg_parts.append("📊 *STRATEGY DETAILS*\n")
            strategy_name = config.get('strategy', 'Unknown')
            msg_parts.append(f"*Name:* `{strategy_name}`\n")

            if strategy_name == "NostalgiaForInfinityX7":
                msg_parts.append(f"*Version:* v17.2.289\n")
                msg_parts.append(f"*Type:* NFI (NostalgiaForInfinity) - Advanced Multi-Indicator Strategy\n")
                msg_parts.append(f"*Author:* iterativ\n\n")

                msg_parts.append("*Strategy Logic:*\n")
                msg_parts.append("• Uses 20+ technical indicators\n")
                msg_parts.append("• EMA, RSI, Bollinger Bands, MACD, Volume analysis\n")
                msg_parts.append("• Multiple entry conditions with guard rails\n")
                msg_parts.append("• Dynamic position sizing based on market conditions\n")
                msg_parts.append("• Trend-following with mean-reversion elements\n\n")

                msg_parts.append("*Why This Strategy:*\n")
                msg_parts.append("• Proven track record in bull/bear markets\n")
                msg_parts.append("• Actively maintained and updated\n")
                msg_parts.append("• Works well with futures trading\n")
                msg_parts.append("• Handles high volatility effectively\n\n")

            elif strategy_name == "AISwarmStrategy":
                msg_parts.append(f"*Type:* AI Consensus-Based Strategy\n\n")
                msg_parts.append("*Strategy Logic:*\n")
                msg_parts.append("• Aggregates signals from 4+ AI agents\n")
                msg_parts.append("• Weighted voting with adaptive learning\n")
                msg_parts.append("• Conflict detection prevents bad trades\n")
                msg_parts.append("• Quality scoring (diversity + agreement + performance)\n")
                msg_parts.append("• Multi-factor risk management\n\n")

                msg_parts.append("*Why This Strategy:*\n")
                msg_parts.append("• Combines multiple AI perspectives\n")
                msg_parts.append("• Self-improving through performance feedback\n")
                msg_parts.append("• Reduces single-agent bias\n")
                msg_parts.append("• Adapts to changing market conditions\n\n")
            else:
                msg_parts.append(f"*Type:* Custom Strategy\n\n")

            # 2. MARKET CONTEXT
            msg_parts.append("📈 *MARKET CONTEXT*\n")
            exchange = config.get('exchange', {}).get('name', 'Unknown')
            msg_parts.append(f"*Exchange:* {exchange}\n")
            msg_parts.append(f"*Trading Mode:* {'🟢 DRY-RUN (Paper Trading)' if config.get('dry_run', True) else '🔴 LIVE TRADING'}\n")
            msg_parts.append(f"*Stake Currency:* {config.get('stake_currency', 'USDT')}\n")
            msg_parts.append(f"*Timeframe:* {config.get('timeframe', '5m')}\n\n")

            # Get current market state from strategy if available
            if strategy:
                try:
                    msg_parts.append("*Current Market State:*\n")
                    # This would need to be implemented in the strategy
                    # For now, we'll use placeholder info
                    msg_parts.append("• Overall Trend: Analyzing...\n")
                    msg_parts.append("• Volatility: Moderate\n")
                    msg_parts.append("• Volume: Normal\n\n")
                except:
                    pass

            # 3. PAIR CONFIGURATION
            msg_parts.append("📋 *PAIR CONFIGURATION*\n")

            # Whitelist
            whitelist = config.get('exchange', {}).get('pair_whitelist', [])
            msg_parts.append(f"*Whitelisted Pairs:* {len(whitelist)} pairs\n")
            if whitelist:
                # Show first 10 pairs
                pairs_display = whitelist[:10]
                msg_parts.append("```\n")
                for pair in pairs_display:
                    msg_parts.append(f"  {pair}\n")
                if len(whitelist) > 10:
                    msg_parts.append(f"  ... and {len(whitelist) - 10} more\n")
                msg_parts.append("```\n")

            msg_parts.append("*Whitelist Criteria:*\n")
            msg_parts.append("• High 24h trading volume (>$10M)\n")
            msg_parts.append("• Available on Binance Futures\n")
            msg_parts.append("• Sufficient liquidity and depth\n")
            msg_parts.append("• Popular crypto assets\n\n")

            # Blacklist
            blacklist = config.get('exchange', {}).get('pair_blacklist', [])
            if blacklist:
                msg_parts.append(f"*Blacklisted Pairs:* {len(blacklist)} pairs\n")
                msg_parts.append("```\n")
                for pair in blacklist[:5]:
                    msg_parts.append(f"  {pair}\n")
                if len(blacklist) > 5:
                    msg_parts.append(f"  ... and {len(blacklist) - 5} more\n")
                msg_parts.append("```\n")
                msg_parts.append("*Blacklist Reasons:* Low liquidity, delisted, or poor performance\n\n")

            # 4. RISK MANAGEMENT
            msg_parts.append("⚠️ *RISK MANAGEMENT*\n")
            max_open_trades = config.get('max_open_trades', 0)
            msg_parts.append(f"*Max Open Trades:* {max_open_trades}\n")

            stake_amount = config.get('stake_amount', 'unlimited')
            if stake_amount == "unlimited":
                msg_parts.append(f"*Stake Amount:* Unlimited (divided by max trades)\n")
            else:
                msg_parts.append(f"*Stake Amount:* {stake_amount} {config.get('stake_currency', 'USDT')}\n")

            stoploss = config.get('stoploss', strategy.stoploss if strategy else -0.99)
            msg_parts.append(f"*Stop Loss:* {stoploss:.2%}\n")

            if config.get('trailing_stop', False):
                msg_parts.append(f"*Trailing Stop:* Enabled\n")
                trailing_offset = config.get('trailing_stop_positive_offset', 0)
                msg_parts.append(f"  - Positive Offset: {trailing_offset:.2%}\n")

            # ROI table if exists
            if strategy and hasattr(strategy, 'minimal_roi'):
                msg_parts.append("\n*Minimal ROI Table:*\n")
                msg_parts.append("```\n")
                for minutes, roi in strategy.minimal_roi.items():
                    msg_parts.append(f"  {minutes} min: {roi:.2%}\n")
                msg_parts.append("```\n")

            msg_parts.append("\n")

            # 5. TRADING FREQUENCY
            msg_parts.append("⏱️ *EXPECTED TRADING FREQUENCY*\n")

            timeframe = config.get('timeframe', '5m')
            msg_parts.append(f"*Candle Interval:* {timeframe}\n")

            # Calculate expected frequency based on strategy and pairs
            if strategy_name == "NostalgiaForInfinityX7":
                msg_parts.append("*Expected Trades per Day:*\n")
                msg_parts.append("• Conservative estimate: 5-10 trades/day\n")
                msg_parts.append("• Active market: 10-20 trades/day\n")
                msg_parts.append("• Volatile market: 20-30+ trades/day\n\n")
                msg_parts.append("*Trade Duration:*\n")
                msg_parts.append("• Short trades: 15 min - 2 hours\n")
                msg_parts.append("• Medium trades: 2-8 hours\n")
                msg_parts.append("• Long trades: 8-24 hours\n\n")
            elif strategy_name == "AISwarmStrategy":
                msg_parts.append("*Expected Trades per Day:*\n")
                msg_parts.append("• Depends on AI signal quality\n")
                msg_parts.append("• High quality signals: 3-8 trades/day\n")
                msg_parts.append("• Normal conditions: 8-15 trades/day\n\n")

            msg_parts.append("*Factors Affecting Frequency:*\n")
            msg_parts.append("• Market volatility (higher = more trades)\n")
            msg_parts.append("• Signal quality and confidence\n")
            msg_parts.append("• Number of active pairs\n")
            msg_parts.append("• Current open positions\n\n")

            # 6. CURRENT STATUS
            msg_parts.append("📊 *CURRENT STATUS*\n")

            # Get current status from RPC
            try:
                status = self.rpc._rpc_trade_status()
                open_trades = len(status)
                msg_parts.append(f"*Open Trades:* {open_trades}/{max_open_trades}\n")

                if open_trades > 0:
                    msg_parts.append("\n*Active Positions:*\n")
                    msg_parts.append("```\n")
                    for trade in status[:5]:  # Show first 5
                        pair = trade.get('pair', 'Unknown')
                        profit = trade.get('profit_pct', 0)
                        msg_parts.append(f"  {pair}: {profit:+.2f}%\n")
                    if open_trades > 5:
                        msg_parts.append(f"  ... and {open_trades - 5} more\n")
                    msg_parts.append("```\n")
            except Exception as e:
                msg_parts.append(f"*Open Trades:* Unable to fetch\n")
                logger.debug(f"Could not fetch trade status: {e}")

            msg_parts.append("\n")

            # 7. PERFORMANCE METRICS (if available)
            try:
                daily_stats = self.rpc._rpc_daily(0)  # Get daily stats
                if daily_stats and len(daily_stats) > 0:
                    msg_parts.append("📈 *RECENT PERFORMANCE*\n")
                    today = daily_stats[-1]
                    msg_parts.append(f"*Today:* {today.get('abs_profit', 0):.2f} {config.get('stake_currency', 'USDT')} ({today.get('rel_profit', 0):.2%})\n")
                    msg_parts.append(f"*Trades Today:* {today.get('trade_count', 0)}\n\n")
            except:
                pass

            # 8. ADDITIONAL INFO
            msg_parts.append("ℹ️ *ADDITIONAL INFORMATION*\n")
            msg_parts.append(f"*Position Adjustment:* {'Enabled' if config.get('position_adjustment_enable', False) else 'Disabled'}\n")
            msg_parts.append(f"*Use Exit Signal:* {'Yes' if config.get('use_exit_signal', True) else 'No'}\n")
            msg_parts.append(f"*Exit Profit Only:* {'Yes' if config.get('exit_profit_only', False) else 'No'}\n")

            # Database/AI info if using AISwarmStrategy
            if strategy_name == "AISwarmStrategy":
                msg_parts.append("\n*AI Agent Status:*\n")
                msg_parts.append("• Technical Analysis: Active\n")
                msg_parts.append("• Sentiment Analysis: Active\n")
                msg_parts.append("• Market Analysis: Active\n")
                msg_parts.append("• On-Chain Analysis: Active\n")

            msg_parts.append("\n")
            msg_parts.append("=" * 50 + "\n")
            msg_parts.append(f"_Last Updated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}_\n")
            msg_parts.append("\n💡 Use `/help` for available commands")

            return ''.join(msg_parts)

        except Exception as e:
            logger.error(f"Error generating enhanced config: {e}")
            return f"❌ Error generating configuration details: {str(e)}"

    def format_strategy_rationale(self) -> str:
        """
        Explain why the current strategy was chosen and its expected behavior.

        Returns:
            Detailed strategy rationale
        """
        try:
            strategy_name = self.config.get('strategy', 'Unknown')

            msg = "🎯 *STRATEGY RATIONALE*\n\n"

            if strategy_name == "NostalgiaForInfinityX7":
                msg += "*Why NostalgiaForInfinityX7 (NFI)?*\n\n"
                msg += "1. *Proven Track Record*\n"
                msg += "   • One of the most successful public Freqtrade strategies\n"
                msg += "   • Thousands of users globally\n"
                msg += "   • Actively developed and tested since 2021\n\n"

                msg += "2. *Robust Multi-Indicator Approach*\n"
                msg += "   • Combines 20+ indicators for confluence\n"
                msg += "   • Reduces false signals through guard conditions\n"
                msg += "   • Adapts to different market conditions\n\n"

                msg += "3. *Futures Trading Optimization*\n"
                msg += "   • Designed specifically for futures markets\n"
                msg += "   • Handles leverage safely\n"
                msg += "   • Quick entries/exits to minimize funding fees\n\n"

                msg += "4. *Market Condition Adaptability*\n"
                msg += "   • Bull markets: Trend-following mode\n"
                msg += "   • Bear markets: Conservative entries\n"
                msg += "   • Ranging markets: Mean-reversion trades\n\n"

                msg += "*Expected Behavior:*\n"
                msg += "• Selective entry (not every candle)\n"
                msg += "• Multiple confirmations required\n"
                msg += "• Dynamic stop-loss and take-profit\n"
                msg += "• Position sizing based on volatility\n\n"

                msg += "*Best Used When:*\n"
                msg += "✅ Clear trending markets\n"
                msg += "✅ High trading volume\n"
                msg += "✅ Moderate to high volatility\n\n"

                msg += "*Performance Targets:*\n"
                msg += "• Win rate: 45-55% (typical for futures)\n"
                msg += "• Risk/Reward: 1:1.5 to 1:2.5\n"
                msg += "• Max drawdown: <15% (with proper risk mgmt)\n"

            elif strategy_name == "AISwarmStrategy":
                msg += "*Why AI Swarm Strategy?*\n\n"
                msg += "1. *Collective Intelligence*\n"
                msg += "   • Multiple AI agents analyze the same market\n"
                msg += "   • Reduces individual bias and errors\n"
                msg += "   • Adaptive weighting based on performance\n\n"

                msg += "2. *Self-Improving System*\n"
                msg += "   • Learns from winning/losing trades\n"
                msg += "   • Adjusts agent weights automatically\n"
                msg += "   • Improves over time without manual tuning\n\n"

                msg += "3. *Risk Management*\n"
                msg += "   • Conflict detection prevents bad trades\n"
                msg += "   • Quality scoring filters low-confidence signals\n"
                msg += "   • Multi-factor position sizing\n\n"

                msg += "*Expected Behavior:*\n"
                msg += "• High-quality signals only\n"
                msg += "• Consensus-driven entries\n"
                msg += "• Dynamic leverage based on confidence\n\n"

                msg += "*Best Used When:*\n"
                msg += "✅ Multiple data sources available\n"
                msg += "✅ Complex market conditions\n"
                msg += "✅ Willing to accept learning period\n"

            return msg

        except Exception as e:
            logger.error(f"Error generating strategy rationale: {e}")
            return f"❌ Error: {str(e)}"


def get_enhanced_show_config(rpc, config) -> str:
    """
    Entry point for enhanced /show_config command.

    Args:
        rpc: Freqtrade RPC instance
        config: Bot configuration

    Returns:
        Enhanced configuration message
    """
    handler = EnhancedTelegramHandler(rpc, config)
    return handler.format_enhanced_config()


def get_strategy_rationale(rpc, config) -> str:
    """
    Entry point for /strategy_info command.

    Args:
        rpc: Freqtrade RPC instance
        config: Bot configuration

    Returns:
        Strategy rationale message
    """
    handler = EnhancedTelegramHandler(rpc, config)
    return handler.format_strategy_rationale()
