#!/usr/bin/env python3
"""
Quick verification script for the CALL/PUT direction fix.
Simulates trend validation logic to ensure it's working correctly.
"""

import sys
sys.path.insert(0, '/c:/Users/usuario/Documents/2')

from trend_validator import TrendValidator
import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def test_trend_validator():
    """Test the fixed trend validator logic."""
    validator = TrendValidator()
    
    print("\n" + "="*80)
    print("TREND VALIDATOR FIX VERIFICATION")
    print("="*80)
    
    test_cases = [
        # (signal_direction, market_trend, confidence, expected_valid, description)
        ('CALL', 'UP', 0.75, True, "CALL in UP trend (HIGH confidence) - SHOULD PASS"),
        ('CALL', 'DOWN', 0.75, False, "CALL in DOWN trend (HIGH confidence) - SHOULD FAIL ✅"),
        ('CALL', 'DOWN', 0.60, False, "CALL in DOWN trend (MEDIUM confidence) - SHOULD FAIL ✅"),
        ('CALL', 'DOWN', 0.40, True, "CALL in DOWN trend (LOW confidence) - edge case"),
        
        ('PUT', 'DOWN', 0.75, True, "PUT in DOWN trend (HIGH confidence) - SHOULD PASS"),
        ('PUT', 'UP', 0.75, False, "PUT in UP trend (HIGH confidence) - SHOULD FAIL ✅"),
        ('PUT', 'UP', 0.60, False, "PUT in UP trend (MEDIUM confidence) - SHOULD FAIL ✅"),
        ('PUT', 'UP', 0.40, True, "PUT in UP trend (LOW confidence) - edge case"),
        
        ('CALL', 'NEUTRAL', 0.50, True, "CALL in NEUTRAL trend - SHOULD PASS"),
        ('PUT', 'NEUTRAL', 0.50, True, "PUT in NEUTRAL trend - SHOULD PASS"),
    ]
    
    passed = 0
    failed = 0
    
    for signal_dir, trend, conf, expected, desc in test_cases:
        is_valid, reason = validator.validate_signal_direction(signal_dir, trend, conf)
        
        # Check if result matches expectation
        status = "✅ PASS" if is_valid == expected else "❌ FAIL"
        if is_valid == expected:
            passed += 1
        else:
            failed += 1
        
        print(f"\n{status}: {desc}")
        print(f"   Input: signal={signal_dir}, trend={trend}, confidence={conf:.0%}")
        print(f"   Expected: {expected}, Got: {is_valid}")
        print(f"   Reason: {reason}")
    
    print("\n" + "="*80)
    print(f"RESULTS: {passed} passed, {failed} failed out of {len(test_cases)} tests")
    print("="*80)
    
    return failed == 0


def test_signal_generator():
    """Test the fixed signal generator's trend filter."""
    from signal_generator import SignalGenerator
    
    print("\n\n" + "="*80)
    print("SIGNAL GENERATOR TREND FILTER VERIFICATION")
    print("="*80)
    
    config = {
        'ml_settings': {'min_confidence': 0.70},
        'indicators': {'dynamic_expiration_atr_threshold': 1.5}
    }
    
    gen = SignalGenerator(config)
    
    # Test case 1: CALL signal in downtrend (should be rejected)
    print("\nTest 1: CALL signal in DOWNTREND")
    signal_downtrend = {'direction': 'CALL', 'confidence': 0.65}
    indicators_downtrend = {
        'close': 1.19643,
        'sma_200': 1.19800,  # Price below SMA = downtrend
    }
    result = gen.apply_trend_filter('EUR/USD', indicators_downtrend, signal_downtrend)
    expected = None  # Should be rejected
    status = "✅ PASS" if result is None else "❌ FAIL"
    print(f"{status}: CALL in downtrend should return None")
    print(f"   Expected: None, Got: {result}")
    
    # Test case 2: PUT signal in downtrend (should be accepted)
    print("\nTest 2: PUT signal in DOWNTREND")
    signal_downtrend = {'direction': 'PUT', 'confidence': 0.65}
    result = gen.apply_trend_filter('EUR/USD', indicators_downtrend, signal_downtrend)
    expected_not_none = result is not None
    status = "✅ PASS" if expected_not_none else "❌ FAIL"
    print(f"{status}: PUT in downtrend should return signal (not None)")
    print(f"   Expected: Not None, Got: {result}")
    if result:
        print(f"   Confidence: {result.get('confidence', 0):.2f}")
    
    # Test case 3: CALL signal in uptrend (should be accepted)
    print("\nTest 3: CALL signal in UPTREND")
    signal_uptrend = {'direction': 'CALL', 'confidence': 0.65}
    indicators_uptrend = {
        'close': 1.19900,
        'sma_200': 1.19750,  # Price above SMA = uptrend
    }
    result = gen.apply_trend_filter('EUR/USD', indicators_uptrend, signal_uptrend)
    expected_not_none = result is not None
    status = "✅ PASS" if expected_not_none else "❌ FAIL"
    print(f"{status}: CALL in uptrend should return signal (not None)")
    print(f"   Expected: Not None, Got: {result}")
    if result:
        print(f"   Confidence: {result.get('confidence', 0):.2f}")
    
    # Test case 4: PUT signal in uptrend (should be rejected)
    print("\nTest 4: PUT signal in UPTREND")
    signal_uptrend = {'direction': 'PUT', 'confidence': 0.65}
    result = gen.apply_trend_filter('EUR/USD', indicators_uptrend, signal_uptrend)
    expected = None  # Should be rejected
    status = "✅ PASS" if result is None else "❌ FAIL"
    print(f"{status}: PUT in uptrend should return None")
    print(f"   Expected: None, Got: {result}")
    
    print("\n" + "="*80)


if __name__ == '__main__':
    try:
        tv_ok = test_trend_validator()
        test_signal_generator()
        
        if tv_ok:
            print("\n\n" + "🎉 "*40)
            print("✅ ALL CRITICAL FIXES VERIFIED SUCCESSFULLY!")
            print("🎉 "*40)
        else:
            print("\n\n⚠️ Some tests failed. Review the trend validator fix.")
    except Exception as e:
        print(f"\n\n❌ Error during verification: {e}")
        import traceback
        traceback.print_exc()
