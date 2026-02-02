FROM python:3.11-slim

LABEL maintainer="ARGENTUM Trading Bot"
LABEL description="Professional Automated Trading Bot with LSTM, RL & Browser Automation"
LABEL version="1.0"

WORKDIR /app

# Environment variables
ENV PYTHONUNBUFFERED=1
ENV PYTHONDONTWRITEBYTECODE=1
ENV TF_ENABLE_ONEDNN_OPTS=0
ENV PYTHONPATH=/app
ENV CHROME_BIN=/usr/bin/chromium-browser

# Install system dependencies for trading bot
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Build tools
    build-essential \
    libopenblas-dev \
    liblapack-dev \
    gfortran \
    # Network tools for health checks
    curl \
    wget \
    # Chromium for browser automation
    chromium-browser \
    chromium-driver \
    xvfb \
    libxss1 \
    fonts-liberation \
    libnss3 \
    libappindicator1 \
    libindicator7 \
    # Additional dependencies
    libpango-1.0-0 \
    libpango-gobject-0 \
    libharfbuzz0b \
    libdbus-1-3 \
    libxkbcommon0 \
    libgbm1 \
    # Keep package list fresh
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first for better caching
COPY requirements.txt .

# Upgrade pip and install ML dependencies
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip install --no-cache-dir tensorflow>=2.13.0 && \
    pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY . .

# Create necessary directories
RUN mkdir -p \
    /app/bot_models \
    /app/logs \
    /app/data \
    /app/database \
    /tmp/chromium \
    && chmod -R 755 /app

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=60s --retries=3 \
    CMD curl -f http://localhost:5000/api/status || exit 1

# Expose web interface port
EXPOSE 5000

# Default command
CMD ["python", "run_argentum.py", "--config", "/app/config.json"]
