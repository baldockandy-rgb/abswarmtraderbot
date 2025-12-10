# Integration Tests Directory

This directory is reserved for integration tests that test component interactions.

## Purpose
Store integration tests that verify:
- Signal aggregator ↔ Database integration
- Signal aggregator ↔ Redis integration
- AI agents ↔ Aggregator communication
- Freqtrade ↔ Aggregator signal flow
- End-to-end trading workflows

## Current Status
📍 **Placeholder** - No integration tests currently implemented.

## Planned Tests
```
tests/integration/
├── test_signal_flow.py               # End-to-end signal submission to consensus
├── test_database_integration.py      # PostgreSQL read/write operations
├── test_redis_integration.py         # Redis pub/sub and caching
├── test_agent_aggregator.py          # Agent → Aggregator communication
└── test_freqtrade_integration.py     # Freqtrade signal consumption
```

## Priority
🔴 **HIGH** - Integration tests should be implemented before live trading.
