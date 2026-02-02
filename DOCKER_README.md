# ARGENTUM Trading Bot - Docker Quick Start

Deploy ARGENTUM professional automated trading bot in Docker in seconds.

## 🚀 Quick Start (3 steps)

### Windows
```batch
docker-start.bat
# Select "1. Start bot" from menu
```

### Linux/macOS
```bash
chmod +x docker-start.sh
./docker-start.sh start
```

### Manual (All Platforms)
```bash
docker-compose build
docker-compose up -d
```

## 🌐 Access Bot

**Web Interface**: http://localhost:5000

### Main Features
- 📊 **Real-time Dashboard** with live signals
- 🎛️ **4 Operation Modes**: MONITOR, SEMI_AUTO, AUTO, HYBRID
- 📈 **Statistics & Analytics** dashboard
- ⚙️ **Mode Configuration** with parameter control
- 📱 **Responsive Design** for mobile/desktop

## 🎯 Operation Modes

### 1. MONITOR Mode
- **Purpose**: Visualize signals without trading
- **Use Case**: Learning and strategy validation
- **Risk**: None (no trades executed)

### 2. SEMI_AUTO Mode
- **Purpose**: Get alerts, confirm before executing
- **Use Case**: Active monitoring with manual confirmation
- **Control**: Full control over each trade

### 3. AUTO Mode
- **Purpose**: Fully automated trading
- **Use Case**: Passive income with set parameters
- **Parameters**: 
  - Capital allocation
  - Risk per trade
  - Confidence threshold

### 4. HYBRID Mode
- **Purpose**: Mix of automatic and manual
- **Use Case**: Adaptive strategy based on confidence
- **Smart**: Adjusts to market conditions

## 📊 Testing Modes

Verify all modes work correctly:

```bash
# Windows
docker-start.bat
# Select "6. Run tests"

# Linux/macOS
./docker-start.sh test
```

Tests will verify:
- ✅ API availability
- ✅ Mode switching
- ✅ Signal generation
- ✅ Statistics tracking
- ✅ Dashboard loading

## 🛠️ Common Commands

### Start Bot
```bash
# Windows
docker-start.bat → Select 1

# Linux/macOS
./docker-start.sh start

# Manual
docker-compose up -d
```

### View Logs
```bash
# Windows
docker-start.bat → Select 5

# Linux/macOS
./docker-start.sh logs

# Manual
docker-compose logs -f
```

### Check Status
```bash
# Windows
docker-start.bat → Select 4

# Linux/macOS
./docker-start.sh status

# Manual
docker-compose ps
```

### Stop Bot
```bash
# Windows
docker-start.bat → Select 2

# Linux/macOS
./docker-start.sh stop

# Manual
docker-compose down
```

## 📋 System Requirements

| Resource | Minimum | Recommended |
|----------|---------|-------------|
| CPU | 1 core | 2+ cores |
| RAM | 1.5GB | 2-4GB |
| Disk | 2GB | 5GB |
| Internet | Stable | 10+ Mbps |

## 🔧 Configuration

1. **Edit config.json**
   ```json
   {
     "broker": "quotex",
     "web_server": {
       "host": "0.0.0.0",
       "port": 5000
     },
     "operation_modes": {
       "default_mode": "MONITOR"
     }
   }
   ```

2. **Restart Bot**
   ```bash
   docker-compose restart
   ```

3. **Verify Changes**
   ```bash
   docker-compose logs -f
   ```

## 📈 Monitoring

### Real-time Dashboard
Visit: http://localhost:5000

### API Endpoints
- `GET /api/status` - Bot status
- `GET /api/mode` - Current mode
- `GET /api/signals` - Active signals
- `GET /api/statistics` - Trade statistics
- `POST /api/mode` - Change mode

### Example: Change Mode
```bash
curl -X POST http://localhost:5000/api/mode \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "AUTO",
    "capital": 1000,
    "max_risk_per_trade": 0.02,
    "confidence_threshold": 0.70
  }'
```

