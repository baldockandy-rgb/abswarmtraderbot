FROM python:3.12-slim

# Set working directory
WORKDIR /app

# Copy minimal requirements for strategy manager
COPY strategy_manager/requirements.txt /app/

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY strategy_manager /app/strategy_manager
COPY ai_agents /app/ai_agents

# Create directories for strategies
RUN mkdir -p /strategies/repository /strategies/optimized /strategies/descriptions /strategies/active

# Set environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONPATH=/app

# Default command (can be overridden)
CMD ["python", "-m", "strategy_manager.strategy_sync"]
