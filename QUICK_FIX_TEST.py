#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
Quick test to verify the fixes applied:
1. No duplicate routes
2. history_tracker initialized
3. Asset selector improvements
"""

import sys
import json

def check_web_interface():
    """Check if routes are not duplicated."""
    print("[1/3] Checking web_interface.py for duplicate routes...")
    with open('web_interface.py', 'r') as f:
        content = f.read()
    
    count = content.count("@app.route('/api/trades_history'")
    if count == 1:
        print("     ✅ Only 1 route found for /api/trades_history")
        return True
    else:
        print(f"     ❌ Found {count} routes for /api/trades_history")
        return False

def check_main_init():
    """Check if history_tracker is initialized in main.py."""
    print("[2/3] Checking main.py for history_tracker initialization...")
    with open('main.py', 'r') as f:
        content = f.read()
    
    if 'self.history_tracker = HistoryTracker' in content:
        print("     ✅ history_tracker is initialized")
        return True
    else:
        print("     ❌ history_tracker not found in __init__")
        return False

def check_broker_capture():
    """Check if asset selector is fixed."""
    print("[3/3] Checking broker_capture.py for asset selector fix...")
    with open('broker_capture.py', 'r') as f:
        content = f.read()
    
    # Check for old bad selectors
    if 'text=/{asset_part}/i' in content:
        print("     ❌ Old broken selectors still present")
        return False
    
    if 'has_text=re.compile' in content:
        print("     ✅ New locator-based selectors in place")
        return True
    else:
        print("     ⚠️  Asset selector changes may not be complete")
        return False

if __name__ == '__main__':
    print("\n" + "="*60)
    print("QUICK FIX VERIFICATION")
    print("="*60 + "\n")
    
    results = [
        check_web_interface(),
        check_main_init(),
        check_broker_capture()
    ]
    
    print("\n" + "="*60)
    if all(results):
        print("✅ ALL FIXES VERIFIED - Bot should work now!")
        print("\nTo start the bot, run: python main.py")
    else:
        print("⚠️  Some fixes may not be complete")
    print("="*60 + "\n")
    
    sys.exit(0 if all(results) else 1)
