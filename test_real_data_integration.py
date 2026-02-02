#!/usr/bin/env python3
"""
Integration test: Verify real data capture and signal processing
Tests with multiple currencies to ensure everything works
"""

import sys
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

import asyncio
import json
from data_interceptor import WebSocketInterceptor

def simulate_websocket_data():
    """Simulate WebSocket data capture from multiple currencies"""
    print("\n" + "="*80)
    print("🧪 INTEGRATION TEST: REAL DATA CAPTURE SIMULATION")
    print("="*80 + "\n")
    
    ws_listener = WebSocketInterceptor()
    
    # Simulated market data for multiple currencies
    test_currencies = [
        'EUR/USD',
        'GBP/USD (OTC)',
        'USD/JPY',
        'USD/BRL (OTC)',
        'AUD/USD',
        'NZD/USD',
        'USD/CAD',
        'USD/CHF',
        'EUR/GBP',
        'EUR/JPY (OTC)',
    ]
    
    # Simulate WebSocket frames for each currency
    print("📡 SIMULANDO RECEPCIÓN DE DATOS DEL WEBSOCKET...\n")
    
    for idx, asset in enumerate(test_currencies):
        # Create simulated OHLC data
        base_price = 100.0 + (idx % 5)
        candle = {
            'asset': asset,
            'time': 1697980264 + idx * 60,
            'open': base_price,
            'high': base_price + 0.005,
            'low': base_price - 0.005,
            'close': base_price + 0.002,
        }
        
        # Create socket.io frame with \x04 prefix (new format)
        message = ["option.ohlc", candle]
        frame_data = json.dumps([message]).encode('utf-8')
        frame_with_prefix = b'\x04' + frame_data
        
        # Process frame
        ws_listener._on_frame_received(frame_with_prefix)
        print(f"   ✅ {asset}: Precio simulado {base_price:.4f}")
    
    print(f"\n📊 ESTADO DESPUÉS DE SIMULACIÓN:")
    debug_status = ws_listener.get_debug_status()
    
    print(f"\n   Total de frames procesados: {debug_status['message_count']}")
    print(f"   Tipos de frame: {debug_status['frame_types']}")
    print(f"\n   ACTIVOS CAPTURADOS ({len(debug_status['cached_assets'])}):")
    
    for asset in debug_status['cached_assets']:
        candle_count = debug_status['cached_candles_count'].get(asset, 0)
        price = debug_status.get('cached_quotes', {}).get(asset, 'N/A')
        print(f"      ✅ {asset}: {candle_count} candles, Precio: {price}")
    
    # Now test data retrieval
    print(f"\n" + "-"*80)
    print("🧪 TESTING DATA RETRIEVAL METHOD\n")
    
    for asset in test_currencies:
        candles = ws_listener.get_candles(asset, max_age_seconds=60)
        if candles:
            latest = candles[-1]
            print(f"   ✅ {asset}: {len(candles)} candles")
            print(f"      Última: O:{latest['open']:.4f} H:{latest['high']:.4f} L:{latest['low']:.4f} C:{latest['close']:.4f}")
        else:
            print(f"   ⚠️ {asset}: Sin datos")
    
    # Test asset name normalization
    print(f"\n" + "-"*80)
    print("🧪 TESTING ASSET NAME NORMALIZATION\n")
    
    normalization_tests = [
        ('USD/BRL_otc', 'USD/BRL (OTC)'),
        ('eur/usd', 'eur/usd'),
        ('GBP/USD (OTC)', 'GBP/USD (OTC)'),
        ('NZD/CHF-otc', 'NZD/CHF (OTC)'),
    ]
    
    for original, expected in normalization_tests:
        normalized = WebSocketInterceptor.normalize_asset_name(original)
        status = "✅" if normalized == expected else "⚠️"
        print(f"   {status} {original} → {normalized} (esperado: {expected})")
    
    print("\n" + "="*80)
    print("✅ INTEGRATION TEST COMPLETADO")
    print("="*80 + "\n")
    
    return len(debug_status['cached_assets']) == len(test_currencies)

if __name__ == '__main__':
    success = simulate_websocket_data()
    sys.exit(0 if success else 1)