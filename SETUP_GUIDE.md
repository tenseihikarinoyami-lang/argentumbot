# 🚀 Trading Bot Setup Guide

## Overview

This is a professional-grade Trading Bot for Binary Options with advanced technical analysis, machine learning integration, and real-time monitoring.

## ⚙️ System Requirements

- **Python**: 3.8 or higher
- **OS**: Windows, macOS, or Linux
- **Memory**: Minimum 4GB RAM
- **Disk Space**: At least 2GB for models and data

## 📋 Installation Steps

### Step 1: Clone/Extract Repository
```bash
cd /path/to/trading-bot
```

### Step 2: Create Virtual Environment (Recommended)
```bash
# Windows
python -m venv .venv
.venv\Scripts\activate

# macOS/Linux
python3 -m venv .venv
source .venv/bin/activate
```

### Step 3: Install Dependencies
```bash
pip install -r requirements.txt
```

### Step 4: Configure Environment Variables

**Create `.env` file from template:**
```bash
# Copy example file
cp .env.example .env
```

**Edit `.env` and add your values:**
```env
# Telegram Notifications
TELEGRAM_TOKEN=your_actual_bot_token_here
TELEGRAM_CHAT_ID=your_actual_chat_id_here

# Broker Settings
BROKER_TYPE=quotex
HEADLESS_MODE=False

# Trading Settings
MIN_CONFIDENCE=0.65
CYCLE_SLEEP_SECONDS=30

# Database
DATABASE_PATH=trading_signals.db

# Web Server
WEB_HOST=localhost
WEB_PORT=5000

# Logging
LOG_LEVEL=INFO
```

### Step 5: Configure Broker Settings

**Edit `config.json`:**
```json
{
  "broker": "quotex",
  "timeframes": [1, 5],
  "assets": [
    "EUR/USD",
    "GBP/USD",
    "BTC/USD"
    // ... add more assets as needed
  ],
  "notifications": {
    "telegram_token": "YOUR_TOKEN_HERE",
    "telegram_chat_id": "YOUR_CHAT_ID_HERE"
  }
}
```

## 🚀 Running the Bot

### Method 1: Direct Python
```bash
python main.py
```

### Method 2: Using PyInstaller Executable
```bash
# Build executable (requires PyInstaller)
pyinstaller TradingBot.spec

# Run
dist/TradingBot.exe
```

### Access Web Interface
After starting, open your browser:
```
http://localhost:5000
```

## 📁 Project Structure

```
trading_bot/
├── main.py                      # Main entry point
├── config.json                  # Configuration (add to .gitignore)
├── .env                         # Environment variables (add to .gitignore)
├── .env.example                 # Template for environment variables
├── .gitignore                   # Git ignore rules
│
├── Core Modules:
├── broker_capture.py            # Broker connection handler
├── indicators.py                # Technical indicators
├── signal_generator.py          # Signal generation logic
├── ml_model.py                  # Machine learning models
├── database.py                  # Database operations (IMPROVED)
├── logger_config.py             # Logging configuration (NEW)
│
├── Features:
├── signal_evaluator.py          # Signal evaluation
├── correlation_manager.py       # Correlation analysis
├── news_filter.py               # Economic news filter
├── notifications.py             # Telegram notifications
├── web_interface.py             # Web dashboard
│
├── Tests:
├── tests/
│   ├── __init__.py
│   ├── test_database.py         # Database tests (NEW)
│   └── ...
│
├── Documentation:
├── README.md                    # Original README
├── IMPROVEMENTS.md              # Changes made (NEW)
├── SETUP_GUIDE.md              # This file (NEW)
│
└── Data Files:
    ├── trading_signals.db       # SQLite database
    ├── logs/                    # Application logs (NEW)
    └── models/                  # ML models
```

## 🔐 Security Best Practices

### ✅ IMPLEMENTED

1. **Environment Variables**
   - Sensitive data in `.env` file
   - Never committed to git

2. **SQL Injection Prevention**
   - All queries use parameterized statements
   - No string interpolation in SQL

3. **Logging**
   - Centralized logging system
   - Persistent file and console output
   - No sensitive data in logs

4. **Git Protection**
   - `.gitignore` prevents credential commits
   - Configuration templates available

### ⚠️ REMEMBER

- Never commit `.env` or `config.json` with real credentials
- Keep backup of `.env` file separately
- Regularly rotate Telegram tokens
- Monitor `logs/` for suspicious activity

## 📝 Logging

### Log Files Location
```
logs/
└── trading_bot_YYYYMMDD.log
```

### Log Levels
- `DEBUG`: Detailed information for debugging
- `INFO`: General informational messages
- `WARNING`: Warning messages
- `ERROR`: Error messages
- `CRITICAL`: Critical errors

