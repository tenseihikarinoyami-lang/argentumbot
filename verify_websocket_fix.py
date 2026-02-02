#!/usr/bin/env python3
"""
Verify WebSocket fix without running full bot
"""

import sys
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

import json
from data_interceptor import WebSocketInterceptor

def test_socket_io_parsing():
    """Test que el parsing de socket.io está correcto"""
    print("\n" + "="*80)
    print("🧪 TESTING SOCKET.IO MESSAGE PARSING")
    print("="*80 + "\n")
    
    ws_listener = WebSocketInterceptor()
    
    # Test data - simulating different WebSocket frame formats
    test_cases = [
        # Format 1: \x04 prefix (corrected)
        {
            'name': 'Frame con prefijo \\x04 (CORREGIDO)',
            'payload': b'\x04[["option.ohlc",{"asset":"EUR/USD (OTC)","time":1697980264,"open":1.0534,"high":1.0536,"low":1.0533,"close":1.0535}]]',
            'expected_asset': 'EUR/USD (OTC)'
        },
        # Format 2: 42 prefix (original format)
        {
            'name': 'Frame con prefijo 42 (ORIGINAL)',
            'payload': b'42["quotes/stream",["EUR/USD",1697980264,1.0535,1]]',
            'expected_asset': 'EUR/USD'
        },
        # Format 3: Direct JSON after normalization
        {
            'name': 'Frame con JSON directo',
            'payload': b'[["option.payout",{"asset":"GBP/USD (OTC)","payout":0.87}]]',
            'expected_asset': 'GBP/USD (OTC)'
        }
    ]
    
    for test_case in test_cases:
        print(f"\n📋 TEST: {test_case['name']}")
        print(f"   Payload: {test_case['payload'][:80]}...")
        
        try:
            # Simulate frame reception
            ws_listener._on_frame_received(test_case['payload'])
            
            # Check if data was captured
            if test_case['expected_asset'] in ws_listener.candles_cache:
                count = len(ws_listener.candles_cache[test_case['expected_asset']])
                print(f"   ✅ CAPTURADO: {test_case['expected_asset']} ({count} candles)")
                candle = ws_listener.candles_cache[test_case['expected_asset']][0]
                print(f"      Candle: {candle}")
            elif test_case['expected_asset'] in ws_listener.quotes_cache:
                price = ws_listener.quotes_cache[test_case['expected_asset']]
                print(f"   ✅ CAPTURADO: {test_case['expected_asset']} (precio: {price})")
            elif test_case['expected_asset'] in ws_listener.payouts_cache:
                payout = ws_listener.payouts_cache[test_case['expected_asset']]
                print(f"   ✅ CAPTURADO: {test_case['expected_asset']} (payout: {payout})")
            else:
                print(f"   ⚠️ No se capturó {test_case['expected_asset']}")
                print(f"      Activos en cache: {list(ws_listener.candles_cache.keys())}")
        except Exception as e:
            print(f"   ❌ ERROR: {e}")
            import traceback
            traceback.print_exc()
    
    # Show debug status
    print("\n" + "-"*80)
    print("📊 DEBUG STATUS:")
    debug_status = ws_listener.get_debug_status()
    print(f"   Frames procesados: {debug_status['message_count']}")
    print(f"   Tipos de frame: {debug_status['frame_types']}")
    print(f"   Activos en cache: {debug_status['cached_assets']}")
    print(f"   Candles por activo: {debug_status['cached_candles_count']}")
    if debug_status['cached_quotes']:
        print(f"   Precios: {debug_status['cached_quotes']}")
    
    print("\n" + "="*80)
    print("✅ TEST COMPLETADO")
    print("="*80 + "\n")

if __name__ == '__main__':
    test_socket_io_parsing()