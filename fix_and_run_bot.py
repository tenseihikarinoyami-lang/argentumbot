"""
🔧 COMPREHENSIVE FIX EXECUTION SCRIPT
Diagnoses WebSocket cache issue and runs bot with real data verification
"""
import sys
import json
import time
import asyncio
from datetime import datetime
from typing import Dict, List, Any

print("""
╔════════════════════════════════════════════════════════════════════════════╗
║  🔧 WEBSOCKET CACHE FIX & BOT EXECUTION - COMPREHENSIVE DIAGNOSTIC        ║
╚════════════════════════════════════════════════════════════════════════════╝
""")

# Import modules
print("[1/3] Importing modules...")
try:
    from broker_capture import BrokerCapture
    from market_data_service import MarketDataService
    from data_interceptor import WebSocketInterceptor
    from main import TradingBot
    import config_validator
    print("✅ All modules imported successfully")
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

# Validate configuration
print("\n[2/3] Validating configuration...")
try:
    with open('config.json', 'r') as f:
        config = json.load(f)
    print(f"✅ Config loaded: {len(config['assets'])} assets")
except Exception as e:
    print(f"❌ Config error: {e}")
    sys.exit(1)

# Show WebSocket Status
print("\n[3/3] Checking WebSocket Listener Status...")
ws_listener = WebSocketInterceptor()
print(f"✅ WebSocket Listener initialized")
print(f"   - Candles cache size: {len(ws_listener.candles_cache)}")
print(f"   - Quotes cache size: {len(ws_listener.quotes_cache)}")
print(f"   - Messages received: {ws_listener.message_count}")

# Test normalization
print("\n" + "="*80)
print("🧪 TESTING ASSET NORMALIZATION")
print("="*80)

test_assets = [
    "BRLUSD_otc",
    "USD/BRL_otc",
    "EURUSD_otc",
    "EUR/USD-otc",
]

for asset_name in test_assets:
    normalized = WebSocketInterceptor.normalize_asset_name(asset_name)
    print(f"  '{asset_name}' → '{normalized}'")

print("\n" + "="*80)
print("💡 INSTRUCTIONS FOR REAL DATA CAPTURE")
print("="*80)

print("""
The bot is now configured to:

1. ✅ Listen to WebSocket events including "BRLUSD_otc", "EURUSD_otc", etc.
2. ✅ Process asset name events (new handler added)
3. ✅ Normalize all asset names consistently
4. ✅ Store data in cache with normalized keys
5. ✅ Retrieve data from cache for trading signals
6. ✅ Fall back to chart extraction if WebSocket is empty

EXPECTED BEHAVIOR IN LOGS:

✅ CORRECT (Real WebSocket data):
   📊 [WS] Recibidos 700+ frames
   ✅ [WS-REAL] Datos WebSocket en tiempo real para USD/BRL (OTC)
   🔊 [MDS] WebSocket real-time para EUR/USD_OTC
   ℹ️  [DEBUG-WS] Activos REALMENTE en cache: ['USD/BRL (OTC)', 'EUR/USD (OTC)', ...]

❌ INCORRECT (Still using simulated data):
   ℹ️  [DEBUG-WS] Activos REALMENTE en cache: []
   🚨 [CRÍTICO] ¡¡¡USANDO DATOS SIMULADOS!!!

NEXT STEPS:

1. Open another PowerShell (Admin) and run:
   & "C:\\Program Files\\Google\\Chrome\\Application\\chrome.exe" --remote-debugging-port=9222 https://qxbroker.com
   
2. Once Chrome is running and you see data in the broker website, 
   execute in another PowerShell:
   python main.py
   
3. Monitor the logs for:
   - WebSocket frames: "📊 [WS] Recibidos XXX frames"
   - Real data: "✅ [WS-REAL] Datos WebSocket"
   - Signals: Look for "[DEMAND]" or cycle analysis
   
4. If you still see simulated data:
   - Check if events "BRLUSD_otc", "EURUSD_otc" are in logs
   - These should now be processed by new handler
   - Verify cache is being populated

═══════════════════════════════════════════════════════════════════════════════

To execute the bot directly from here, press ENTER:
""")

try:
    input()
    
    print("\n" + "="*80)
    print("🚀 STARTING TRADING BOT")
    print("="*80 + "\n")
    
    # Initialize bot
    try:
        bot = TradingBot()
        print("✅ Trading bot initialized")
        
        # Start bot
        bot.start()
        print("✅ Bot started successfully")
        
        # Run trading loop
        print("\n🔄 Starting main trading loop...\n")
        bot.run_trading_loop_parallel()
        
    except KeyboardInterrupt:
        print("\n\n[CTRL-C] Bot stopped by user")
        if 'bot' in locals():
            bot.stop()
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

except KeyboardInterrupt:
    print("\n\n❌ Execution cancelled")
    sys.exit(0)