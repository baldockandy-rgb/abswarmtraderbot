#!/usr/bin/env python3
"""
Test Freqtrade Strategy Integration with Signal Aggregator
"""

import json
import redis
import requests
from datetime import datetime, timezone
import time

# Configuration
AGGREGATOR_URL = "http://localhost:8000"
REDIS_HOST = "localhost"
REDIS_PORT = 6379

def publish_test_consensus_to_redis():
    """Publish a test consensus signal directly to Redis"""
    print("=" * 70)
    print("Publishing Test Consensus Signals to Redis")
    print("=" * 70)

    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

    # Test consensus for BTC/USDT
    test_consensus = {
        "pair": "BTC/USDT",
        "signal_type": "long",
        "confidence": 0.85,
        "timeframe": "5m",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "contributing_signals": 4,
        "weighted_score": 0.847,
        "sources": ["technical", "sentiment", "market_analysis", "on_chain"],
        "metadata": {
            "signal_count": 4,
            "contributing_count": 4,
            "confidence_std": 0.05,
            "conflict_ratio": 0.0,
            "has_conflict": False,
            "source_distribution": {
                "technical": 1,
                "sentiment": 1,
                "market_analysis": 1,
                "on_chain": 1
            },
            "signal_type_distribution": {
                "long": 4
            },
            "quality_score": 0.82
        }
    }

    # Publish to Redis
    key = f"consensus:latest:BTC/USDT:5m"
    r.set(key, json.dumps(test_consensus))
    r.expire(key, 600)  # 10 minutes TTL

    print(f"\n✅ Published consensus for BTC/USDT")
    print(f"   Signal Type: {test_consensus['signal_type'].upper()}")
    print(f"   Confidence: {test_consensus['confidence']:.2%}")
    print(f"   Quality Score: {test_consensus['metadata']['quality_score']:.3f}")
    print(f"   Sources: {test_consensus['contributing_signals']}")
    print(f"   Redis Key: {key}")

    # ETH/USDT - SHORT signal
    eth_consensus = {
        **test_consensus,
        "pair": "ETH/USDT",
        "signal_type": "short",
        "confidence": 0.78,
        "metadata": {
            **test_consensus['metadata'],
            "quality_score": 0.75,
            "signal_type_distribution": {"short": 4}
        }
    }

    key_eth = f"consensus:latest:ETH/USDT:5m"
    r.set(key_eth, json.dumps(eth_consensus))
    r.expire(key_eth, 600)

    print(f"\n✅ Published consensus for ETH/USDT")
    print(f"   Signal Type: {eth_consensus['signal_type'].upper()}")
    print(f"   Confidence: {eth_consensus['confidence']:.2%}")

    # SOL/USDT - NEUTRAL (no trade)
    sol_consensus = {
        **test_consensus,
        "pair": "SOL/USDT",
        "signal_type": "neutral",
        "confidence": 0.55,
        "metadata": {
            **test_consensus['metadata'],
            "quality_score": 0.45,
            "conflict_ratio": 0.5,
            "has_conflict": True,
            "signal_type_distribution": {"long": 2, "short": 2}
        }
    }

    key_sol = f"consensus:latest:SOL/USDT:5m"
    r.set(key_sol, json.dumps(sol_consensus))
    r.expire(key_sol, 600)

    print(f"\n✅ Published consensus for SOL/USDT")
    print(f"   Signal Type: {sol_consensus['signal_type'].upper()}")
    print(f"   Conflict: YES (should block trade)")

    print("\n" + "=" * 70)
    print("Test signals published successfully!")
    print("=" * 70)

    return True

def verify_redis_signals():
    """Verify signals are in Redis"""
    print("\n" + "=" * 70)
    print("Verifying Redis Signals")
    print("=" * 70)

    r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)

    pairs = ["BTC/USDT", "ETH/USDT", "SOL/USDT"]

    for pair in pairs:
        key = f"consensus:latest:{pair}:5m"
        data = r.get(key)

        if data:
            consensus = json.loads(data)
            print(f"\n✅ {pair}:")
            print(f"   Signal: {consensus['signal_type'].upper()}")
            print(f"   Confidence: {consensus['confidence']:.2%}")
            print(f"   Quality: {consensus['metadata']['quality_score']:.3f}")
            print(f"   TTL: {r.ttl(key)}s")
        else:
            print(f"\n❌ {pair}: No signal found")

    print("\n" + "=" * 70)

