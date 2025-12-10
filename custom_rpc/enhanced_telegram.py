"""
Enhanced Telegram RPC Plugin for AI Swarm Trading Bot

This extends Freqtrade's default Telegram RPC with custom commands
that provide detailed strategy and bot information.
"""

import logging
from typing import Any, Dict

from freqtrade.rpc.telegram import Telegram
from telegram import Update
from telegram.constants import ParseMode
from telegram.ext import CallbackContext, CommandHandler

# Import our custom handler
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from custom_telegram_handler import get_enhanced_show_config, get_strategy_rationale

logger = logging.getLogger(__name__)


class EnhancedTelegram(Telegram):
    """
    Enhanced Telegram RPC that extends default Freqtrade Telegram functionality.

    Adds custom commands:
    - /show_config - Enhanced configuration display
    - /strategy_info - Detailed strategy rationale
    - /market_context - Current market conditions
    - /ai_status - AI agent status (if using AISwarmStrategy)
    """

    def __init__(self, rpc: Any, config: Dict[str, Any]) -> None:
        """
        Initialize Enhanced Telegram RPC

        Args:
            rpc: RPC instance
            config: Bot configuration
        """
        # Initialize parent class
        super().__init__(rpc, config)

        logger.info("Enhanced Telegram RPC initialized")

    def _init_telegram_app(self):
        """
        Override to register custom commands after app is created but before starting.
        """
        # Create the app via parent method
        app = super()._init_telegram_app()

        # Register our custom commands directly
        # Note: This runs in the telegram thread after _app is created
        try:
            logger.info("Enhanced Telegram: Registering custom commands...")

            # These commands will be registered to the app that gets returned
            app.add_handler(CommandHandler('show_config', self._enhanced_show_config))
            app.add_handler(CommandHandler('strategy_info', self._strategy_info))
            app.add_handler(CommandHandler('market_context', self._market_context))
            app.add_handler(CommandHandler('ai_status', self._ai_status))
            app.add_handler(CommandHandler('pairs_detail', self._pairs_detail))

            logger.info("Enhanced Telegram RPC custom commands registered")
        except Exception as e:
            logger.error(f"Error registering custom commands: {e}")

        return app

    def _register_custom_commands(self) -> None:
        """Register custom command handlers"""
        try:
            # Override the default show_config command
            self._app.add_handler(
                CommandHandler('show_config', self._enhanced_show_config)
            )

            # Add new custom commands
            self._app.add_handler(
                CommandHandler('strategy_info', self._strategy_info)
            )

            self._app.add_handler(
                CommandHandler('market_context', self._market_context)
            )

            self._app.add_handler(
                CommandHandler('ai_status', self._ai_status)
            )

            self._app.add_handler(
                CommandHandler('pairs_detail', self._pairs_detail)
            )

            logger.info("Custom Telegram commands registered successfully")

        except Exception as e:
            logger.error(f"Error registering custom commands: {e}")

    async def _enhanced_show_config(self, update: Update, context: CallbackContext) -> None:
        """
        Handler for enhanced /show_config command

        Shows comprehensive configuration including:
        - Strategy details and logic
        - Why the strategy was chosen
        - Market context
        - Whitelisted/blacklisted pairs with reasons
        - Expected trading frequency
        - Risk management settings
        - Current status
        """
        try:
            msg = get_enhanced_show_config(self._rpc, self._config)

            # Send message (may need to split if too long)
            await self._send_msg(msg, parse_mode=ParseMode.MARKDOWN)

        except Exception as e:
            logger.error(f"Error in enhanced show_config: {e}")
            await self._send_msg(f"❌ Error displaying configuration: {str(e)}")

    async def _strategy_info(self, update: Update, context: CallbackContext) -> None:
        """
        Handler for /strategy_info command

        Explains why the current strategy was chosen and its expected behavior
        """
        try:
            msg = get_strategy_rationale(self._rpc, self._config)
            await self._send_msg(msg, parse_mode=ParseMode.MARKDOWN)

        except Exception as e:
            logger.error(f"Error in strategy_info: {e}")
            await self._send_msg(f"❌ Error displaying strategy info: {str(e)}")

    async def _market_context(self, update: Update, context: CallbackContext) -> None:
        """
        Handler for /market_context command

        Shows current market conditions and how they affect trading
        """
        try:
            msg_parts = []
            msg_parts.append("📊 *MARKET CONTEXT*\n")
            msg_parts.append("=" * 40 + "\n\n")

            # Get current pairs and their status
            whitelist = self._config.get('exchange', {}).get('pair_whitelist', [])

            msg_parts.append(f"*Active Pairs:* {len(whitelist)}\n")
            msg_parts.append(f"*Timeframe:* {self._config.get('timeframe', '5m')}\n")
            msg_parts.append(f"*Exchange:* {self._config.get('exchange', {}).get('name', 'Unknown')}\n\n")

            # Trading mode
            if self._config.get('dry_run', True):
                msg_parts.append("*Mode:* 🟢 DRY-RUN (Paper Trading)\n")
                wallet = self._config.get('dry_run_wallet', 10000)
                msg_parts.append(f"*Virtual Wallet:* {wallet} {self._config.get('stake_currency', 'USDT')}\n\n")
            else:
                msg_parts.append("*Mode:* 🔴 LIVE TRADING\n\n")

            # Current open trades
            try:
                status = self._rpc._rpc_trade_status()
                open_trades = len(status)
                max_trades = self._config.get('max_open_trades', 0)

                msg_parts.append(f"*Open Positions:* {open_trades}/{max_trades}\n")

                if open_trades > 0:
                    msg_parts.append("\n*Active Trades:*\n")
                    msg_parts.append("```\n")
                    for trade in status[:10]:
                        pair = trade.get('pair', 'Unknown')
                        profit = trade.get('profit_pct', 0)
                        duration = trade.get('open_duration', 'Unknown')
                        msg_parts.append(f"{pair}: {profit:+.2f}% ({duration})\n")
                    if open_trades > 10:
                        msg_parts.append(f"... and {open_trades - 10} more\n")
                    msg_parts.append("```\n")
            except Exception as e:
                logger.debug(f"Could not fetch trade status: {e}")

            msg_parts.append("\n💡 Use `/show_config` for full details")

            await self._send_msg(''.join(msg_parts), parse_mode=ParseMode.MARKDOWN)

        except Exception as e:
            logger.error(f"Error in market_context: {e}")
            await self._send_msg(f"❌ Error: {str(e)}")

    async def _ai_status(self, update: Update, context: CallbackContext) -> None:
        """
        Handler for /ai_status command

        Shows AI agent status if using AISwarmStrategy
        """
        try:
            strategy_name = self._config.get('strategy', 'Unknown')

            msg_parts = []
            msg_parts.append("🤖 *AI SWARM STATUS*\n")
            msg_parts.append("=" * 40 + "\n\n")

            if strategy_name != "AISwarmStrategy":
                msg_parts.append(f"⚠️ Current strategy: `{strategy_name}`\n")
                msg_parts.append("This command is for AISwarmStrategy only.\n\n")
                msg_parts.append("Switch to AISwarmStrategy to use AI agents.\n")
                await self._send_msg(''.join(msg_parts), parse_mode=ParseMode.MARKDOWN)
                return

            # Try to get AI agent status from signal aggregator
            import requests

            try:
                response = requests.get("http://signal_aggregator:8000/stats", timeout=5)
                if response.status_code == 200:
                    stats = response.json()

                    msg_parts.append("*Signal Aggregator Status:* ✅ Connected\n\n")

                    # Pending signals
                    pending = stats.get('pending_signals', 0)
                    msg_parts.append(f"*Pending Signals:* {pending}\n")

                    # Tracked pairs
                    pairs_tracked = stats.get('pairs_tracked', 0)
                    msg_parts.append(f"*Pairs Tracked:* {pairs_tracked}\n\n")

                    # Source performance
                    source_perf = stats.get('source_performance', {})
                    if source_perf:
                        msg_parts.append("*Agent Performance:*\n")
                        msg_parts.append("```\n")
                        for source, perf in source_perf.items():
                            success_rate = perf.get('success_rate', 0) * 100
                            total = perf.get('total_signals', 0)
                            msg_parts.append(f"{source:15s}: {success_rate:5.1f}% ({total} signals)\n")
                        msg_parts.append("```\n\n")

                    # Buffer state
                    buffer = stats.get('buffer_state', {})
                    if buffer:
                        msg_parts.append("*Signal Buffer:*\n")
                        msg_parts.append("```\n")
                        for pair, count in buffer.items():
                            msg_parts.append(f"{pair:15s}: {count} signals\n")
                        msg_parts.append("```\n")

                else:
                    msg_parts.append("❌ Cannot reach Signal Aggregator\n")
                    msg_parts.append(f"Status Code: {response.status_code}\n")

            except requests.exceptions.RequestException as e:
                msg_parts.append("❌ Signal Aggregator offline\n")
                msg_parts.append(f"Error: {str(e)}\n\n")
                msg_parts.append("Check if aggregator service is running:\n")
                msg_parts.append("`docker ps | grep aggregator`\n")

            await self._send_msg(''.join(msg_parts), parse_mode=ParseMode.MARKDOWN)

        except Exception as e:
            logger.error(f"Error in ai_status: {e}")
            await self._send_msg(f"❌ Error: {str(e)}")

    async def _pairs_detail(self, update: Update, context: CallbackContext) -> None:
        """
        Handler for /pairs_detail command

        Shows detailed information about whitelisted and blacklisted pairs
        """
        try:
            msg_parts = []
            msg_parts.append("📋 *PAIR DETAILS*\n")
            msg_parts.append("=" * 40 + "\n\n")

            # Whitelist
            whitelist = self._config.get('exchange', {}).get('pair_whitelist', [])
            msg_parts.append(f"*WHITELISTED PAIRS ({len(whitelist)})*\n\n")

            if whitelist:
                msg_parts.append("```\n")
                for i, pair in enumerate(whitelist, 1):
                    msg_parts.append(f"{i:2d}. {pair}\n")
                msg_parts.append("```\n\n")

                msg_parts.append("*Whitelist Criteria:*\n")
                msg_parts.append("✅ High 24h volume (>$10M)\n")
                msg_parts.append("✅ Binance Futures available\n")
                msg_parts.append("✅ Sufficient liquidity\n")
                msg_parts.append("✅ Popular crypto assets\n\n")

            # Blacklist
            blacklist = self._config.get('exchange', {}).get('pair_blacklist', [])
            if blacklist:
                msg_parts.append(f"*BLACKLISTED PAIRS ({len(blacklist)})*\n\n")
                msg_parts.append("```\n")
                for i, pair in enumerate(blacklist, 1):
                    msg_parts.append(f"{i:2d}. {pair}\n")
                    if i >= 20:  # Limit to 20
                        msg_parts.append(f"... and {len(blacklist) - 20} more\n")
                        break
                msg_parts.append("```\n\n")

                msg_parts.append("*Blacklist Reasons:*\n")
                msg_parts.append("❌ Low liquidity\n")
                msg_parts.append("❌ Delisted or deprecated\n")
                msg_parts.append("❌ Poor historical performance\n")
                msg_parts.append("❌ Excessive volatility\n")

            await self._send_msg(''.join(msg_parts), parse_mode=ParseMode.MARKDOWN)

        except Exception as e:
            logger.error(f"Error in pairs_detail: {e}")
            await self._send_msg(f"❌ Error: {str(e)}")

    async def _send_msg(self, msg: str, parse_mode: str = ParseMode.MARKDOWN,
                  disable_notification: bool = False,
                  keyboard: list = None, callback_path: str = "",
                  reload_able: bool = False, query: Any = None) -> None:
        """
        Override parent _send_msg to handle long messages by splitting them.

        Telegram has a 4096 character limit per message.
        """
        # Telegram message limit
        MAX_MESSAGE_LENGTH = 4000  # Leave some buffer

        if len(msg) <= MAX_MESSAGE_LENGTH:
            # Message fits, send as-is
            await super()._send_msg(msg, parse_mode, disable_notification,
                            keyboard, callback_path, reload_able, query)
            logger.debug(f"Sent message of length {len(msg)} (1 part)")
        else:
            # Split message into chunks
            chunks = []
            current_chunk = ""

            for line in msg.split('\n'):
                if len(current_chunk) + len(line) + 1 > MAX_MESSAGE_LENGTH:
                    chunks.append(current_chunk)
                    current_chunk = line + '\n'
                else:
                    current_chunk += line + '\n'

            if current_chunk:
                chunks.append(current_chunk)

            # Send each chunk
            for i, chunk in enumerate(chunks):
                if i == 0:
                    await super()._send_msg(chunk, parse_mode, disable_notification,
                                    keyboard, callback_path, reload_able, query)
                else:
                    # Subsequent chunks without special formatting
                    await super()._send_msg(chunk, parse_mode, disable_notification)

            logger.debug(f"Sent message of length {len(msg)} (split into {len(chunks)} parts)")
