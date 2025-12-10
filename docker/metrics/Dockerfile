FROM python:3.11-slim

WORKDIR /app

# Install dependencies with retry logic
RUN pip install --no-cache-dir --retries 10 --timeout 60 \
    redis>=5.0.0 \
    psycopg2-binary>=2.9.0 \
    prometheus-client>=0.19.0 \
    requests>=2.31.0

# Copy metrics exporter
COPY metrics_exporter.py .

# Expose metrics port
EXPOSE 9091

# Run the exporter
CMD ["python", "metrics_exporter.py"]