def generate_live_consensus():
    """Generate live consensus using actual signal aggregator"""
    print("\n" + "=" * 70)
    print("Generating Live Consensus via Signal Aggregator")
    print("=" * 70)

    # Submit signals to aggregator
    signals = [
        {
            "source": "technical",
            "signal_type": "long",
            "pair": "BTC/USDT",
            "confidence": 0.85,
            "timeframe": "5m",
            "metadata": {"test": "phase4_integration"},
            "reasoning": "Strong bullish momentum"
        },
        {
            "source": "sentiment",
            "signal_type": "long",
            "pair": "BTC/USDT",
            "confidence": 0.80,
            "timeframe": "5m",
            "metadata": {"test": "phase4_integration"},
            "reasoning": "Positive market sentiment"
        },
        {
            "source": "market_analysis",
            "signal_type": "long",
            "pair": "BTC/USDT",
            "confidence": 0.88,
            "timeframe": "5m",
            "metadata": {"test": "phase4_integration"},
            "reasoning": "Favorable market conditions"
        },
        {
            "source": "on_chain",
            "signal_type": "long",
            "pair": "BTC/USDT",
            "confidence": 0.82,
            "timeframe": "5m",
            "metadata": {"test": "phase4_integration"},
            "reasoning": "Strong on-chain metrics"
        }
    ]

    print(f"\nSubmitting {len(signals)} signals to aggregator...")

    for sig in signals:
        try:
            response = requests.post(f"{AGGREGATOR_URL}/signal", json=sig, timeout=5)
            if response.status_code in [200, 201]:
                print(f"  ✅ {sig['source']}: {sig['signal_type'].upper()} @ {sig['confidence']:.2%}")
            else:
                print(f"  ❌ {sig['source']}: Failed ({response.status_code})")
        except Exception as e:
            print(f"  ❌ {sig['source']}: Error - {e}")

    print(f"\nWaiting 35 seconds for consensus generation...")
    time.sleep(35)

    # Check if consensus was generated
    try:
        response = requests.get(f"{AGGREGATOR_URL}/consensus/BTC-USDT/5m", timeout=5)
        if response.status_code == 200:
            consensus = response.json()
            print(f"\n✅ Consensus Generated!")
            print(f"   Signal: {consensus['signal_type'].upper()}")
            print(f"   Confidence: {consensus['confidence']:.2%}")
            print(f"   Quality: {consensus['metadata']['quality_score']:.3f}")
            print(f"   Sources: {consensus['contributing_signals']}")
            print(f"   Conflict: {consensus['metadata'].get('has_conflict', False)}")

            # Should also be in Redis now
            r = redis.Redis(host=REDIS_HOST, port=REDIS_PORT, decode_responses=True)
            key = "consensus:latest:BTC/USDT:5m"
            if r.exists(key):
                print(f"\n✅ Consensus also available in Redis at: {key}")
            else:
                print(f"\n⚠️  Consensus not found in Redis (aggregator may not be publishing)")

        else:
            print(f"\n❌ No consensus found (status: {response.status_code})")
    except Exception as e:
        print(f"\n❌ Error checking consensus: {e}")

    print("\n" + "=" * 70)

if __name__ == "__main__":
    print("\n" + "=" * 70)
    print("  PHASE 4: Freqtrade Strategy Integration Test")
    print("=" * 70)

    # Test 1: Direct Redis publishing
    print("\n[TEST 1] Publishing test signals directly to Redis...")
    publish_test_consensus_to_redis()

    # Test 2: Verify Redis
    verify_redis_signals()

    # Test 3: Generate live consensus
    print("\n[TEST 2] Generating live consensus via aggregator...")
    generate_live_consensus()

    print("\n" + "=" * 70)
    print("  Integration Test Complete!")
    print("=" * 70)
    print("\nNext Steps:")
    print("  1. Start Freqtrade in dry-run mode")
    print("  2. Monitor for signal consumption")
    print("  3. Run backtests with historical data")
    print("\n")