### View Logs
```bash
# Real-time log monitoring (Linux/macOS)
tail -f logs/trading_bot_*.log

# On Windows, use PowerShell
Get-Content logs/trading_bot_*.log -Wait
```

## 🧪 Running Tests

### Run All Tests
```bash
pytest
```

### Run Specific Test File
```bash
pytest tests/test_database.py -v
```

### Generate Coverage Report
```bash
pytest --cov=. --cov-report=html
```

### View Coverage Report
```bash
# Navigate to htmlcov/index.html in your browser
```

## 🐛 Troubleshooting

### Issue: "ModuleNotFoundError"
**Solution:**
```bash
# Ensure virtual environment is activated
# Re-install dependencies
pip install -r requirements.txt
```

### Issue: "Config file not found"
**Solution:**
```bash
# Make sure config.json exists in the root directory
# Copy from config.example.json if needed
cp config.example.json config.json
```

### Issue: "Cannot connect to broker"
**Solution:**
- Verify broker URL in config
- Check internet connection
- Ensure credentials are correct
- Review logs for detailed errors

### Issue: "Telegram notifications not working"
**Solution:**
```bash
# Verify .env file has correct values
cat .env | grep TELEGRAM

# Test connection
python -c "import requests; print(requests.get('https://api.telegram.org/bot$TOKEN/getMe').status_code)"
```

### Issue: "Database locked"
**Solution:**
- Close all instances of the bot
- Delete `trading_signals.db-journal` file
- Restart the bot

## 📊 Code Quality Improvements

### Recent Changes (This Session)

✅ **Fixed Critical Issues:**
- SQL injection vulnerability in `database.py`
- Hardcoded credentials in `config.json`
- Duplicate imports in `main.py`

✅ **Added Features:**
- Comprehensive logging system
- Type hints throughout codebase
- Detailed docstrings
- Unit tests for database operations
- Security-focused `.gitignore`

✅ **Improved:**
- Error handling and validation
- Code documentation
- Development setup process

## 🔄 Workflow Examples

### Example 1: Start Trading Bot
```bash
# Activate virtual environment
source .venv/bin/activate  # or .venv\Scripts\activate on Windows

# Start bot
python main.py

# Access web interface
# http://localhost:5000
```

### Example 2: Check Recent Logs
```bash
# View latest errors
tail -20 logs/trading_bot_*.log | grep ERROR

# View recent activity
tail -50 logs/trading_bot_*.log
```

### Example 3: Run Tests
```bash
# Run all tests
pytest -v

# Run specific module tests
pytest tests/test_database.py -v

# Run with coverage
pytest --cov=database --cov-report=term-missing
```

### Example 4: Update Configuration
```bash
# Make backup of current config
cp config.json config.json.backup

# Edit configuration
nano config.json  # or use your editor

# Restart bot to apply changes
# Ctrl+C to stop current instance
# python main.py to restart
```

## 📞 Support & Documentation

- **Logs**: Check `logs/` directory for detailed error information
- **Configuration**: Review `config.json` and `.env` files
- **Code**: Read docstrings in Python files for API documentation
- **Tests**: Run tests to verify functionality

## 🎓 Learning Resources

- [Python Logging Best Practices](https://docs.python.org/3/howto/logging.html)
- [SQL Injection Prevention](https://owasp.org/www-community/attacks/SQL_Injection)
- [Type Hints in Python](https://docs.python.org/3/library/typing.html)
- [Security Best Practices](https://owasp.org/www-project-top-ten/)

## ✅ Pre-Launch Checklist

- [ ] Virtual environment created and activated
- [ ] All dependencies installed (`pip install -r requirements.txt`)
- [ ] `.env` file created with actual credentials
- [ ] `config.json` reviewed and updated
- [ ] `.gitignore` in place to protect secrets
- [ ] Tests run successfully (`pytest`)
- [ ] Web interface accessible (`http://localhost:5000`)
- [ ] Logs directory created and writable
- [ ] Database initialized
- [ ] Telegram notifications tested

## 📈 Performance Tips

1. **Reduce Number of Assets**: Fewer assets = faster analysis
2. **Increase Cycle Sleep**: Longer intervals = less CPU usage
3. **Use Headless Mode**: `HEADLESS_MODE=True` in `.env`
4. **Monitor Resource Usage**: Check memory and CPU consumption
5. **Regular Database Cleanup**: Archive old signals periodically

## 🚨 Emergency Procedures

### Stop Bot Immediately
```bash
# Ctrl+C in terminal
# This gracefully shuts down all threads
```

### Emergency Stop (Force)
```bash
# Task Manager (Windows)
# Activity Monitor (macOS)
# kill command (Linux)
```

### Data Backup
```bash
# Backup database
cp trading_signals.db trading_signals.db.backup

# Backup configuration
cp config.json config.json.backup
```

---

**Last Updated**: 2024
**Version**: 2.0 (Refactored with Security & Logging)