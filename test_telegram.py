#!/usr/bin/env python3
"""
Test script to verify Telegram integration for AI Swarm Trading Bot
"""
import os
import requests
import sys
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN') or os.getenv('FT_TELEGRAM_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID') or os.getenv('FT_TELEGRAM_CHAT_ID')

def send_telegram_message(message):
    """Send a test message via Telegram"""
    if not TELEGRAM_BOT_TOKEN or not TELEGRAM_CHAT_ID:
        print("❌ ERROR: Telegram credentials not found in .env file")
        print(f"   TELEGRAM_BOT_TOKEN: {'Set' if TELEGRAM_BOT_TOKEN else 'Missing'}")
        print(f"   TELEGRAM_CHAT_ID: {'Set' if TELEGRAM_CHAT_ID else 'Missing'}")
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': message,
        'parse_mode': 'HTML'
    }

    try:
        print(f"📤 Sending test message to Telegram...")
        print(f"   Bot Token: {TELEGRAM_BOT_TOKEN[:20]}...{TELEGRAM_BOT_TOKEN[-10:]}")
        print(f"   Chat ID: {TELEGRAM_CHAT_ID}")

        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()

        result = response.json()

        if result.get('ok'):
            print("✅ SUCCESS: Telegram message sent successfully!")
            print(f"   Message ID: {result.get('result', {}).get('message_id')}")
            return True
        else:
            print(f"❌ ERROR: Telegram API returned error")
            print(f"   Response: {result}")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ ERROR: Failed to send Telegram message")
        print(f"   Error: {e}")
        return False

def test_telegram_bot_info():
    """Test if the bot token is valid"""
    if not TELEGRAM_BOT_TOKEN:
        return False

    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/getMe"

    try:
        print(f"\n🤖 Testing Telegram Bot Token...")
        response = requests.get(url, timeout=10)
        response.raise_for_status()

        result = response.json()

        if result.get('ok'):
            bot_info = result.get('result', {})
            print(f"✅ Bot Token Valid!")
            print(f"   Bot Name: @{bot_info.get('username')}")
            print(f"   Bot ID: {bot_info.get('id')}")
            print(f"   First Name: {bot_info.get('first_name')}")
            return True
        else:
            print(f"❌ Invalid Bot Token")
            return False

    except requests.exceptions.RequestException as e:
        print(f"❌ ERROR: Failed to validate bot token")
        print(f"   Error: {e}")
        return False

if __name__ == "__main__":
    print("=" * 70)
    print("🧪 AI SWARM TRADING BOT - TELEGRAM INTEGRATION TEST")
    print("=" * 70)

    # Test bot token
    bot_valid = test_telegram_bot_info()

    if not bot_valid:
        sys.exit(1)

    # Send test message
    test_message = """
🧪 <b>Test Message - AI Swarm Trading Bot</b>

✅ Telegram integration is <b>fully functional</b>!

This is a test notification to confirm that:
• Bot token is valid
• Chat ID is correct
• Messages can be delivered

<i>System Status: Ready for backtesting phase</i>
"""

    success = send_telegram_message(test_message)

    print("\n" + "=" * 70)
    if success:
        print("✅ TELEGRAM INTEGRATION TEST PASSED")
        print("\n📱 Check your Telegram app for the test message!")
    else:
        print("❌ TELEGRAM INTEGRATION TEST FAILED")
        print("\n⚠️  Please check your credentials in .env file")
    print("=" * 70)

    sys.exit(0 if success else 1)
