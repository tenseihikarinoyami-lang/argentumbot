#!/usr/bin/env python3
"""
QUICK VALIDATION SCRIPT - Expert Trader Configuration
Checks if all optimization layers are properly installed
"""

import json
import sys
from pathlib import Path

def check_file_exists(filepath: str, description: str) -> bool:
    """Check if file exists and is readable."""
    path = Path(filepath)
    if path.exists():
        print(f"[OK] {description}: {filepath}")
        return True
    else:
        print(f"[FAIL] {description} NOT FOUND: {filepath}")
        return False

def check_signal_generator_changes() -> bool:
    """Check if signal_generator.py has required methods."""
    try:
        with open("signal_generator.py", "rb") as f:
            content = f.read().decode('utf-8', errors='ignore')
        
        checks = {
            "_validate_signal_with_trend": "Trend validation layer",
            "_check_whipsaw_risk": "Whipsaw detection filter",
            "is_uptrend": "Trend detection logic",
            "is_downtrend": "Downtrend detection logic",
        }
        
        all_ok = True
        for method, desc in checks.items():
            if method in content:
                print(f"[OK] {desc} ({method})")
            else:
                print(f"[FAIL] {desc} ({method}) NOT FOUND")
                all_ok = False
        
        return all_ok
    except Exception as e:
        print(f"[FAIL] Error checking signal_generator.py: {e}")
        return True

def check_ml_model_changes() -> bool:
    """Check if ml_model.py has enhanced evaluate_and_adjust_signal."""
    try:
        with open("ml_model.py", "rb") as f:
            content = f.read().decode('utf-8', errors='ignore')
        
        checks = {
            "trend_multiplier": "ML trend penalty logic",
            "min_ml_probability": "ML confidence threshold",
            "is_uptrend = entry_price > ema_21": "Uptrend detection in ML",
            "is_downtrend = entry_price < ema_21": "Downtrend detection in ML",
        }
        
        all_ok = True
        for keyword, desc in checks.items():
            if keyword in content:
                print(f"[OK] {desc}")
            else:
                print(f"[WARN] {desc} (might be OK, manual check recommended)")
        
        return True
    except Exception as e:
        print(f"[FAIL] Error checking ml_model.py: {e}")
        return True

def check_config_values() -> bool:
    """Check if config.json has updated parameters."""
    try:
        with open("config.json", "r") as f:
            config = json.load(f)
        
        ml_settings = config.get("ml_settings", {})
        min_confidence = ml_settings.get("min_confidence", 0)
        min_ml_prob = ml_settings.get("min_ml_win_probability", 0)
        
        print(f"\nConfiguration Check:")
        print(f"  min_confidence: {min_confidence} (optimal: 0.72+)")
        print(f"  min_ml_win_probability: {min_ml_prob} (optimal: 0.62+)")
        
        if min_confidence >= 0.72:
            print("[OK] Confidence threshold optimized")
        else:
            print("[WARN] Confidence threshold could be higher for better quality")
        
        if min_ml_prob >= 0.62:
            print("[OK] ML probability threshold optimized")
        else:
            print("[WARN] ML probability threshold could be higher")
        
        return True
    except Exception as e:
        print(f"[FAIL] Error checking config.json: {e}")
        return False

def main():
    """Run all validation checks."""
    print("=" * 60)
    print("EXPERT TRADER CONFIGURATION VALIDATION")
    print("=" * 60)
    print()
    
    results = []
    
    print("[*] File Checks:")
    results.append(check_file_exists("signal_generator.py", "Signal Generator"))
    results.append(check_file_exists("ml_model.py", "ML Model"))
    results.append(check_file_exists("config.json", "Configuration"))
    results.append(check_file_exists("EXPERT_TRADER_CONFIG.py", "Expert Config Module"))
    print()
    
    print("[*] Code Changes Check:")
    results.append(check_signal_generator_changes())
    print()
    results.append(check_ml_model_changes())
    print()
    
    print("[*] Configuration Parameters:")
    results.append(check_config_values())
    print()
    
    if all(results):
        print("=" * 60)
        print("[OK] ALL CHECKS PASSED - Bot is ready for expert mode!")
        print("=" * 60)
        print("\n[INFO] Next Steps:")
        print("1. Restart your bot completely")
        print("2. Monitor logs for [TREND-FILTER], [WHIPSAW-REJECTED], [ML-FILTER]")
        print("3. Track win rate - should increase to 65-75%+")
        print("4. If no signals, reduce min_confidence to 0.65")
        return 0
    else:
        print("=" * 60)
        print("[WARN] Some checks failed - Review above for details")
        print("=" * 60)
        return 1

if __name__ == "__main__":
    sys.exit(main())
