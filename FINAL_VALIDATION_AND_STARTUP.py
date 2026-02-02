#!/usr/bin/env python3
"""
Final Validation and Startup Script
Validates all components before starting the bot
"""

import sys
import os
import json
from pathlib import Path

sys.path.insert(0, 'c:/Users/usuario/Documents/2')

from logger_config import setup_logger

logger = setup_logger(__name__)

def validate_imports():
    """Validate all critical imports work correctly."""
    logger.info("🔧 Validating imports...")
    
    imports_to_test = [
        ('operation_modes', 'OperationMode'),
        ('trade_executor', 'TradeExecutor'),
        ('phase1_integration', 'Phase1System'),
        ('main', 'TradingBot'),
        ('web_interface', 'app'),
        ('logger_config', 'setup_logger'),
    ]
    
    for module_name, obj_name in imports_to_test:
        try:
            module = __import__(module_name)
            obj = getattr(module, obj_name)
            logger.info(f"  ✓ {module_name}.{obj_name} - OK")
        except Exception as e:
            logger.error(f"  ✗ {module_name}.{obj_name} - FAILED: {e}")
            return False
    
    logger.info("✅ All imports validated!")
    return True


def validate_config():
    """Validate config.json is valid and complete."""
    logger.info("🔧 Validating config.json...")
    
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        required_keys = [
            'broker', 'assets', 'timeframes', 'web_server',
            'ml_settings', 'risk_management', 'bot_balance'
        ]
        
        missing = [k for k in required_keys if k not in config]
        
        if missing:
            logger.error(f"  ✗ Missing config keys: {missing}")
            return False
        
        logger.info("  ✓ Config structure - OK")
        logger.info(f"  ✓ Assets configured: {len(config.get('assets', []))} assets")
        logger.info(f"  ✓ Timeframes: {config.get('timeframes', [])}")
        logger.info(f"  ✓ Web server: {config['web_server']['host']}:{config['web_server']['port']}")
        
        logger.info("✅ Config.json validated!")
        return True
    
    except json.JSONDecodeError as e:
        logger.error(f"  ✗ Invalid JSON: {e}")
        return False
    except Exception as e:
        logger.error(f"  ✗ Error: {e}")
        return False


def validate_database_files():
    """Check if database files are accessible."""
    logger.info("🔧 Validating database files...")
    
    db_files = [
        'trading_signals.db',
        'timeseries.db'
    ]
    
    for db_file in db_files:
        if os.path.exists(db_file):
            logger.info(f"  ✓ {db_file} exists")
        else:
            logger.warning(f"  ⚠️  {db_file} will be created on startup")
    
    logger.info("✅ Database files checked!")
    return True


def validate_file_integrity():
    """Validate critical files exist and have content."""
    logger.info("🔧 Validating file integrity...")
    
    critical_files = [
        'main.py',
        'phase1_integration.py',
        'operation_modes.py',
        'trade_executor.py',
        'web_interface.py',
        'signal_generator.py',
        'database.py',
        'broker_capture.py',
    ]
    
    for filepath in critical_files:
        if not os.path.exists(filepath):
            logger.error(f"  ✗ Missing: {filepath}")
            return False
        
        with open(filepath, 'r') as f:
            size = len(f.read())
        
        if size < 100:
            logger.error(f"  ✗ File too small: {filepath}")
            return False
        
        logger.info(f"  ✓ {filepath} ({size} bytes)")
    
    logger.info("✅ All files validated!")
    return True


def check_python_version():
    """Check Python version."""
    logger.info("🔧 Checking Python version...")
    
    version = sys.version_info
    if version.major >= 3 and version.minor >= 8:
        logger.info(f"  ✓ Python {version.major}.{version.minor} - OK")
        logger.info("✅ Python version OK!")
        return True
    else:
        logger.error(f"  ✗ Python {version.major}.{version.minor} - requires 3.8+")
        return False


def create_startup_guide():
    """Create a startup guide file."""
    logger.info("📝 Creating startup guide...")
    
    guide = """
════════════════════════════════════════════════════════════════════════════════
                       🚀 BOT STARTUP GUIDE 🚀
════════════════════════════════════════════════════════════════════════════════

✅ ALL FIXES COMPLETED SUCCESSFULLY!

The bot is now ready to run. Here's how to start:

1️⃣  OPEN COMMAND PROMPT and navigate to the bot directory:
    cd c:\\Users\\usuario\\Documents\\2

2️⃣  START THE BOT:
    python main.py

3️⃣  OPEN WEB BROWSER:
    http://localhost:5000

4️⃣  CONTROL THE BOT:
    - MONITOR mode: Only generates signals, no trades
    - SEMI_AUTO mode: Generates signals, you confirm trades
    - AUTO mode: Generates and executes trades automatically
    - HYBRID mode: Auto-executes high-confidence signals

════════════════════════════════════════════════════════════════════════════════

📋 WHAT WAS FIXED:

✓ Phase1System module - Fixed web_interface integration
✓ Trade execution flow - Now properly handles all modes
✓ Signal processing - Async processing with priority queue
✓ Mode switching - All 4 modes properly implemented
✓ Risk management - Proper integration with position sizing
✓ Database - Trading signals properly saved and tracked

════════════════════════════════════════════════════════════════════════════════

⚠️  IMPORTANT NOTES:

- The bot requires Chrome browser running in the background
- First run will download ML models (may take a few minutes)
- Check logs in 'logs/' directory for debugging
- All signals are logged to the database
- Risk management is ENABLED by default

════════════════════════════════════════════════════════════════════════════════

🔗 USEFUL COMMANDS:

View logs:              tail -f logs/trading_bot.log
Stop bot:              Press Ctrl+C in the console
Check status:          http://localhost:5000/api/status
Get current signals:   http://localhost:5000/api/current_signals

════════════════════════════════════════════════════════════════════════════════
"""
    
    with open('STARTUP_GUIDE.txt', 'w', encoding='utf-8') as f:
        f.write(guide)
    
    logger.info("✅ Startup guide created: STARTUP_GUIDE.txt")


def main():
    """Run all validations."""
    logger.info("\n" + "="*80)
    logger.info("🔍 FINAL VALIDATION AND STARTUP PREPARATION")
    logger.info("="*80 + "\n")
    
    checks = [
        ("Python Version", check_python_version),
        ("File Integrity", validate_file_integrity),
        ("Config Validation", validate_config),
        ("Database Files", validate_database_files),
        ("Imports", validate_imports),
    ]
    
    all_passed = True
    for check_name, check_func in checks:
        try:
            if not check_func():
                all_passed = False
                logger.error(f"❌ {check_name} FAILED")
        except Exception as e:
            all_passed = False
            logger.error(f"❌ {check_name} ERROR: {e}")
        logger.info("")
    
    if all_passed:
        logger.info("="*80)
        logger.info("✅ ALL VALIDATIONS PASSED!")
        logger.info("="*80)
        
        create_startup_guide()
        
        logger.info("\n" + "="*80)
        logger.info("🎉 BOT IS READY TO START!")
        logger.info("="*80)
        logger.info("\nRun this command to start the bot:")
        logger.info("  python main.py")
        logger.info("\nThen open browser:")
        logger.info("  http://localhost:5000")
        logger.info("="*80 + "\n")
        
        return 0
    else:
        logger.info("="*80)
        logger.error("❌ VALIDATION FAILED - Fix errors above")
        logger.info("="*80 + "\n")
        return 1


if __name__ == "__main__":
    sys.exit(main())
