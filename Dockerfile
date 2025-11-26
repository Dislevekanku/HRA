# Dockerfile for Healthcare Research Agent
FROM python:3.11-slim

WORKDIR /app

# Install system dependencies (needed for some Python packages)
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better Docker layer caching
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Copy application code (only necessary directories)
COPY agent_app ./agent_app
COPY config ./config
COPY run.py .

# Expose port (Cloud Run uses PORT env var)
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:${PORT:-8000}/health || exit 1

# Run the application
# Cloud Run sets PORT environment variable dynamically
ENV PORT=8000
CMD ["sh", "-c", "uvicorn agent_app.api.fastapi_app:app --host 0.0.0.0 --port ${PORT:-8000}"]

