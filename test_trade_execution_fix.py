"""
Test script to verify trade execution with position_size = $10
Ensures signals have the required position_size parameter for AUTO mode execution
"""

import sys
sys.path.insert(0, '/Users/usuario/Documents/2')

from signal_generator import SignalGenerator
from trade_executor import TradeExecutor
from broker_capture import BrokerCapture
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Setup
config = {
    'ml_settings': {'min_confidence': 0.65},
    'indicators': {'dynamic_expiration_atr_threshold': 1.5},
    'trade_execution_delay_seconds': 0.1
}

signal_gen = SignalGenerator(config, initial_balance=1000.0)

# Mock broker
class MockBroker:
    def place_trade(self, asset, direction, amount, timeframe):
        logger.info(f"✅ MOCK: Placed trade - {asset} {direction} ${amount:.2f} for {timeframe}min")
        return f"TRADE_{asset}_{direction}_{int(amount)}"

broker = MockBroker()
executor = TradeExecutor(broker, config)

# Create a mock signal
mock_indicators = {
    'rsi': {'value': 35, 'signal': 'buy'},
    'macd': {'macd': 0.001, 'signal': 0.001},
    'bollinger': {'signal': 'buy', 'price_position': 0.2},
    'stochastic': {'k': 25, 'signal': 'oversold'},
    'atr': {'normalized_value': 1.0},
    'adx': {'value': 22},
    'ema': {'trend': 'bearish'},
    'candle_ratio': {'direction': 'bullish'},
    'obv': {'trend': 'bullish'},
    'ichimoku': {'trend': 'neutral'}
}

print("\n" + "="*80)
print("TEST: Trade Execution with $10 Position Size")
print("="*80 + "\n")

# Test 1: Generate signal and check position_size
print("[TEST 1] Generating signal and verifying position_size parameter...")
signal = signal_gen.generate_signal('GBP/USD', mock_indicators, is_otc=False, aggressive_mode=True)

if signal:
    print(f"✓ Signal generated: {signal['direction']} (confidence: {signal['confidence']*100:.1f}%)")
    
    # Check position_size
    if 'position_size' in signal:
        print(f"✓ position_size found: ${signal['position_size']:.2f}")
        if signal['position_size'] == 10.0:
            print(f"✅ position_size is CORRECT: $10.00")
        else:
            print(f"❌ position_size is WRONG: ${signal['position_size']:.2f} (expected $10.00)")
    else:
        print(f"❌ position_size MISSING in signal!")
else:
    print(f"❌ No signal generated!")

# Test 2: Execute trade with the signal
print("\n[TEST 2] Executing trade with generated signal...")
if signal:
    success, trade_id = executor.execute_trade(signal)
    
    if success:
        print(f"✅ Trade executed successfully!")
        print(f"   Trade ID: {trade_id}")
        print(f"   Active trades: {len(executor.active_trades)}")
    else:
        print(f"❌ Trade execution FAILED!")
        print(f"   This usually means 'position_size' parameter is missing")
else:
    print(f"Cannot execute trade - no signal generated")

print("\n" + "="*80)
print("TEST SUMMARY")
print("="*80)
print("\nIf both tests passed:")
print("✅ Auto mode will now execute trades with $10 position size automatically")
print("\nFix applied to:")
print("  - signal_generator.py (added position_size = 10.0 to all signals)")
print("  - trades will execute via trade_executor.py in AUTO mode")
print("\n" + "="*80 + "\n")