## 🐛 Troubleshooting

### Bot Won't Start
```bash
# Check logs
docker-compose logs -f

# Rebuild
docker-compose build --no-cache
docker-compose up -d
```

### Port 5000 Already in Use
```bash
# Edit docker-compose.yml
# Change: ports: ["8000:5000"]

docker-compose up -d
# Access at: http://localhost:8000
```

### High Resource Usage
```bash
# Check resource limits
docker stats

# Reduce in docker-compose.yml
# deploy:
#   resources:
#     limits:
#       cpus: '1'
#       memory: 1G
```

### Chrome Connection Failed
```bash
# Restart bot
docker-compose restart

# Check Chromium installation
docker-compose exec argentum chromium-browser --version
```

## 🔒 Security

### Best Practices
1. Always use `config.json` for sensitive data
2. Don't commit API keys to Git
3. Use strong passwords for broker accounts
4. Monitor logs for suspicious activity
5. Keep Docker images updated

### Network Security
```yaml
# Edit docker-compose.yml for internal network only
ports:
  - "127.0.0.1:5000:5000"  # Localhost only
```

## 📦 Docker Files

- **Dockerfile** - Image definition (2GB optimized)
- **docker-compose.yml** - Container orchestration
- **docker-start.sh** - Linux/macOS automation script
- **docker-start.bat** - Windows automation script
- **.dockerignore** - Exclude unnecessary files

## 🚀 Advanced Deployment

### Docker Swarm
```bash
docker swarm init
docker stack deploy -c docker-compose.yml argentum
```

### Kubernetes
```bash
kubectl apply -f k8s/
kubectl get pods -l app=argentum
```

### Production
See `DOCKER_DEPLOYMENT.md` for production configuration.

## 📊 Performance Tips

1. **Increase Resources**
   ```yaml
   deploy:
     resources:
       limits:
         cpus: '2'
         memory: 3G
   ```

2. **Enable Redis Cache**
   ```bash
   # Uncomment redis service in docker-compose.yml
   docker-compose up -d
   ```

3. **Optimize Config**
   - Reduce timeframe monitoring
   - Increase signal cache TTL
   - Enable batch processing

## 🆘 Getting Help

1. **Check Logs**
   ```bash
   docker-compose logs | grep ERROR
   ```

2. **Verify Config**
   ```bash
   docker-compose exec argentum cat /app/config.json
   ```

3. **Run Diagnostics**
   ```bash
   docker-compose exec argentum python test_modes_execution.py
   ```

## 📅 Maintenance

### Weekly
```bash
docker-compose logs | grep ERROR
docker-compose restart
```

### Monthly
```bash
docker-compose build --pull --no-cache
docker system prune -a
```

## 📝 Logs Location

**Inside Container**: `/app/logs/`

**Access Logs**:
```bash
# View logs
docker-compose logs -f

# Export logs
docker cp argentum-trading-bot:/app/logs ./backup/
```

## ✅ Verification

Test everything works:

```bash
# 1. Start bot
docker-compose up -d

# 2. Check health
curl http://localhost:5000/api/status

# 3. Run tests
docker-compose exec -T argentum python test_modes_execution.py

# 4. Visit dashboard
# Open: http://localhost:5000
```

Expected results:
- ✅ API responding
- ✅ All tests passing
- ✅ Dashboard loads
- ✅ Modes selectable

## 🎉 Next Steps

1. **Configure Bot** - Edit `config.json`
2. **Test Modes** - Run mode tests
3. **Monitor Signals** - Check dashboard
4. **Adjust Settings** - Fine-tune parameters
5. **Go Live** - Switch to AUTO mode

---

**ARGENTUM v1.0** - Professional Automated Trading Bot
Docker Edition

For detailed documentation, see: `DOCKER_DEPLOYMENT.md`
