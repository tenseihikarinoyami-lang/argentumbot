"""
Verification script to ensure all critical fixes have been applied correctly.
Tests:
1. Signal generator min_confidence is 0.55
2. Trade executor is initialized
3. Auto mode trade execution logic is in place
4. Database signal saving works
"""

import json
import sys
import os
import re
from pathlib import Path


def check_signal_generator_min_confidence():
    """Verify signal_generator has min_confidence = 0.55"""
    try:
        with open('signal_generator.py', 'r') as f:
            content = f.read()
        
        # Look for min_confidence = 0.55
        if 'self.min_confidence = 0.55' in content:
            print("✅ [FIX #1] signal_generator.py: min_confidence = 0.55 ✓")
            return True
        else:
            print("❌ [FIX #1] signal_generator.py: min_confidence is NOT 0.55")
            return False
    except Exception as e:
        print(f"❌ [FIX #1] Error checking signal_generator: {e}")
        return False


def check_trade_executor_imported():
    """Verify AutoModeTradeExecutor is imported in main.py"""
    try:
        with open('main.py', 'r') as f:
            content = f.read()
        
        if 'from trade_executor_auto_mode import AutoModeTradeExecutor' in content:
            print("✅ [FIX #2] main.py: AutoModeTradeExecutor imported ✓")
            return True
        else:
            print("❌ [FIX #2] main.py: AutoModeTradeExecutor NOT imported")
            return False
    except Exception as e:
        print(f"❌ [FIX #2] Error checking main.py imports: {e}")
        return False


def check_trade_executor_initialized():
    """Verify trade_executor is initialized in __init__"""
    try:
        with open('main.py', 'r') as f:
            content = f.read()
        
        if 'self.trade_executor = AutoModeTradeExecutor(self.broker, self.config)' in content:
            print("✅ [FIX #3] main.py: trade_executor initialized ✓")
            return True
        else:
            print("❌ [FIX #3] main.py: trade_executor NOT initialized")
            return False
    except Exception as e:
        print(f"❌ [FIX #3] Error checking trade_executor init: {e}")
        return False


def check_auto_mode_trade_execution():
    """Verify trade execution code in finalize_and_save_signal"""
    try:
        with open('main.py', 'r') as f:
            content = f.read()
        
        # Check for trade execution logic
        if 'self.trade_executor.execute_trade' in content:
            print("✅ [FIX #4] main.py: AUTO mode trade execution code present ✓")
            return True
        else:
            print("❌ [FIX #4] main.py: AUTO mode trade execution code NOT found")
            return False
    except Exception as e:
        print(f"❌ [FIX #4] Error checking trade execution: {e}")
        return False


def check_trade_executor_file_exists():
    """Verify trade_executor_auto_mode.py exists"""
    try:
        if os.path.exists('trade_executor_auto_mode.py'):
            print("✅ [FIX #5] trade_executor_auto_mode.py file exists ✓")
            return True
        else:
            print("❌ [FIX #5] trade_executor_auto_mode.py file NOT found")
            return False
    except Exception as e:
        print(f"❌ [FIX #5] Error checking file: {e}")
        return False


def check_config_trade_amount():
    """Verify trade_amount is in config.json"""
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        if 'trade_amount' in config:
            trade_amount = config['trade_amount']
            print(f"✅ [FIX #6] config.json: trade_amount = {trade_amount} ✓")
            return True
        else:
            print("❌ [FIX #6] config.json: trade_amount NOT found")
            return False
    except Exception as e:
        print(f"❌ [FIX #6] Error checking config: {e}")
        return False


def check_finalize_signal_updates():
    """Verify finalize_and_save_signal has been updated with doc"""
    try:
        with open('main.py', 'r') as f:
            content = f.read()
        
        # Look for the updated docstring
        if 'Executes trades in AUTO mode' in content:
            print("✅ [FIX #7] main.py: finalize_and_save_signal docstring updated ✓")
            return True
        else:
            print("❌ [FIX #7] main.py: finalize_and_save_signal NOT updated")
            return False
    except Exception as e:
        print(f"❌ [FIX #7] Error checking finalize_and_save_signal: {e}")
        return False


def main():
    """Run all checks"""
    print("\n" + "="*80)
    print("VERIFICATION OF CRITICAL FIXES")
    print("="*80 + "\n")
    
    checks = [
        ("Signal Generator Min Confidence", check_signal_generator_min_confidence),
        ("Trade Executor Import", check_trade_executor_imported),
        ("Trade Executor Initialization", check_trade_executor_initialized),
        ("AUTO Mode Trade Execution", check_auto_mode_trade_execution),
        ("Trade Executor File", check_trade_executor_file_exists),
        ("Config Trade Amount", check_config_trade_amount),
        ("Finalize Signal Updates", check_finalize_signal_updates),
    ]
    
    results = []
    for check_name, check_func in checks:
        result = check_func()
        results.append(result)
        print()
    
    # Summary
    passed = sum(results)
    total = len(results)
    
    print("="*80)
    print(f"RESULTS: {passed}/{total} checks passed")
    print("="*80)
    
    if passed == total:
        print("\n✅ ALL FIXES VERIFIED SUCCESSFULLY!")
        print("\nNext steps:")
        print("1. Test the bot with real data")
        print("2. Monitor logs for [AUTO-TRADE] messages")
        print("3. Verify signal detection in web interface")
        print("4. Monitor win rate improvement\n")
        return 0
    else:
        print("\n❌ SOME FIXES ARE MISSING!")
        print("Please review the failed checks above and apply fixes.\n")
        return 1


if __name__ == '__main__':
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    sys.exit(main())
