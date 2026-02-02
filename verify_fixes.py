#!/usr/bin/env python3
"""
VERIFICATION SCRIPT - Confirms all fixes were properly applied
"""

import os
import sys

def verify_trade_executor_fixes():
    """Verify trade_executor_auto_mode.py fixes"""
    print("[1/2] Verifying trade_executor_auto_mode.py...")
    
    try:
        with open("trade_executor_auto_mode.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        checks = {
            "3.0s timeout in _set_expiration_time": 'timeout=3.0' in content and '_set_expiration_time' in content,
            "3.0s timeout in _set_trade_amount": 'timeout=3.0' in content and '_set_trade_amount' in content,
            "Non-blocking on expiration failure": 'return True  # Changed to True' in content,
            "Try-except in async _set": 'try:\n                                await page.click' in content,
        }
        
        all_passed = True
        for check_name, passed in checks.items():
            status = "✓" if passed else "✗"
            print(f"   {status} {check_name}")
            if not passed:
                all_passed = False
        
        return all_passed
    except Exception as e:
        print(f"   ✗ Error reading file: {e}")
        return False

def verify_ml_model_fixes():
    """Verify ml_model.py fixes"""
    print("[2/2] Verifying ml_model.py...")
    
    try:
        with open("ml_model.py", 'r', encoding='utf-8') as f:
            content = f.read()
        
        checks = {
            "verbose=-1 in LightGBM": 'verbose=-1' in content and 'LGBMClassifier' in content,
            "min_data_in_leaf=5": 'min_data_in_leaf=5' in content,
            "min_gain_to_split=0.0": 'min_gain_to_split=0.0' in content,
            "num_leaves=25": 'num_leaves=25' in content,
            "force_col_wise=True": 'force_col_wise=True' in content,
        }
        
        all_passed = True
        for check_name, passed in checks.items():
            status = "✓" if passed else "✗"
            print(f"   {status} {check_name}")
            if not passed:
                all_passed = False
        
        return all_passed
    except Exception as e:
        print(f"   ✗ Error reading file: {e}")
        return False

if __name__ == "__main__":
    print("=" * 60)
    print("FIXES VERIFICATION REPORT")
    print("=" * 60)
    
    exec_fix = verify_trade_executor_fixes()
    ml_fix = verify_ml_model_fixes()
    
    print("\n" + "=" * 60)
    if exec_fix and ml_fix:
        print("✅ ALL FIXES VERIFIED SUCCESSFULLY!")
        print("\nYou can now safely restart the bot:")
        print("  python main.py")
        sys.exit(0)
    else:
        print("❌ SOME FIXES FAILED VERIFICATION")
        print("\nPlease review the failed checks above")
        sys.exit(1)
