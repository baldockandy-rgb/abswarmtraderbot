#!/usr/bin/env python3
"""
Get top trading pairs from Binance by volume
"""
import ccxt
import sys

try:
    exchange = ccxt.binance()
    markets = exchange.load_markets()

    # Filter for USDT futures pairs
    usdt_pairs = []
    for symbol, market in markets.items():
        if (market.get('quote') == 'USDT' and
            market.get('type') == 'swap' and
            market.get('active') and
            not any(x in symbol for x in ['UP', 'DOWN', 'BULL', 'BEAR', '3L', '3S', '2L', '2S', '5L', '5S'])):

            # Get 24h volume info
            try:
                ticker = exchange.fetch_ticker(symbol)
                volume_usd = ticker.get('quoteVolume', 0)
                usdt_pairs.append((symbol, volume_usd))
            except:
                pass

    # Sort by volume and get top 50
    usdt_pairs.sort(key=lambda x: x[1], reverse=True)

    print("Top 50 USDT futures pairs by 24h volume:\n")
    for i, (symbol, volume) in enumerate(usdt_pairs[:50], 1):
        print(f"{i:2d}. {symbol:20s} - ${volume:,.0f}")

    print("\n\nFormatted for Freqtrade config:\n")
    pair_list = [f'"{pair[0]}"' for pair in usdt_pairs[:50]]
    print(",\n            ".join(pair_list))

except Exception as e:
    print(f"Error: {e}")
    sys.exit(1)
