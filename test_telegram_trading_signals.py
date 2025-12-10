#!/usr/bin/env python3
"""
Test script to verify Telegram trading signal notifications
"""
import os
import requests
from dotenv import load_dotenv
from datetime import datetime

# Load environment variables
load_dotenv()

TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN') or os.getenv('FT_TELEGRAM_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID') or os.getenv('FT_TELEGRAM_CHAT_ID')

def send_telegram_message(message, parse_mode='HTML'):
    """Send a message via Telegram"""
    url = f"https://api.telegram.org/bot{TELEGRAM_BOT_TOKEN}/sendMessage"

    payload = {
        'chat_id': TELEGRAM_CHAT_ID,
        'text': message,
        'parse_mode': parse_mode
    }

    try:
        response = requests.post(url, json=payload, timeout=10)
        response.raise_for_status()
        result = response.json()
        return result.get('ok', False)
    except Exception as e:
        print(f"Error: {e}")
        return False

def test_entry_signal():
    """Test entry signal notification"""
    message = """
🟢 <b>LONG ENTRY SIGNAL</b>

📊 Pair: BTC/USDT
💰 Entry Price: $43,250.00
📈 Confidence: 85%
⚖️ Quality Score: 0.72
🎯 Take Profit: $44,500.00
🛡️ Stop Loss: $42,180.00

<b>Signal Details:</b>
• Sources: 4 agents agreeing
• Conflict Ratio: 15% (Low)
• Leverage: 2.5x
• Position Size: $250.00

<i>Time: {}</i>
""".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC'))

    print("📤 Sending ENTRY signal...")
    return send_telegram_message(message)

def test_exit_signal():
    """Test exit signal notification"""
    message = """
🔴 <b>POSITION CLOSED</b>

📊 Pair: BTC/USDT
💰 Entry: $43,250.00
💵 Exit: $44,100.00
📈 P&L: +$212.50 (+1.96%)

<b>Trade Summary:</b>
• Duration: 2h 35m
• Max Drawdown: -0.8%
• Leverage Used: 2.5x
• Reason: Take profit target reached

<i>Time: {}</i>
""".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC'))

    print("📤 Sending EXIT signal...")
    return send_telegram_message(message)

def test_conflict_alert():
    """Test conflict detection alert"""
    message = """
⚠️ <b>HIGH CONFLICT DETECTED</b>

📊 Pair: ETH/USDT
⚡ Conflict Ratio: 65%

<b>Agent Signals:</b>
• 3 agents: LONG
• 4 agents: SHORT
• Quality Score: 0.28

❌ Trade blocked due to conflicting signals

<i>Time: {}</i>
""".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC'))

    print("📤 Sending CONFLICT alert...")
    return send_telegram_message(message)

def test_performance_summary():
    """Test daily performance summary"""
    message = """
📊 <b>DAILY PERFORMANCE SUMMARY</b>

<b>Today's Results:</b>
✅ Trades Executed: 8
💰 Total P&L: +$345.80 (+3.46%)
📈 Win Rate: 62.5% (5W/3L)
⭐ Best Trade: +$125.40 (BTC/USDT)

<b>Quality Metrics:</b>
• Avg Quality Score: 0.68
• Avg Conflict Ratio: 22%
• Signal Agreement: 78%

<b>Top Performing Agents:</b>
1. Technical Analysis: 75% success
2. Market Sentiment: 68% success
3. Pattern Recognition: 60% success

<i>{}</i>
""".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC'))

    print("📤 Sending PERFORMANCE summary...")
    return send_telegram_message(message)

def test_system_alert():
    """Test system health alert"""
    message = """
🚨 <b>SYSTEM ALERT</b>

⚠️ Alert Type: High drawdown warning
📉 Current Drawdown: 12.5%

<b>Recommended Actions:</b>
• Review open positions
• Consider reducing leverage
• Check agent performance

<b>System Status:</b>
✅ All services operational
✅ Database healthy
✅ Redis connected
✅ 7 agents active

<i>Time: {}</i>
""".format(datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC'))

    print("📤 Sending SYSTEM alert...")
    return send_telegram_message(message)

if __name__ == "__main__":
    print("=" * 70)
    print("🧪 TESTING TELEGRAM TRADING SIGNAL NOTIFICATIONS")
    print("=" * 70)
    print()

    tests = [
        ("Entry Signal", test_entry_signal),
        ("Exit Signal", test_exit_signal),
        ("Conflict Alert", test_conflict_alert),
        ("Performance Summary", test_performance_summary),
        ("System Alert", test_system_alert)
    ]

    results = []

    for test_name, test_func in tests:
        try:
            result = test_func()
            status = "✅ PASS" if result else "❌ FAIL"
            results.append((test_name, result))
            print(f"{status}: {test_name}")
            print()
        except Exception as e:
            print(f"❌ ERROR in {test_name}: {e}")
            results.append((test_name, False))
            print()

    print("=" * 70)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 70)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for test_name, result in results:
        status = "✅" if result else "❌"
        print(f"{status} {test_name}")

    print()
    print(f"Passed: {passed}/{total}")

    if passed == total:
        print("\n✅ ALL TESTS PASSED - Telegram fully functional!")
        print("📱 Check your Telegram app for all test messages")
    else:
        print(f"\n⚠️  {total - passed} test(s) failed")

    print("=" * 70)
