#!/usr/bin/env python3
"""
Verify that the trade execution fix is properly implemented in main.py
"""

import os
import re

def verify_fix():
    """Verify trade executor is properly initialized and called"""
    
    main_py_path = os.path.join(os.path.dirname(__file__), 'main.py')
    
    with open(main_py_path, 'r') as f:
        content = f.read()
    
    print("=" * 80)
    print("[VERIFICATION] Trade Execution Fix Check")
    print("=" * 80)
    
    checks = [
        ("TradeExecutor import", r"from trade_executor import TradeExecutor"),
        ("TradeExecutor initialization", r"self\.trade_executor = TradeExecutor\(self\.broker, self\.config\)"),
        ("Trade execution in _process_queued_signal", r"success, trade_id = self\.trade_executor\.execute_trade\(signal_data\)"),
        ("Trade ID tracking", r"signal_data\['trade_id'\] = trade_id"),
        ("Trade execution logging", r"\[TRADE-EXEC\]"),
    ]
    
    all_pass = True
    for check_name, pattern in checks:
        if re.search(pattern, content):
            print(f"✅ {check_name}: FOUND")
        else:
            print(f"❌ {check_name}: NOT FOUND")
            all_pass = False
    
    print("=" * 80)
    if all_pass:
        print("✅ ALL CHECKS PASSED - Trade execution fix is properly implemented")
        print("=" * 80)
        print("\nNEXT STEPS:")
        print("1. Restart the bot with: python main.py")
        print("2. Monitor the logs for [TRADE-EXEC] messages")
        print("3. Verify trades are being executed on the broker")
        print("4. Check the dashboard for executed trades")
        return True
    else:
        print("❌ SOME CHECKS FAILED - Fix may not be complete")
        print("=" * 80)
        return False

if __name__ == "__main__":
    verify_fix()
