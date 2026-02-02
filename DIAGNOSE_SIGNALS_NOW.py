"""
Quick diagnostic to check why signals are not being generated
"""
import json
import sys
sys.path.insert(0, '.')

from signal_generator import SignalGenerator
from indicators import TechnicalIndicators
from broker_capture import BrokerCapture
import time

# Load config
with open('config.json', 'r') as f:
    config = json.load(f)

# Initialize
broker = BrokerCapture(broker=config['broker'])
signal_gen = SignalGenerator(config)
indicators_calc = TechnicalIndicators(config)

print("\n" + "="*60)
print("TESTING SIGNAL GENERATION")
print("="*60)

# Test asset
test_asset = 'EUR/USD'
print(f"\n✓ Testing signal generation for: {test_asset}")

# Get real data
print("\n1. Starting browser...")
broker.start(headless=True)
time.sleep(3)

print("2. Getting price data...")
df = broker.get_dataframe(test_asset, 1)
if df is not None and not df.empty:
    print(f"   ✓ Got dataframe with {len(df)} candles")
else:
    print(f"   ✗ Failed to get dataframe")
    broker.close()
    sys.exit(1)

print("3. Calculating indicators...")
indicators = indicators_calc.calculate_all(df)
if indicators:
    print(f"   ✓ Calculated {len(indicators)} indicator groups")
    # Show key indicators
    print(f"     - ADX: {indicators.get('adx', {}).get('value', 'N/A')}")
    print(f"     - RSI: {indicators.get('rsi', {}).get('value', 'N/A')}")
    print(f"     - MACD: {indicators.get('macd', {}).get('histogram', 'N/A')}")
else:
    print(f"   ✗ No indicators calculated")
    broker.close()
    sys.exit(1)

print("\n4. Testing signal generation...")
print("   Test A: is_optimization=False, aggressive_mode=False")
signal_a = signal_gen.generate_signal(test_asset, indicators, is_otc=False, is_optimization=False, aggressive_mode=False)
if signal_a:
    print(f"   ✓ Signal: {signal_a.get('direction')} (confidence: {signal_a.get('confidence', 0):.2f})")
else:
    print(f"   ✗ No signal generated")

print("   Test B: is_optimization=True, aggressive_mode=False")
signal_b = signal_gen.generate_signal(test_asset, indicators, is_otc=False, is_optimization=True, aggressive_mode=False)
if signal_b:
    print(f"   ✓ Signal: {signal_b.get('direction')} (confidence: {signal_b.get('confidence', 0):.2f})")
else:
    print(f"   ✗ No signal generated")

print("   Test C: is_optimization=True, aggressive_mode=True (DEFAULT)")
signal_c = signal_gen.generate_signal(test_asset, indicators, is_otc=False, is_optimization=True, aggressive_mode=True)
if signal_c:
    print(f"   ✓ Signal: {signal_c.get('direction')} (confidence: {signal_c.get('confidence', 0):.2f})")
else:
    print(f"   ✗ No signal generated")

broker.close()

print("\n" + "="*60)
if signal_c:
    print("✓ DIAGNOSIS: Signal generation is WORKING")
    print("  Issue may be in: payout filtering, indicator calculation, or async processing")
else:
    print("✗ DIAGNOSIS: Signal generation is BROKEN")
    print("  Issue is in: SignalGenerator.generate_signal() method")
print("="*60 + "\n")
