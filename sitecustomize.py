"""
Site-wide customization to inject Enhanced Telegram RPC handler

This file is loaded automatically by Python before any other imports.
We use it to monkey-patch Freqtrade's Telegram class with our enhanced version.
"""

import sys
import os

# Add /freqtrade to Python path so we can import our custom modules
sys.path.insert(0, '/freqtrade')

def patch_telegram():
    """Replace default Telegram class with EnhancedTelegram"""
    try:
        # Import the enhanced version
        from custom_rpc import EnhancedTelegram

        # Monkey-patch freqtrade.rpc.telegram module
        import freqtrade.rpc.telegram as telegram_module

        # Replace the Telegram class
        telegram_module.Telegram = EnhancedTelegram

        print("✅ Successfully patched Telegram class with EnhancedTelegram", file=sys.stderr)

    except Exception as e:
        print(f"❌ Failed to patch Telegram class: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc(file=sys.stderr)

# Apply the patch
patch_telegram()
