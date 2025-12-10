FROM freqtradeorg/freqtrade:stable

# Install additional Python dependencies required by AISwarmStrategy
RUN pip install --no-cache-dir redis requests psycopg2-binary

# The rest of the configuration comes from docker-compose volumes
WORKDIR /freqtrade
