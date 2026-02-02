"""
Diagnostic script - Verify WebSocket capture and real-time data extraction
"""
import sys
import json
import asyncio
from datetime import datetime
from market_data_service import MarketDataService
from data_interceptor import WebSocketInterceptor

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║           🔍 WEBSOCKET CACHE DIAGNOSTIC - REAL DATA EXTRACTION            ║
╚════════════════════════════════════════════════════════════════════════════╝
""")

# Initialize WebSocket listener
ws_listener = WebSocketInterceptor()

print("✅ WebSocketInterceptor initialized")
print(f"   Cache status: candles={len(ws_listener.candles_cache)}, quotes={len(ws_listener.quotes_cache)}")

# Test normalization function
print("\n🔧 Testing normalize_asset_name():")
test_names = [
    "BRLUSD_otc",
    "usd/brl_otc",
    "USD/BRL-otc",
    "EUR/USD",
    "gbp/jpy_otc",
    "EUR/USD (OTC)",
]

for test_name in test_names:
    normalized = WebSocketInterceptor.normalize_asset_name(test_name)
    print(f"   '{test_name}' → '{normalized}'")

print("\n" + "="*80)
print("📊 CACHE STATUS")
print("="*80)

def print_cache_status():
    """Print current cache contents"""
    print(f"\n📍 Candles cache ({len(ws_listener.candles_cache)} assets):")
    for asset, candles in ws_listener.candles_cache.items():
        age = (datetime.now() - ws_listener.last_update.get(asset, datetime.now())).total_seconds()
        print(f"   ✅ {asset}: {len(candles)} candles (age: {age:.1f}s)")
    
    print(f"\n💵 Quotes cache ({len(ws_listener.quotes_cache)} assets):")
    for asset, price in ws_listener.quotes_cache.items():
        print(f"   ✅ {asset}: {price}")
    
    print(f"\n📈 Payouts cache ({len(ws_listener.payouts_cache)} assets):")
    for asset, payout in ws_listener.payouts_cache.items():
        print(f"   ✅ {asset}: {payout}%")
    
    print(f"\n📡 Message count: {ws_listener.message_count} frames")
    print(f"📋 Frame types: {ws_listener.frame_types}")
    print(f"📝 Recent events: {ws_listener.debug_events[-10:]}")

print_cache_status()

# Test data retrieval methods
print("\n" + "="*80)
print("🧪 TESTING DATA RETRIEVAL METHODS")
print("="*80)

# Create MarketDataService
mds = MarketDataService()

print("\n✅ MarketDataService initialized")
print(f"   Using WebSocketInterceptor for real-time data")

# Test get_candles
test_assets = ["USD/BRL (OTC)", "EUR/USD", "BRLUSD_otc"]
for asset in test_assets:
    candles = ws_listener.get_candles(asset, max_age_seconds=60)
    print(f"\n📊 get_candles('{asset}'):")
    print(f"   Result: {len(candles)} candles")
    if candles:
        print(f"   Latest candle: {candles[-1]}")

# Test get_price
print("\n" + "="*80)
for asset in test_assets:
    price = ws_listener.get_price(asset)
    print(f"💵 get_price('{asset}'): {price}")

print("\n" + "="*80)
print("✅ DIAGNOSTIC COMPLETE")
print("="*80)

# Print instructions
print("""
📋 NEXT STEPS:
1. Check the cache status above
2. If cache is EMPTY:
   ✗ WebSocket events are NOT being processed correctly
   ✗ Need to check _process_socket_io_message() for missing event types
   
3. If cache has data:
   ✓ WebSocket capture is working
   ✓ Data retrieval should work in trading bot

📍 KEY INFORMATION:
   - WebSocket is receiving frames: CHECK "📡 Message count" above
   - Event types being received: CHECK "📋 Frame types" above
   - Sample events: CHECK "📝 Recent events" above
   
💡 If events show "BRLUSD_otc" but cache is empty:
   → This event type is NOT being recognized
   → Need to add handler for raw asset name events
""")

print("\nPress ENTER to exit...")
input()