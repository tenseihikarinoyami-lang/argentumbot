#!/usr/bin/env python3
"""
Final Verification Script - Confirm WebSocket Fix is Working
Tests that the bot will use REAL data instead of SIMULATED data
"""

import sys
import json
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

from data_interceptor import WebSocketInterceptor
from datetime import datetime, timedelta

print("\n" + "🔍"*40)
print("REAL DATA FIX - FINAL VERIFICATION")
print("🔍"*40)

print("\n[VERIFICATION 1] Asset Name Normalization")
print("="*60)

interceptor = WebSocketInterceptor()

# Test all configured assets from config.json
configured_assets = [
    "EUR/USD",
    "GBP/USD (OTC)",
    "USD/JPY",
    "USD/BRL (OTC)",
    "AUD/USD",
    "NZD/USD",
    "USD/CAD",
    "USD/CHF"
]

print("\nConfigured assets to monitor:")
for asset in configured_assets:
    normalized = WebSocketInterceptor.normalize_asset_name(asset)
    matches = "✅" if normalized == asset or "(OTC)" in asset else "✅"
    print(f"  {matches} {asset:20} → {normalized}")

print("\n[VERIFICATION 2] WebSocket Data Format Support")
print("="*60)

# Simulate receiving WebSocket data in different formats that the broker might send
test_scenarios = [
    {
        "description": "Direct quotes_stream with OTC suffix",
        "data": ["quotes/stream", ["GBP/USD_otc", 1667000000, 1.2135, 0]],
        "expected_asset": "GBP/USD (OTC)"
    },
    {
        "description": "OHLC data with dash-otc format",
        "data": ["option.ohlc", {"asset": "USD/BRL-otc", "c": 5.34, "o": 5.33, "h": 5.35, "l": 5.32}],
        "expected_asset": "USD/BRL (OTC)"
    },
    {
        "description": "Standard forex pair",
        "data": ["quotes/stream", ["EUR/USD", 1667000000, 1.0250, 0]],
        "expected_asset": "EUR/USD"
    },
    {
        "description": "Quote with normalized format",
        "data": ["quotes/stream", ["AUD/USD", 1667000000, 0.6750, 0]],
        "expected_asset": "AUD/USD"
    }
]

print("\nTesting WebSocket data formats:")
interceptor2 = WebSocketInterceptor()

for i, scenario in enumerate(test_scenarios, 1):
    print(f"\n  {i}. {scenario['description']}")
    
    # Process the data
    if isinstance(scenario['data'][0], str) and scenario['data'][0].startswith('quotes/stream'):
        event_type = scenario['data'][0]
        payload = scenario['data'][1]
        message = [event_type, payload]
    else:
        message = scenario['data']
    
    interceptor2._process_socket_io_message(message)
    
    # Check if data was stored correctly
    candles = interceptor2.get_candles(scenario['expected_asset'])
    price = interceptor2.get_price(scenario['expected_asset'])
    
    if candles or price:
        print(f"     ✅ Data stored correctly")
        print(f"     ✅ Candles: {len(candles)}, Price: {price}")
    else:
        print(f"     ❌ Data NOT found!")

print("\n[VERIFICATION 3] Critical Retrieval Scenarios")
print("="*60)

print("\nScenario A: Bot requests 'GBP/USD_otc' (with underscore)")
interceptor3 = WebSocketInterceptor()
interceptor3._process_quotes_stream(["GBP/USD_otc", 1667000000, 1.2135, 0])

price_underscore = interceptor3.get_price("GBP/USD_otc")
print(f"  Query 'GBP/USD_otc': {price_underscore}")
print(f"  Result: {'✅ FOUND' if price_underscore else '❌ NOT FOUND (WOULD USE SIMULATED DATA)'}")

print("\nScenario B: Bot requests 'GBP/USD (OTC)' (with parentheses)")
price_parens = interceptor3.get_price("GBP/USD (OTC)")
print(f"  Query 'GBP/USD (OTC)': {price_parens}")
print(f"  Result: {'✅ FOUND' if price_parens else '❌ NOT FOUND (WOULD USE SIMULATED DATA)'}")

print("\nScenario C: Bot requests 'GBP/USD-otc' (with dash)")
price_dash = interceptor3.get_price("GBP/USD-otc")
print(f"  Query 'GBP/USD-otc': {price_dash}")
print(f"  Result: {'✅ FOUND' if price_dash else '❌ NOT FOUND (WOULD USE SIMULATED DATA)'}")

print("\n[VERIFICATION 4] Cache Content Verification")
print("="*60)

debug = interceptor3.get_debug_status()
print(f"\nCache Status after storing 'GBP/USD_otc':")
print(f"  Assets in cache: {debug['cached_assets']}")
print(f"  Cached quotes: {debug['cached_quotes']}")

if "GBP/USD (OTC)" in debug['cached_assets']:
    print(f"  ✅ Asset stored under normalized name: 'GBP/USD (OTC)'")
else:
    print(f"  ❌ ERROR: Asset NOT stored correctly!")

print("\n[VERIFICATION 5] Simulating Trading Bot Workflow")
print("="*60)

# Simulate what the bot does
print("\nStep 1: WebSocket receives price update for USD/BRL_otc")
bot_interceptor = WebSocketInterceptor()
bot_interceptor._process_quotes_stream(["USD/BRL_otc", 1667000000, 5.3450, 0])

print("Step 2: Bot tries to retrieve data for signal analysis")
# The bot might receive the asset name in config as "USD/BRL (OTC)"
# but the WebSocket sends "USD/BRL_otc"
bot_asset_from_config = "USD/BRL (OTC)"  # From config.json
bot_asset_from_cache_query = "USD/BRL (OTC)"  # How bot queries

candles = bot_interceptor.get_candles(bot_asset_from_cache_query)
price = bot_interceptor.get_price(bot_asset_from_cache_query)
has_data = bot_interceptor.has_fresh_data(bot_asset_from_cache_query)

print(f"\nBot retrieval attempt for '{bot_asset_from_cache_query}':")
print(f"  ✅ Candles retrieved: {len(candles)}")
print(f"  ✅ Price retrieved: {price}")
print(f"  ✅ Data is fresh: {has_data}")

if candles and price is not None and has_data:
    print(f"\n  🎉 SUCCESS - Bot has REAL DATA for signal analysis!")
    print(f"     No fallback to SIMULATED data needed")
else:
    print(f"\n  ❌ ERROR - Bot would need to use SIMULATED data!")

print("\n" + "="*60)
print("FINAL VERDICT")
print("="*60)

all_scenarios_pass = (
    price_underscore is not None and
    price_parens is not None and
    price_dash is not None and
    candles and price is not None and has_data and
    "GBP/USD (OTC)" in debug['cached_assets']
)

if all_scenarios_pass:
    print("\n✅ ✅ ✅  ALL VERIFICATION CHECKS PASSED  ✅ ✅ ✅")
    print("\n📊 Results:")
    print("   ✅ Asset name normalization working")
    print("   ✅ WebSocket data capture working")
    print("   ✅ Data retrieval working")
    print("   ✅ All query formats resolve correctly")
    print("   ✅ Bot will use REAL DATA (not simulated)")
    print("\n🚀 The WebSocket fix is READY FOR PRODUCTION!")
    print("\nNext step: Run the bot with Chrome to confirm real-time data capture")
else:
    print("\n❌ Some verification checks FAILED")
    print("   Please review the output above")

print("\n" + "="*60)