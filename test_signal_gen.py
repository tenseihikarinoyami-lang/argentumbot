#!/usr/bin/env python3
"""
Standalone test script for signal generation - bypasses full bot infrastructure
"""
import json
import sys
from signal_generator import SignalGenerator
from indicators_optimizer import IndicatorsOptimizer
import pandas as pd
import numpy as np

# Load config
with open('config.json', 'r') as f:
    config = json.load(f)

# Create generators
signal_gen = SignalGenerator(config)
ind_opt = IndicatorsOptimizer(config)

# Create sample candledata for testing
print("[TEST] Creating sample candledata...")
np.random.seed(42)
n_candles = 300
close_prices = 1.1000 + np.cumsum(np.random.randn(n_candles) * 0.0001)
high_prices = close_prices + np.abs(np.random.randn(n_candles) * 0.00005)
low_prices = close_prices - np.abs(np.random.randn(n_candles) * 0.00005)
open_prices = np.roll(close_prices, 1)
open_prices[0] = close_prices[0]
volume = np.random.randint(1000, 10000, n_candles)
timestamps = pd.date_range(start='2026-01-13 00:00', periods=n_candles, freq='1min')

df = pd.DataFrame({
    'timestamp': timestamps,
    'open': open_prices,
    'high': high_prices,
    'low': low_prices,
    'close': close_prices,
    'volume': volume
})

print(f"[TEST] Dataframe created: {len(df)} candles")
print(f"[TEST] Close prices range: {df['close'].min():.5f} - {df['close'].max():.5f}")

# Calculate indicators
print("[TEST] Calculating indicators...")
indicators = ind_opt.calculate_all_optimized(df)

if not indicators:
    print("[ERROR] No indicators generated!")
    sys.exit(1)

print(f"[TEST] Indicators keys: {list(indicators.keys())}")
print(f"[TEST] SMA200: {indicators.get('sma_200', 'N/A')}")
print(f"[TEST] RSI: {indicators.get('rsi', {}).get('value', 'N/A')}")
print(f"[TEST] ADX: {indicators.get('adx', {}).get('value', 'N/A')}")

# Test signal generation for EUR/USD (Forex)
print("\n[TEST] Testing FOREX signal generation (EUR/USD)...")
print("Analyzing signal generation path...")

# Manually test the flow
print("\n[DEBUG] Testing get_strong_trend_signal directly with detailed logging...")
# Add extra logging
import logging
logging.basicConfig(level=logging.DEBUG)

# Get the logger and ensure it's logging 
logger = logging.getLogger('signal_generator')
logger.setLevel(logging.DEBUG)

# Create a console handler
ch = logging.StreamHandler()
ch.setLevel(logging.DEBUG)
formatter = logging.Formatter('%(name)s - %(levelname)s - %(message)s')
ch.setFormatter(formatter)
logger.addHandler(ch)

for i in range(1):
    print(f"\n  [Attempt {i+1}]")
    print(f"    ADX: {indicators.get('adx', {}).get('value', 'N/A')}")
    print(f"    ATR Normalized: {indicators.get('atr', {}).get('normalized_value', 'N/A')}")
    print(f"    EMA9: {indicators.get('ema', {}).get('values', {}).get('ema_9', 'N/A')}")
    print(f"    Price: {indicators.get('close_price', 'N/A')}")
    trend_signal = signal_gen.get_strong_trend_signal('EUR/USD', indicators, is_optimization=True)
    print(f"    Result: {trend_signal}")

print("\n[DEBUG] Testing apply_trend_filter...")
test_signal = {'direction': 'CALL', 'confidence': 0.70}
filtered = signal_gen.apply_trend_filter('EUR/USD', indicators, test_signal)
print(f"  Original signal: {test_signal}")
print(f"  After trend filter: {filtered}")

print("\n[TEST] Testing full FOREX signal generation (EUR/USD)...")
for i in range(5):
    signal = signal_gen.generate_signal('EUR/USD', indicators, is_otc=False, for_learning=False)
    if signal:
        print(f"  [OK] Signal #{i+1}: {signal['direction']} (confidence={signal['confidence']:.2f})")
    else:
        print(f"  [FAIL] Signal #{i+1}: None")

# Test signal generation for OTC asset
print("\n[TEST] Testing OTC signal generation (USD/BRL)...")
for i in range(5):
    signal = signal_gen.generate_signal('USD/BRL', indicators, is_otc=True, for_learning=False)
    if signal:
        print(f"  [OK] Signal #{i+1}: {signal['direction']} (confidence={signal['confidence']:.2f})")
    else:
        print(f"  [FAIL] Signal #{i+1}: None")

print("\n[TEST] Signal generation test completed!")
