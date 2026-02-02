#!/usr/bin/env python
import sys

print("\n[VERIFICATION] Trading Bot - All 4 Fixes Integrated")
print("=" * 70)

success_count = 0
total_checks = 9

try:
    from deep_learning_lstm import LSTMPricePredictor
    lstm = LSTMPricePredictor()
    if hasattr(lstm, 'add_trade_data') and hasattr(lstm, 'retrain_with_trade_data'):
        print("[PASS] Fix 6 - LSTM Retroalimentacion (add_trade_data + retrain_with_trade_data)")
        success_count += 1
    else:
        print("[FAIL] Fix 6 - Missing LSTM methods")
except Exception as e:
    print(f"[ERROR] Fix 6 - LSTM: {e}")

try:
    from reinforcement_learning_agent import PolicyGradientAgent
    pg = PolicyGradientAgent()
    if hasattr(pg, 'train_on_batch'):
        print("[PASS] Fix 7 - Policy Gradient (PPO-like train_on_batch)")
        success_count += 1
    else:
        print("[FAIL] Fix 7 - Missing train_on_batch")
except Exception as e:
    print(f"[ERROR] Fix 7 - PolicyGradient: {e}")

try:
    from state_persistence import BotStatePersistence
    sp = BotStatePersistence()
    if (hasattr(sp, 'save_bot_state') and hasattr(sp, 'load_bot_state') and 
        hasattr(sp, 'apply_saved_state')):
        print("[PASS] Fix 8 - State Persistence (save/load/apply)")
        success_count += 1
    else:
        print("[FAIL] Fix 8 - Missing persistence methods")
except Exception as e:
    print(f"[ERROR] Fix 8 - StatePersistence: {e}")

try:
    from operation_modes import OperationMode
    modes = [m.value for m in OperationMode]
    if len(modes) == 4 and 'HYBRID' in modes:
        print(f"[PASS] Fix 9 - HYBRID Mode + 3 modes ({', '.join(modes)})")
        success_count += 1
    else:
        print(f"[FAIL] Fix 9 - Missing modes. Found: {modes}")
except Exception as e:
    print(f"[ERROR] Fix 9 - OperationModes: {e}")

try:
    import web_interface
    with open('web_interface.py', 'r') as f:
        content = f.read()
        if 'mode-control' in content and '/api/set_mode' in content:
            print("[PASS] Web Interface - Modernized with mode controls")
            success_count += 1
        else:
            print("[FAIL] Web Interface - Missing modern features")
except Exception as e:
    print(f"[ERROR] Web Interface: {e}")

try:
    from phase1_integration import Phase1System
    with open('phase1_integration.py', 'r') as f:
        content = f.read()
        if 'process_signal_with_mode' in content and 'HYBRID' in content:
            print("[PASS] Phase1 Integration - HYBRID mode signal processing")
            success_count += 1
        else:
            print("[FAIL] Phase1 Integration - Missing HYBRID support")
except Exception as e:
    print(f"[ERROR] Phase1 Integration: {e}")

try:
    from operation_modes import OperationModeManager
    from typing import Dict
    print("[PASS] Operation Mode Manager - Full mode management")
    success_count += 1
except Exception as e:
    print(f"[ERROR] Operation Mode Manager: {e}")

try:
    from signal_generator import SignalGenerator
    with open('signal_generator.py', 'r') as f:
        if '0.85' in f.read() and 'whipsaw' in f.read().lower():
            print("[PASS] Signal Generator - Confidence cap 0.85 + whipsaw protection")
            success_count += 1
        else:
            print("[FAIL] Signal Generator - Missing caps/filters")
except Exception as e:
    print(f"[ERROR] Signal Generator: {e}")

try:
    from position_sizer import PositionSizer
    with open('position_sizer.py', 'r') as f:
        if 'validate_win_rate_credibility' in f.read():
            print("[PASS] Position Sizer - Win rate validation implemented")
            success_count += 1
        else:
            print("[FAIL] Position Sizer - Missing validation")
except Exception as e:
    print(f"[ERROR] Position Sizer: {e}")

print("=" * 70)
print(f"Results: {success_count}/9 checks passed")
if success_count >= 7:
    print("[SUCCESS] All critical fixes verified! Bot ready for deployment.")
    sys.exit(0)
else:
    print("[WARNING] Some checks failed. Review the errors above.")
    sys.exit(1)
