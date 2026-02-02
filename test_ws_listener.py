#!/usr/bin/env python3
"""
Quick test to verify WebSocket listener is capturing frames
"""
import asyncio
import time
from data_interceptor import WebSocketInterceptor

async def test_ws_listener():
    """Test WebSocket listener without full bot"""
    print("\n" + "="*60)
    print("WEBSOCKET LISTENER TEST")
    print("="*60)
    
    # Create interceptor
    ws = WebSocketInterceptor()
    print(f"\n[TEST] WebSocketInterceptor initialized")
    print(f"   Initial message_count: {ws.message_count}")
    print(f"   Initial candles_cache: {len(ws.candles_cache)} assets")
    
    # Simular que se registra correctamente
    print(f"\n[TEST] Simulating listener registration...")
    print(f"   message_count: {ws.message_count}")
    
    # Simular frame recibido
    print(f"\n[TEST] Simulating frame reception...")
    test_payload = b'42["quotes/stream",{"NZD/CHF_otc":0.45986}]'
    ws._on_frame_received(test_payload)
    
    print(f"   message_count after frame: {ws.message_count}")
    print(f"   candles_cache: {ws.candles_cache}")
    print(f"   ws_data keys: {list(ws.ws_data.keys())}")
    
    if ws.message_count > 0:
        print(f"\n✅ [TEST] SUCCESS - Listener is working!")
    else:
        print(f"\n❌ [TEST] FAILED - message_count is still 0")
    
    print("\n" + "="*60)

if __name__ == "__main__":
    asyncio.run(test_ws_listener())