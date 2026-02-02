# ARGENTUM Trading Bot - Docker Deployment Guide

Professional deployment guide for ARGENTUM automated trading bot using Docker and Docker Compose.

## 📋 Table of Contents

- [Quick Start](#quick-start)
- [System Requirements](#system-requirements)
- [Installation](#installation)
- [Configuration](#configuration)
- [Running the Bot](#running-the-bot)
- [Monitoring](#monitoring)
- [Troubleshooting](#troubleshooting)

## 🚀 Quick Start

### Prerequisites
- Docker 20.10+
- Docker Compose 2.0+
- 2GB+ RAM available
- 2+ CPU cores recommended

### Deploy in 3 Commands

```bash
# 1. Clone/navigate to bot directory
cd /path/to/argentum

# 2. Build the Docker image
docker-compose build

# 3. Start the bot
docker-compose up -d
```

Bot will be available at: **http://localhost:5000**

## 📊 System Requirements

### Minimum
- **CPU**: 1 core
- **RAM**: 1.5GB
- **Storage**: 2GB
- **Internet**: Stable connection required

### Recommended
- **CPU**: 2+ cores
- **RAM**: 2-4GB
- **Storage**: 5GB (for models + logs)
- **Internet**: 10+ Mbps recommended

## 🔧 Installation

### Step 1: Clone Repository

```bash
git clone https://github.com/yamikuran/2.git argentum
cd argentum
```

### Step 2: Install Docker

**Ubuntu/Debian:**
```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo usermod -aG docker $USER
```

**macOS:**
```bash
brew install docker docker-compose
```

**Windows:**
Download from https://www.docker.com/products/docker-desktop

### Step 3: Build Docker Image

```bash
# Full build (includes all dependencies)
docker-compose build --no-cache

# Quick rebuild (uses cache)
docker-compose build
```

## ⚙️ Configuration

### Create config.json

```bash
# Copy example config
cp config.example.json config.json

# Edit with your settings
nano config.json  # or use your editor
```

### Environment Variables

Create `.env` file (optional):

```env
# Bot Configuration
BOT_MODE=MONITOR
CAPITAL=1000
MAX_RISK_PER_TRADE=0.02

# API Configuration
API_HOST=0.0.0.0
API_PORT=5000

# Logging
LOG_LEVEL=INFO

# TensorFlow
TF_ENABLE_ONEDNN_OPTS=0
```

## 🏃 Running the Bot

### Start Bot (Background)

```bash
docker-compose up -d
```

### Start Bot (Foreground - View Logs)

```bash
docker-compose up
```

### Stop Bot

```bash
docker-compose down
```

### Restart Bot

```bash
docker-compose restart
```

## 📈 Monitoring

### View Logs

```bash
# Real-time logs
docker-compose logs -f

# Last 100 lines
docker-compose logs --tail=100

# Bot container only
docker-compose logs -f argentum

# Follow logs with timestamps
docker-compose logs -f --timestamps
```

### Check Bot Status

```bash
# Health status
docker-compose ps

# Detailed container info
docker inspect argentum-trading-bot

# Resource usage
docker stats argentum-trading-bot
```

### Access Web Interface

Open browser: **http://localhost:5000**

- **Dashboard**: Real-time trading signals
- **Mode Control**: MONITOR, SEMI_AUTO, AUTO, HYBRID
- **Statistics**: Win rate, profit/loss tracking
- **Settings**: Configure bot parameters

## 🔍 Monitoring via API

### Get Bot Status

```bash
curl http://localhost:5000/api/status
```

### Get Current Mode

```bash
curl http://localhost:5000/api/mode
```

### Get Active Signals

```bash
curl http://localhost:5000/api/signals
```

### Get Statistics

```bash
curl http://localhost:5000/api/statistics
```

### Change Mode

```bash
curl -X POST http://localhost:5000/api/mode \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "MONITOR",
    "capital": 1000,
    "max_risk_per_trade": 0.02,
    "confidence_threshold": 0.70
  }'
```

## 🧪 Testing

### Run Mode Tests

```bash
# Inside container
docker-compose exec argentum python test_modes_execution.py

# Via Docker run
docker run --network host argentum-trading-bot python test_modes_execution.py
```

### Health Check

```bash
# Via container
docker-compose exec argentum curl http://localhost:5000/api/status

# Via docker command
docker exec argentum-trading-bot curl http://localhost:5000/api/status
```

## 🛠️ Troubleshooting

### Bot Won't Start

```bash
# Check logs
docker-compose logs argentum

# Rebuild image
docker-compose build --no-cache

# Check config file
docker-compose exec argentum cat /app/config.json
```

### Web Interface Not Accessible

```bash
# Check if port is in use
lsof -i :5000  # Linux/macOS
netstat -ano | findstr :5000  # Windows

# Change port in docker-compose.yml
# ports:
#   - "8000:5000"

# Restart
docker-compose down && docker-compose up -d
```

### High CPU/Memory Usage

```bash
# Check resource limits
docker stats

# Reduce in docker-compose.yml:
# deploy:
#   resources:
#     limits:
#       cpus: '1'
#       memory: 1G
```

### Chrome Connection Failed

```bash
# Check if Chromium is working
docker-compose exec argentum chromium-browser --version

# Restart bot
docker-compose restart argentum

# Check logs for Chrome errors
docker-compose logs -f | grep -i chrome
```

## 📊 Production Deployment

### Using docker-compose.override.yml

Create `docker-compose.override.yml` for production settings:

```yaml
version: '3.8'

services:
  argentum:
    restart: always
    
    deploy:
      resources:
        limits:
          cpus: '2'
          memory: 3G
        reservations:
          cpus: '1.5'
          memory: 2G
    
    logging:
      options:
        max-size: "50m"
        max-file: "10"
    
    environment:
      - LOG_LEVEL=WARNING
      - PYTHONUNBUFFERED=1
```

### Docker Swarm Deployment

```bash
# Initialize swarm
docker swarm init

# Deploy stack
docker stack deploy -c docker-compose.yml argentum

# Check status
docker stack ps argentum

# Remove stack
docker stack rm argentum
```

### Kubernetes Deployment

See `k8s/deployment.yaml` for Kubernetes configuration.

```bash
kubectl apply -f k8s/
kubectl get pods -l app=argentum
kubectl logs -f -l app=argentum
```

## 🔐 Security Best Practices

1. **Volumes**: Use read-only mounts where possible
2. **Secrets**: Store sensitive data in environment variables
3. **Network**: Use internal network for redis/cache
4. **Updates**: Regularly rebuild with `docker-compose build --pull`
5. **Logs**: Monitor and rotate logs regularly

## 📝 Maintenance

### Weekly Tasks

```bash
# Check logs for errors
docker-compose logs | grep ERROR

# Update Docker image
docker-compose build --pull

# Restart bot
docker-compose restart
```

### Monthly Tasks

```bash
# Prune unused Docker resources
docker system prune -a

# Backup models and data
docker cp argentum-trading-bot:/app/bot_models ./backup/

# Check disk usage
docker system df
```

## 📞 Support

- **Issues**: Check logs with `docker-compose logs`
- **Config**: Verify `config.json` syntax
- **Performance**: Monitor with `docker stats`
- **Updates**: Pull latest from repository

## 🔄 Update Bot

```bash
# Pull latest code
git pull origin main

# Rebuild image
docker-compose build --no-cache

# Restart bot
docker-compose down && docker-compose up -d

# Check status
docker-compose ps
docker-compose logs -f
```

---

**ARGENTUM v1.0** - Professional Automated Trading Bot
