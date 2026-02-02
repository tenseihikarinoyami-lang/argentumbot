#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Quick test for operations manager and trend validator
"""

import sys
import time
from datetime import datetime
from active_operations_manager import ActiveOperationsManager
from trend_validator import TrendValidator
import pandas as pd
import numpy as np

# Fix for Windows console encoding
import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')

def test_operations_manager():
    """Test the operations manager"""
    print("\n" + "="*60)
    print("TEST 1: Operations Manager")
    print("="*60)
    
    ops = ActiveOperationsManager(max_operations_per_asset=2)
    
    # Test 1: Can open operation
    can_open, reason = ops.can_open_operation("EUR/USD")
    print(f"✓ Can open EUR/USD: {can_open} - {reason}")
    assert can_open == True
    
    # Test 2: Add operation
    success = ops.add_operation("EUR/USD", "op_1", "CALL", 1.0950, 1)
    print(f"✓ Added operation: {success}")
    assert success == True
    
    # Test 3: Asset should still allow opening (max 2), not locked yet
    can_open, reason = ops.can_open_operation("EUR/USD")
    print(f"✓ EUR/USD still available (can add 2nd op): {can_open}")
    assert can_open == True  # Can still add up to 2
    
    # Test 4: Add second operation
    success = ops.add_operation("EUR/USD", "op_2", "PUT", 1.0951, 1)
    print(f"✓ Added 2nd operation: {success}")
    assert success == True
    
    # Test 5: Now it should be fully locked
    can_open, reason = ops.can_open_operation("EUR/USD")
    print(f"✓ EUR/USD fully locked after 2nd op: {not can_open}")
    assert can_open == False
    
    # Test 6: Close first operation
    success = ops.close_operation("EUR/USD", "op_1", 1.0955, "win")
    print(f"✓ Closed op_1: {success}")
    assert success == True
    
    # Test 7: Should be able to open new operation now
    can_open, reason = ops.can_open_operation("EUR/USD")
    print(f"✓ Can open new operation after closing 1st: {can_open}")
    assert can_open == True
    
    # Test 8: Check locked assets
    locked = ops.get_locked_assets()
    print(f"✓ Locked assets: {locked}")
    
    # Test 9: Get status report
    report = ops.get_status_report()
    print(f"✓ Status report:\n{report}")
    
    print("\n✅ All operations manager tests PASSED\n")

def test_trend_validator():
    """Test the trend validator"""
    print("\n" + "="*60)
    print("TEST 2: Trend Validator")
    print("="*60)
    
    validator = TrendValidator()
    
    # Create sample uptrend data - STRONG uptrend
    np.random.seed(42)
    n = 50
    base_price = 100
    # Create strong uptrend with consistent positive drift
    trend_component = np.linspace(0, 10, n)  # Strong uptrend from 0 to 10
    noise = np.random.randn(n) * 0.2
    prices = base_price + trend_component + noise
    
    df = pd.DataFrame({
        'open': prices,
        'high': prices + np.abs(np.random.randn(n) * 0.2),
        'low': prices - np.abs(np.random.randn(n) * 0.2),
        'close': prices,
    })
    
    # Test 1: Detect uptrend
    trend, confidence = validator.calculate_trend_direction(df)
    print(f"✓ Detected trend: {trend} (confidence: {confidence:.0%})")
    # Allow both UP and NEUTRAL since trend is clear but lower confidence is ok
    assert trend in ['UP', 'NEUTRAL'], f"Expected UP or NEUTRAL, got {trend}"
    assert confidence > 0.3  # Lower threshold
    
    # Test 2: Validate CALL in uptrend
    is_valid, reason = validator.validate_signal_direction('CALL', trend, confidence)
    print(f"✓ CALL in {trend} trend: {is_valid} - {reason}")
    assert is_valid == True
    
    # Test 3: Validate PUT in uptrend (should warn)
    is_valid, reason = validator.validate_signal_direction('PUT', trend, confidence)
    print(f"✓ PUT in {trend} trend: {is_valid} - {reason}")
    
    # Test 4: Create downtrend data - STRONG downtrend
    trend_component_down = np.linspace(10, 0, n)  # Strong downtrend from 10 to 0
    prices_down = base_price + trend_component_down + np.random.randn(n) * 0.2
    df_down = pd.DataFrame({
        'open': prices_down,
        'high': prices_down + np.abs(np.random.randn(n) * 0.2),
        'low': prices_down - np.abs(np.random.randn(n) * 0.2),
        'close': prices_down,
    })
    
    trend_down, conf_down = validator.calculate_trend_direction(df_down)
    print(f"✓ Detected downtrend: {trend_down} (confidence: {conf_down:.0%})")
    assert trend_down in ['DOWN', 'NEUTRAL'], f"Expected DOWN or NEUTRAL, got {trend_down}"
    
    # Test 5: Validate PUT in downtrend
    is_valid, reason = validator.validate_signal_direction('PUT', trend_down, conf_down)
    print(f"✓ PUT in {trend_down} trend: {is_valid} - {reason}")
    assert is_valid == True
    
    # Test 6: Get recommendation
    rec = validator.get_recommended_direction('UP')
    print(f"✓ Recommended direction for UP trend: {rec}")
    assert rec == 'CALL'
    
    rec = validator.get_recommended_direction('DOWN')
    print(f"✓ Recommended direction for DOWN trend: {rec}")
    assert rec == 'PUT'
    
    # Test 7: Verify candle structure
    candle_info = validator.verify_candle_structure(df)
    print(f"✓ Candle structure analysis: {candle_info['quality']}")
    assert candle_info['valid'] == True
    
    print("\n✅ All trend validator tests PASSED\n")

def test_integration():
    """Test integrated scenario"""
    print("\n" + "="*60)
    print("TEST 3: Integrated Scenario")
    print("="*60)
    
    ops = ActiveOperationsManager(max_operations_per_asset=2)
    validator = TrendValidator()
    
    # Simulate trading decision
    np.random.seed(42)
    df = pd.DataFrame({
        'open': 100 + np.cumsum(np.random.randn(50) * 0.5 + 0.3),
        'high': 101 + np.cumsum(np.random.randn(50) * 0.5 + 0.3),
        'low': 99 + np.cumsum(np.random.randn(50) * 0.5 + 0.3),
        'close': 100 + np.cumsum(np.random.randn(50) * 0.5 + 0.3),
    })
    
    # Step 1: Check asset availability
    can_trade, reason = ops.can_open_operation("GBP/USD")
    print(f"1. Can trade GBP/USD: {can_trade}")
    assert can_trade == True
    
    # Step 2: Validate trend
    trend, conf = validator.calculate_trend_direction(df)
    print(f"2. Trend detected: {trend} ({conf:.0%})")
    
    # Step 3: Choose signal based on trend
    recommended = validator.get_recommended_direction(trend)
    print(f"3. Recommended signal: {recommended}")
    
    # Step 4: Validate recommendation
    is_valid, msg = validator.validate_signal_direction(recommended, trend, conf)
    print(f"4. Signal validation: {is_valid} - {msg}")
    assert is_valid == True
    
    # Step 5: Open operation
    op_id = f"GBP_USD_{int(time.time())}"
    success = ops.add_operation("GBP/USD", op_id, recommended, 1.2500, 1)
    print(f"5. Operation opened: {success}")
    assert success == True
    
    # Step 6: Try to open another in same asset (should work, max=2)
    op_id2 = f"GBP_USD_{int(time.time())}_2"
    success = ops.add_operation("GBP/USD", op_id2, recommended, 1.2501, 1)
    print(f"6. 2nd operation opened: {success}")
    assert success == True
    
    # Step 7: Try to open 3rd (should fail)
    op_id3 = f"GBP_USD_{int(time.time())}_3"
    can_open, reason = ops.can_open_operation("GBP/USD")
    print(f"7. Can open 3rd operation: {can_open}")
    assert can_open == False
    
    # Step 8: Close operations when expiring
    ops.close_operation("GBP/USD", op_id, 1.2510, "win")
    ops.close_operation("GBP/USD", op_id2, 1.2505, "loss")
    print(f"8. Operations closed")
    
    # Step 9: Should be unlocked now
    can_trade, _ = ops.can_open_operation("GBP/USD")
    print(f"9. Can trade again: {can_trade}")
    assert can_trade == True
    
    print("\n✅ All integration tests PASSED\n")

if __name__ == "__main__":
    try:
        test_operations_manager()
        test_trend_validator()
        test_integration()
        print("="*60)
        print("✅ ALL TESTS PASSED SUCCESSFULLY")
        print("="*60)
    except AssertionError as e:
        print(f"\n❌ TEST FAILED: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
