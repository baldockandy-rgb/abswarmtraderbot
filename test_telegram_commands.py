#!/usr/bin/env python3
"""
Test script to verify enhanced Telegram integration is working
"""
import requests
import json

# Telegram bot credentials
BOT_TOKEN = "7364337227:AAG0GQOozqPuv4eOGHM1VYI000KsvKGzRmk"
CHAT_ID = "8305306891"

def send_telegram_command(command):
    """Send a command to the Telegram bot via API"""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = {
        "chat_id": CHAT_ID,
        "text": command
    }
    response = requests.post(url, json=payload)
    return response.json()

def get_updates():
    """Get recent updates from Telegram bot"""
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/getUpdates"
    params = {"offset": -1, "limit": 10}
    response = requests.get(url, params=params)
    return response.json()

if __name__ == "__main__":
    print("🔍 Testing Enhanced Telegram Integration\n")
    print("=" * 60)

    # Test 1: Send /help command
    print("\n1. Sending /help command...")
    result = send_telegram_command("/help")
    if result.get("ok"):
        print("   ✅ Command sent successfully")
    else:
        print(f"   ❌ Error: {result}")

    # Test 2: Send /show_config command (enhanced)
    print("\n2. Sending /show_config command (should be enhanced)...")
    result = send_telegram_command("/show_config")
    if result.get("ok"):
        print("   ✅ Command sent successfully")
    else:
        print(f"   ❌ Error: {result}")

    # Test 3: Send /strategy_info command (new)
    print("\n3. Sending /strategy_info command (new command)...")
    result = send_telegram_command("/strategy_info")
    if result.get("ok"):
        print("   ✅ Command sent successfully")
    else:
        print(f"   ❌ Error: {result}")

    # Test 4: Send /market_context command (new)
    print("\n4. Sending /market_context command (new command)...")
    result = send_telegram_command("/market_context")
    if result.get("ok"):
        print("   ✅ Command sent successfully")
    else:
        print(f"   ❌ Error: {result}")

    # Test 5: Send /pairs_detail command (new)
    print("\n5. Sending /pairs_detail command (new command)...")
    result = send_telegram_command("/pairs_detail")
    if result.get("ok"):
        print("   ✅ Command sent successfully")
    else:
        print(f"   ❌ Error: {result}")

    print("\n" + "=" * 60)
    print("\n📱 Please check your Telegram app for bot responses!")
    print("   - If /show_config shows DETAILED info → ✅ Enhanced integration working")
    print("   - If /show_config shows BASIC info → ❌ Using default handler")
    print("   - If /strategy_info responds → ✅ New commands working")
    print("   - If /strategy_info shows 'unknown command' → ❌ Not using enhanced handler")
    print("\n" + "=" * 60)
