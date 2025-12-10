"""
FastAPI REST API for Signal Aggregator
Provides endpoints for signal submission and health checks
"""

import os
from datetime import datetime
from typing import Dict, Optional
from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, validator
import uvicorn
import logging

from signal_aggregator import (
    SignalAggregator,
    Signal,
    SignalType,
    SignalSource
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI
app = FastAPI(
    title="AI Swarm Signal Aggregator",
    description="Consensus engine for AI trading signals",
    version="1.0.0"
)

# Global aggregator instance
aggregator: Optional[SignalAggregator] = None


# Pydantic models for API
class SignalRequest(BaseModel):
    """Request model for submitting signals"""
    source: str = Field(..., description="Signal source (agent name)")
    signal_type: str = Field(..., description="Signal type: long, short, close_long, close_short, neutral")
    pair: str = Field(..., description="Trading pair (e.g., BTC/USDT)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence level (0.0 to 1.0)")
    timeframe: str = Field(..., description="Timeframe (e.g., 5m, 15m, 1h)")
    metadata: Dict = Field(default_factory=dict, description="Additional metadata")
    reasoning: Optional[str] = Field(None, description="AI reasoning for signal")

    @validator('source')
    def validate_source(cls, v):
        """Validate that source is a valid SignalSource enum value"""
        try:
            SignalSource(v)
        except ValueError:
            raise ValueError(f"Invalid source. Must be one of: {[e.value for e in SignalSource]}")
        return v

    @validator('signal_type')
    def validate_signal_type(cls, v):
        try:
            SignalType(v)
        except ValueError:
            raise ValueError(f"Invalid signal_type. Must be one of: {[e.value for e in SignalType]}")
        return v


class ConsensusResponse(BaseModel):
    """Response model for consensus signals"""
    pair: str
    signal_type: str
    confidence: float
    timeframe: str
    timestamp: str
    contributing_signals: int
    weighted_score: float
    sources: list
    metadata: Dict


class HealthResponse(BaseModel):
    """Health check response"""
    status: str
    timestamp: str
    redis_connected: bool
    postgres_connected: bool
    tables_initialized: bool
    version: str


@app.on_event("startup")
async def startup_event():
    """Initialize aggregator on startup"""
    global aggregator

    # Get configuration from environment
    redis_host = os.getenv("REDIS_HOST", "localhost")
    redis_port = int(os.getenv("REDIS_PORT", "6379"))
    postgres_host = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port = int(os.getenv("POSTGRES_PORT", "5432"))
    postgres_db = os.getenv("POSTGRES_DB", "swarm_db")
    postgres_user = os.getenv("POSTGRES_USER", "swarm_user")
    postgres_password = os.getenv("POSTGRES_PASSWORD", "changeme")

    # Initialize aggregator
    aggregator = SignalAggregator(
        redis_host=redis_host,
        redis_port=redis_port,
        postgres_host=postgres_host,
        postgres_port=postgres_port,
        postgres_db=postgres_db,
        postgres_user=postgres_user,
        postgres_password=postgres_password
    )

    try:
        await aggregator.connect()
        logger.info("Signal Aggregator API started successfully")

        # Start background aggregation loop
        import asyncio
        asyncio.create_task(aggregator.run_aggregation_loop(interval=30))

    except Exception as e:
        logger.error(f"Failed to start aggregator: {e}")
        raise


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    global aggregator
    if aggregator:
        await aggregator.disconnect()
        logger.info("Signal Aggregator API shut down")


@app.get("/health", response_model=HealthResponse)
async def health_check():
    """Health check endpoint"""
    redis_ok = False
    postgres_ok = False
    tables_ok = False

    if aggregator:
        try:
            if aggregator.redis_client:
                await aggregator.redis_client.ping()
                redis_ok = True
        except Exception as e:
            logger.error(f"Redis health check failed: {e}")
            redis_ok = False

        try:
            if aggregator.pg_conn and not aggregator.pg_conn.closed:
                postgres_ok = True

                # Check if required tables exist
                required_tables = ['signals', 'consensus_signals', 'trades', 'source_performance_history']
                with aggregator.pg_conn.cursor() as cursor:
                    cursor.execute("""
                        SELECT tablename FROM pg_tables
                        WHERE schemaname = 'public'
                        AND tablename = ANY(%s)
                    """, (required_tables,))
                    existing_tables = [row[0] for row in cursor.fetchall()]
                    tables_ok = len(existing_tables) == len(required_tables)

        except Exception as e:
            logger.error(f"PostgreSQL health check failed: {e}")
            postgres_ok = False
            tables_ok = False

    all_healthy = redis_ok and postgres_ok and tables_ok

    return HealthResponse(
        status="healthy" if all_healthy else "degraded",
        timestamp=datetime.now().isoformat(),
        redis_connected=redis_ok,
        postgres_connected=postgres_ok,
        tables_initialized=tables_ok,
        version="1.0.0"
    )


@app.post("/signal", status_code=201)
async def submit_signal(signal_req: SignalRequest, background_tasks: BackgroundTasks):
    """
    Submit a trading signal from an AI agent

    The signal will be aggregated with others to form consensus
    """
    if not aggregator:
        raise HTTPException(status_code=503, detail="Aggregator not initialized")

    try:
        # Create Signal object
        signal = Signal(
            source=signal_req.source,
            signal_type=SignalType(signal_req.signal_type),
            pair=signal_req.pair,
            confidence=signal_req.confidence,
            timeframe=signal_req.timeframe,
            timestamp=datetime.now(),
            metadata=signal_req.metadata,
            reasoning=signal_req.reasoning
        )

        # Process signal in background
        background_tasks.add_task(aggregator.receive_signal, signal)

        return {
            "status": "received",
            "message": "Signal received and queued for aggregation",
            "signal": {
                "source": signal.source,
                "type": signal.signal_type.value,
                "pair": signal.pair,
                "confidence": signal.confidence
            }
        }

    except Exception as e:
        logger.error(f"Error submitting signal: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/consensus/{pair}/{timeframe}", response_model=ConsensusResponse)
async def get_consensus(pair: str, timeframe: str):
    """
    Get latest consensus signal for a trading pair and timeframe

    Args:
        pair: Trading pair (e.g., BTC/USDT - use BTCUSDT format)
        timeframe: Timeframe (e.g., 5m, 15m, 1h)
    """
    if not aggregator:
        raise HTTPException(status_code=503, detail="Aggregator not initialized")

    # Format pair (replace - with /)
    formatted_pair = pair.replace("-", "/")

    consensus = await aggregator.get_latest_consensus(formatted_pair, timeframe)

    if not consensus:
        raise HTTPException(
            status_code=404,
            detail=f"No consensus found for {formatted_pair} on {timeframe}"
        )

    return ConsensusResponse(
        pair=consensus.pair,
        signal_type=consensus.signal_type.value,
        confidence=consensus.confidence,
        timeframe=consensus.timeframe,
        timestamp=consensus.timestamp.isoformat(),
        contributing_signals=consensus.contributing_signals,
        weighted_score=consensus.weighted_score,
        sources=consensus.sources,
        metadata=consensus.metadata
    )


@app.post("/performance/{consensus_id}")
async def update_performance(consensus_id: str, success: bool):
    """
    Update source performance based on trade outcome

    Args:
        consensus_id: ID of the consensus signal that led to the trade
        success: Whether the trade was profitable
    """
    if not aggregator:
        raise HTTPException(status_code=503, detail="Aggregator not initialized")

    try:
        await aggregator.update_source_performance(consensus_id, success)
        return {
            "status": "updated",
            "consensus_id": consensus_id,
            "success": success,
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        logger.error(f"Error updating performance: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/stats")
async def get_stats():
    """Get aggregator statistics and source performance"""
    if not aggregator:
        raise HTTPException(status_code=503, detail="Aggregator not initialized")

    # Count signals in buffer
    total_signals = sum(len(signals) for signals in aggregator.signal_buffer.values())
    pairs_tracked = len(aggregator.signal_buffer)

    # Get source performance
    source_perf = {}
    for source, perf in aggregator.source_performance.items():
        source_perf[source] = {
            "success_rate": round(perf['success_rate'], 3),
            "total_signals": perf['total_signals'],
            "successful_signals": perf['successful_signals']
        }

    return {
        "pending_signals": total_signals,
        "pairs_tracked": pairs_tracked,
        "buffer_state": {
            key: len(signals)
            for key, signals in aggregator.signal_buffer.items()
        },
        "source_performance": source_perf,
        "timestamp": datetime.now().isoformat()
    }


if __name__ == "__main__":
    # Run with uvicorn
    # Enable reload only in development mode
    is_dev = os.getenv("ENVIRONMENT", "production") == "development"

    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        log_level="info",
        reload=is_dev
    )
