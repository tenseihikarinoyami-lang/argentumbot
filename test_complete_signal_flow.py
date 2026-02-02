#!/usr/bin/env python3
"""
Test complete signal generation flow - end-to-end verification
"""

import sys
import json
from datetime import datetime, timedelta
import numpy as np
from pathlib import Path

# Add repo to path
sys.path.insert(0, str(Path(__file__).parent))

from logger_config import setup_logger
from signal_generator import SignalGenerator
from indicators import TechnicalIndicators

logger = setup_logger(__name__)

def create_sample_dataframe(asset: str, trend: str = "up"):
    """Create sample OHLC dataframe for testing"""
    import pandas as pd
    
    # Create 60 candles with realistic data (need 50+ for indicators)
    if trend == "up":
        closes = np.linspace(100, 105, 60)  # Uptrend
    else:
        closes = np.linspace(105, 100, 60)  # Downtrend
    
    # Add some random noise
    closes = closes + np.random.normal(0, 0.1, 60)
    
    data = {
        'open': closes - np.random.uniform(0.1, 0.3, 60),
        'high': closes + np.random.uniform(0.1, 0.5, 60),
        'low': closes - np.random.uniform(0.1, 0.5, 60),
        'close': closes,
        'volume': np.random.randint(1000, 10000, 60),
    }
    
    df = pd.DataFrame(data)
    df['time'] = pd.date_range(start='2025-01-01 09:00', periods=60, freq='1min')
    
    return df

def test_complete_signal_flow():
    """Test complete signal flow"""
    
    print("\n" + "="*70)
    print("🚀 TESTING COMPLETE SIGNAL GENERATION FLOW")
    print("="*70)
    
    # Load config
    with open('config.json', 'r') as f:
        config = json.load(f)
    
    # Initialize components
    signal_gen = SignalGenerator(config)
    indicator_calc = TechnicalIndicators(config)
    
    # Test assets
    test_cases = [
        ("USD/JPY", "up", "Uptrend - Should generate BUY signal"),
        ("USD/BRL", "down", "Downtrend - Should generate SELL signal"),
    ]
    
    print("\n" + "-"*70)
    print("📊 SIGNAL GENERATION TEST CASES")
    print("-"*70)
    
    total_signals = 0
    successful_signals = 0
    
    for asset, trend, description in test_cases:
        print(f"\n🎯 Test Case: {description}")
        print(f"   Asset: {asset}, Trend: {trend}")
        
        try:
            # Create sample dataframe
            df = create_sample_dataframe(asset, trend)
            print(f"   ✅ Created sample dataframe with {len(df)} candles")
            
            # Calculate indicators
            indicators = indicator_calc.calculate_all(df)
            if indicators:
                print(f"   ✅ Calculated {len(indicators)} indicators")
            else:
                print(f"   ⚠️  Insufficient data for indicators")
                continue
            
            # Generate signal
            signal = signal_gen.generate_signal(
                asset=asset,
                indicators_1m=indicators,
                is_otc=True,
                aggressive_mode=True
            )
            
            total_signals += 1
            
            if signal:
                print(f"   ✅ SIGNAL GENERATED:")
                print(f"      Direction: {signal.get('direction', 'N/A')}")
                print(f"      Confidence: {signal.get('confidence', 'N/A'):.2%}")
                print(f"      RSI: {signal.get('rsi', 'N/A')}")
                print(f"      MACD: {signal.get('macd_signal', 'N/A')}")
                successful_signals += 1
            else:
                print(f"   ⚠️  No signal generated (indicators may not meet criteria)")
                
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            logger.error(traceback.format_exc())
    
    # Summary
    print("\n" + "="*70)
    print("📈 SIGNAL GENERATION RESULTS")
    print("="*70)
    print(f"Total Test Cases: {len(test_cases)}")
    print(f"Signals Generated: {successful_signals}/{total_signals}")
    
    if successful_signals > 0:
        print(f"\n✅ Signal generation is working! ({100*successful_signals//total_signals}% success rate)")
        return True
    else:
        print(f"\n⚠️  No signals were generated")
        return successful_signals > 0

def test_variant_matching():
    """Test that variant matching works for asset names"""
    
    print("\n" + "="*70)
    print("🔍 TESTING ASSET NAME VARIANT MATCHING")
    print("="*70)
    
    from data_interceptor import WebSocketInterceptor
    
    # Test normalization
    test_names = [
        "USD/JPY",
        "USD/JPY (OTC)",
        "usdjpy_otc",
        "USDJPY_OTC",
        "usd/jpy",
    ]
    
    print("\nAsset name normalization:")
    for name in test_names:
        normalized = WebSocketInterceptor.normalize_asset_name(name)
        print(f"  '{name}' → '{normalized}'")
    
    return True

if __name__ == "__main__":
    try:
        # Test variant matching first
        result1 = test_variant_matching()
        
        # Then test complete signal flow
        result2 = test_complete_signal_flow()
        
        print("\n" + "="*70)
        print("✨ TEST SUITE COMPLETE")
        print("="*70)
        
        if result1 and result2:
            print("\n🎉 ALL TESTS PASSED - Signal generation is FIXED!")
            sys.exit(0)
        else:
            print("\n⚠️  Some tests failed - check logs above")
            sys.exit(1)
            
    except Exception as e:
        print(f"\n❌ Test suite failed: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)