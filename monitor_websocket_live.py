"""
🔍 REAL-TIME WEBSOCKET MONITOR
Monitors WebSocket events and cache in real time while bot is running
Execute this in a separate PowerShell while the bot is running
"""
import time
import sys
import json
from datetime import datetime
from data_interceptor import WebSocketInterceptor

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║              🔍 REAL-TIME WEBSOCKET CACHE MONITOR                         ║
║                  Monitor events while bot is running                      ║
╚════════════════════════════════════════════════════════════════════════════╝

📍 This script monitors:
   1. WebSocket frames received
   2. Event types being processed
   3. Cache contents in real-time
   4. Asset names and prices captured

📋 HOW TO USE:
   1. Run this script in one PowerShell
   2. In another PowerShell, start the bot: python main.py
   3. Watch the output below to see real-time cache updates

✅ START MONITORING (Updates every 5 seconds)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
""")

# Get the WebSocket listener from market data service
from market_data_service import MarketDataService
mds = MarketDataService()
ws_listener = mds.ws_listener

last_frame_count = 0
monitoring = True

try:
    while monitoring:
        print(f"\n⏰ {datetime.now().strftime('%H:%M:%S')} | UPDATE CYCLE")
        print("─" * 80)
        
        # Get current status
        status = ws_listener.get_debug_status()
        message_count = status['message_count']
        frame_types = status['frame_types']
        cached_assets = status['cached_assets']
        cached_candles = status['cached_candles_count']
        quotes = status['cached_quotes']
        recent_events = status['recent_events']
        
        # Show frames received
        frames_received = message_count - last_frame_count
        last_frame_count = message_count
        
        print(f"📊 WebSocket Status:")
        print(f"   Total frames: {message_count}")
        print(f"   Frames in last 5s: {frames_received}")
        if frame_types:
            print(f"   Frame types: {frame_types}")
        else:
            print(f"   ⚠️ NO FRAMES RECEIVED YET")
        
        # Show recent events
        if recent_events:
            print(f"\n📝 Recent Events (last 10):")
            for i, event in enumerate(recent_events[-10:], 1):
                print(f"   {i}. {event}")
        
        # Show cached assets
        print(f"\n📦 Cache Status:")
        if cached_assets:
            print(f"   ✅ Cached assets ({len(cached_assets)}):")
            for asset in cached_assets[:10]:  # Show first 10
                candles_count = cached_candles.get(asset, 0)
                price = quotes.get(asset, 'N/A')
                print(f"      • {asset}: {candles_count} candles, price: {price}")
            if len(cached_assets) > 10:
                print(f"      ... and {len(cached_assets) - 10} more")
        else:
            print(f"   ❌ NO ASSETS IN CACHE (empty cache)")
        
        # Show price cache
        if quotes:
            print(f"\n💵 Quotes Cache ({len(quotes)}):")
            for asset, price in list(quotes.items())[:5]:
                print(f"   {asset}: {price}")
            if len(quotes) > 5:
                print(f"   ... and {len(quotes) - 5} more")
        
        # Status indicator
        print(f"\n🎯 STATUS:")
        if message_count == 0:
            print(f"   ❌ WebSocket NOT connected or NOT receiving frames")
        elif message_count > 0 and not cached_assets:
            print(f"   ⚠️ WebSocket IS receiving frames ({message_count} total)")
            print(f"   ❌ BUT cache is EMPTY - events not being processed correctly")
            print(f"   💡 CHECK: Are events matching any known patterns?")
        elif cached_assets:
            print(f"   ✅ WebSocket receiving frames AND cache populated")
            print(f"   ✅ Data is ready for trading signals")
        
        print("\n" + "=" * 80)
        
        # Wait 5 seconds before next update
        time.sleep(5)

except KeyboardInterrupt:
    print("\n\n✅ Monitor stopped")
    sys.exit(0)
except Exception as e:
    print(f"\n❌ Error: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)