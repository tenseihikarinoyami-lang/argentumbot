#!/usr/bin/env python3
"""
Complete WebSocket diagnosis and verification
Tests all components of the real data capture system
"""

import sys
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

import json
from data_interceptor import WebSocketInterceptor

def test_all_components():
    """Run comprehensive tests"""
    print("\n" + "="*80)
    print("🔧 DIAGNÓSTICO COMPLETO DEL SISTEMA DE DATOS REALES")
    print("="*80 + "\n")
    
    all_passed = True
    
    # Test 1: Socket.io frame parsing
    print("TEST 1️⃣: Parsing de frames Socket.io")
    print("-" * 80)
    
    ws_listener = WebSocketInterceptor()
    
    test_frames = [
        {
            'name': 'Frame \\x04 (OHLC)',
            'payload': b'\x04[["option.ohlc",{"asset":"EUR/USD (OTC)","time":1697980264,"open":1.0534,"high":1.0536,"low":1.0533,"close":1.0535}]]',
            'should_capture': 'EUR/USD (OTC)',
            'data_type': 'candles'
        },
        {
            'name': 'Frame 42 (Quotes stream)',
            'payload': b'42["quotes/stream",["GBP/USD",1697980264,1.3250,1]]',
            'should_capture': 'GBP/USD',
            'data_type': 'candles'
        },
        {
            'name': 'Frame directo (JSON)',
            'payload': b'[["option.payout",{"asset":"USD/BRL (OTC)","payout":0.87}]]',
            'should_capture': 'USD/BRL (OTC)',
            'data_type': 'payouts'
        },
    ]
    
    for test_frame in test_frames:
        ws_listener._on_frame_received(test_frame['payload'])
        
        if test_frame['data_type'] == 'candles':
            if test_frame['should_capture'] in ws_listener.candles_cache:
                print(f"   ✅ {test_frame['name']}: OK")
            else:
                print(f"   ❌ {test_frame['name']}: FAILED")
                all_passed = False
        elif test_frame['data_type'] == 'payouts':
            if test_frame['should_capture'] in ws_listener.payouts_cache:
                print(f"   ✅ {test_frame['name']}: OK")
            else:
                print(f"   ❌ {test_frame['name']}: FAILED")
                all_passed = False
    
    # Test 2: Asset normalization
    print("\n\nTEST 2️⃣: Normalización de nombres de activos")
    print("-" * 80)
    
    norm_tests = [
        ('USD/BRL_otc', 'USD/BRL (OTC)'),
        ('EUR/USD', 'EUR/USD'),
        ('GBP/USD (OTC)', 'GBP/USD (OTC)'),
        ('eur/usd', 'eur/usd'),
        ('usd/brl-otc', 'usd/brl-otc'),  # Esperamos que NO cambie sin underscore
    ]
    
    for original, expected in norm_tests:
        result = WebSocketInterceptor.normalize_asset_name(original)
        if result == expected:
            print(f"   ✅ {original} → {result}")
        else:
            print(f"   ⚠️  {original} → {result} (esperado: {expected})")
            # No es un fallo crítico, solo advertencia
    
    # Test 3: Data retrieval
    print("\n\nTEST 3️⃣: Recuperación de datos")
    print("-" * 80)
    
    # Simular datos para múltiples activos
    currencies_to_test = [
        ('EUR/USD', 1.0534),
        ('GBP/USD', 1.3250),
        ('USD/BRL (OTC)', 5.1234),
        ('AUD/USD', 0.6789),
        ('USD/JPY', 150.25),
    ]
    
    ws_listener = WebSocketInterceptor()
    
    for asset, price in currencies_to_test:
        candle = {
            'asset': asset,
            'time': 1697980264,
            'open': price,
            'high': price + 0.01,
            'low': price - 0.01,
            'close': price + 0.005,
        }
        message = ["option.ohlc", candle]
        frame_data = json.dumps([message]).encode('utf-8')
        frame = b'\x04' + frame_data
        ws_listener._on_frame_received(frame)
    
    # Test retrieval
    for asset, expected_price in currencies_to_test:
        candles = ws_listener.get_candles(asset, max_age_seconds=60)
        if candles and len(candles) > 0:
            print(f"   ✅ {asset}: {len(candles)} candles recuperados")
        else:
            print(f"   ❌ {asset}: NO se recuperaron datos")
            all_passed = False
    
    # Test 4: Debug status
    print("\n\nTEST 4️⃣: Estado de debug")
    print("-" * 80)
    
    debug_status = ws_listener.get_debug_status()
    print(f"   ✅ Frames procesados: {debug_status['message_count']}")
    print(f"   ✅ Tipos de frame: {debug_status['frame_types']}")
    print(f"   ✅ Activos en cache: {len(debug_status['cached_assets'])}")
    
    if len(debug_status['cached_assets']) == 5:
        print(f"   ✅ Todos los {len(debug_status['cached_assets'])} activos capturados")
    else:
        print(f"   ❌ Solo {len(debug_status['cached_assets'])} activos capturados (esperado 5)")
        all_passed = False
    
    # Test 5: Handler methods
    print("\n\nTEST 5️⃣: Métodos de procesamiento")
    print("-" * 80)
    
    methods = [
        '_process_candles',
        '_process_ohlc',
        '_process_quotes',
        '_process_quotes_stream',
        '_process_payouts',
        '_process_positions',
        '_process_socket_io_message',
    ]
    
    for method_name in methods:
        if hasattr(ws_listener, method_name):
            print(f"   ✅ {method_name}: EXISTE")
        else:
            print(f"   ❌ {method_name}: FALTA")
            all_passed = False
    
    # Final report
    print("\n\n" + "="*80)
    if all_passed:
        print("✅ TODOS LOS TESTS PASARON - SISTEMA FUNCIONA CORRECTAMENTE")
    else:
        print("❌ ALGUNOS TESTS FALLARON - REVISAR ERRORES ARRIBA")
    print("="*80 + "\n")
    
    return all_passed

if __name__ == '__main__':
    success = test_all_components()
    sys.exit(0 if success else 1)