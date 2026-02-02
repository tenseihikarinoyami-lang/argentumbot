"""
Test comprehensive para verificar que WebSocket cache + market_data_service funcionan correctamente
con normalización de nombres de activos.
"""

import json
import time
from datetime import datetime
from data_interceptor import WebSocketInterceptor, DataInterceptor
from market_data_service import MarketDataService

def test_websocket_cache_normalization():
    """Test que WebSocket interceptor normaliza y almacena datos correctamente"""
    print("\n" + "="*80)
    print("TEST 1: WebSocket Cache Normalization")
    print("="*80)
    
    interceptor = WebSocketInterceptor()
    
    # Simular diferentes variantes de nombres de activos
    test_cases = [
        {
            'raw_asset': 'USD/BRL_otc',
            'expected_normalized': 'USD/BRL (OTC)',
            'description': 'Underscore format'
        },
        {
            'raw_asset': 'USD/BRL-otc',
            'expected_normalized': 'USD/BRL (OTC)',
            'description': 'Dash format'
        },
        {
            'raw_asset': 'EUR/USD_OTC',
            'expected_normalized': 'EUR/USD (OTC)',
            'description': 'Uppercase OTC'
        },
        {
            'raw_asset': 'GBP/USD',
            'expected_normalized': 'GBP/USD',
            'description': 'No OTC suffix'
        },
        {
            'raw_asset': 'USD/BRL (OTC)',
            'expected_normalized': 'USD/BRL (OTC)',
            'description': 'Already normalized'
        },
    ]
    
    for test in test_cases:
        normalized = WebSocketInterceptor.normalize_asset_name(test['raw_asset'])
        status = "✅" if normalized == test['expected_normalized'] else "❌"
        print(f"   {status} {test['description']}: '{test['raw_asset']}' → '{normalized}'")
        assert normalized == test['expected_normalized'], f"Normalization failed for {test['raw_asset']}"
    
    print("\n   ✅ Todas las normalizaciones son correctas")
    return True

def test_websocket_data_storage():
    """Test que WebSocket interceptor almacena datos normalizados en cache"""
    print("\n" + "="*80)
    print("TEST 2: WebSocket Data Storage with Normalization")
    print("="*80)
    
    interceptor = WebSocketInterceptor()
    
    # Simular datos de quotes stream con diferentes variantes
    test_data = [
        {
            'raw_asset': 'USD/BRL_otc',
            'timestamp': int(time.time()),
            'price': 5.125,
            'direction': 1
        },
        {
            'raw_asset': 'EUR/USD-otc',
            'timestamp': int(time.time()),
            'price': 1.0825,
            'direction': 0
        },
        {
            'raw_asset': 'GBP/USD',
            'timestamp': int(time.time()),
            'price': 1.2650,
            'direction': 1
        }
    ]
    
    # Procesar cada uno
    for data in test_data:
        # Simular mensaje Socket.io con quotes stream
        message = [
            'quotes/stream',
            [
                data['raw_asset'],
                data['timestamp'],
                data['price'],
                data['direction']
            ]
        ]
        interceptor._process_socket_io_message(message)
    
    # Verificar que se almacenaron con nombres normalizados
    print("\n   Activos en cache:")
    for asset_key in interceptor.candles_cache.keys():
        candles = interceptor.candles_cache[asset_key]
        print(f"      ✅ {asset_key}: {len(candles)} velas")
    
    assert 'USD/BRL (OTC)' in interceptor.candles_cache, "USD/BRL (OTC) not found in cache"
    assert 'EUR/USD (OTC)' in interceptor.candles_cache, "EUR/USD (OTC) not found in cache"
    assert 'GBP/USD' in interceptor.candles_cache, "GBP/USD not found in cache"
    
    print("\n   ✅ Todos los datos se almacenaron correctamente en cache")
    return True

def test_market_data_service_retrieval():
    """Test que MarketDataService recupera datos usando normalización"""
    print("\n" + "="*80)
    print("TEST 3: MarketDataService Data Retrieval with Normalization")
    print("="*80)
    
    # Crear servicio de datos
    service = MarketDataService()
    
    # Simular datos en WebSocket interceptor (con nombres normalizados)
    price = 5.125
    timestamp = int(time.time())
    candle = {
        'time': timestamp,
        'open': price,
        'high': price,
        'low': price,
        'close': price,
        'volume': 1
    }
    
    # Almacenar con nombre normalizado
    service.ws_listener.candles_cache['USD/BRL (OTC)'] = [candle]
    service.ws_listener.last_update['USD/BRL (OTC)'] = datetime.now()
    service.ws_listener.quotes_cache['USD/BRL (OTC)'] = price
    service.ws_listener.payouts_cache['USD/BRL (OTC)'] = 85.5
    
    # Intentar recuperar con diferentes variantes - DEBE FUNCIONAR GRACIAS A LA NORMALIZACIÓN
    retrieval_tests = [
        ('USD/BRL_otc', 'Underscore format'),
        ('USD/BRL-otc', 'Dash format'),
        ('USD/BRL (OTC)', 'Already normalized'),
        ('usd/brl_otc', 'Lowercase underscore'),
    ]
    
    print("\n   Intentando recuperar datos con diferentes variantes de nombres:")
    for asset_query, description in retrieval_tests:
        df = service.get_candles(asset_query, timeframe=1, max_age_seconds=60)
        
        if df is not None and not df.empty:
            print(f"      ✅ {description}: '{asset_query}' → {len(df)} velas recuperadas")
            assert len(df) == 1, f"Expected 1 candle for {asset_query}"
        else:
            print(f"      ❌ {description}: '{asset_query}' → NO ENCONTRADO")
            assert False, f"Failed to retrieve data for {asset_query}"
    
    # Probar también get_price y get_payout
    print("\n   Verificando recuperación de precio y payout:")
    
    price_result = service.get_price('USD/BRL_otc')
    if price_result == price:
        print(f"      ✅ get_price('USD/BRL_otc'): {price_result}")
    else:
        print(f"      ❌ get_price('USD/BRL_otc'): None (esperado: {price})")
        assert False, "Failed to get price"
    
    payout_result = service.get_payout('USD/BRL-otc')
    if payout_result == 85.5:
        print(f"      ✅ get_payout('USD/BRL-otc'): {payout_result}%")
    else:
        print(f"      ❌ get_payout('USD/BRL-otc'): None (esperado: 85.5%)")
        assert False, "Failed to get payout"
    
    print("\n   ✅ MarketDataService recupera datos correctamente con normalización")
    return True

def test_end_to_end_websocket_flow():
    """Test end-to-end: WebSocket → Storage → Retrieval"""
    print("\n" + "="*80)
    print("TEST 4: End-to-End WebSocket Flow")
    print("="*80)
    
    # Crear servicio
    service = MarketDataService()
    
    # Simular flujo real de datos
    print("\n   1. Simulando recepción de datos WebSocket...")
    
    # Variante 1: quotes/stream
    message1 = [
        'quotes/stream',
        [
            'BTC/USD_OTC',
            int(time.time()),
            42500.50,
            1
        ]
    ]
    service.ws_listener._process_socket_io_message(message1)
    print("      ✅ Procesado message: quotes/stream")
    
    # Variante 2: ohlc con formato dict
    message2 = [
        'option.ohlc',
        {
            'asset': 'EUR/USD-otc',
            'open': 1.0820,
            'high': 1.0830,
            'low': 1.0815,
            'close': 1.0825,
            'time': int(time.time())
        }
    ]
    service.ws_listener._process_socket_io_message(message2)
    print("      ✅ Procesado message: option.ohlc")
    
    # Variante 3: candles data
    message3 = [
        'option.get_candles',
        {
            'asset': 'GBP/JPY',
            'candles': [
                {
                    'time': int(time.time()),
                    'open': 168.50,
                    'high': 168.75,
                    'low': 168.25,
                    'close': 168.60,
                    'volume': 100
                }
            ]
        }
    ]
    service.ws_listener._process_socket_io_message(message3)
    print("      ✅ Procesado message: option.get_candles")
    
    print("\n   2. Verificando almacenamiento en cache...")
    print(f"      Activos en cache: {list(service.ws_listener.candles_cache.keys())}")
    
    print("\n   3. Recuperando datos con diferentes variantes...")
    
    # BTC/USD_OTC → BTC/USD (OTC)
    btc_data = service.get_candles('BTC/USD_OTC')
    print(f"      {'✅' if btc_data is not None else '❌'} BTC/USD_OTC: {len(btc_data) if btc_data is not None else 'No data'} velas")
    
    # EUR/USD-otc → EUR/USD (OTC)
    eur_data = service.get_candles('EUR/USD-otc')
    print(f"      {'✅' if eur_data is not None else '❌'} EUR/USD-otc: {len(eur_data) if eur_data is not None else 'No data'} velas")
    
    # GBP/JPY (sin OTC)
    gbp_data = service.get_candles('GBP/JPY')
    print(f"      {'✅' if gbp_data is not None else '❌'} GBP/JPY: {len(gbp_data) if gbp_data is not None else 'No data'} velas")
    
    assert btc_data is not None and len(btc_data) > 0, "Failed to retrieve BTC data"
    assert eur_data is not None and len(eur_data) > 0, "Failed to retrieve EUR data"
    assert gbp_data is not None and len(gbp_data) > 0, "Failed to retrieve GBP data"
    
    print("\n   ✅ End-to-End flow completado exitosamente")
    return True

def main():
    """Run all tests"""
    print("\n\n")
    print("╔" + "="*78 + "╗")
    print("║" + " "*20 + "WEBSOCKET CACHE NORMALIZATION FIX TESTS" + " "*19 + "║")
    print("╚" + "="*78 + "╝")
    
    try:
        test_websocket_cache_normalization()
        test_websocket_data_storage()
        test_market_data_service_retrieval()
        test_end_to_end_websocket_flow()
        
        print("\n" + "="*80)
        print("✅ TODOS LOS TESTS PASARON EXITOSAMENTE")
        print("="*80)
        print("\n🎉 La corrección está funcionando correctamente!")
        print("   • WebSocket normaliza nombres de activos correctamente")
        print("   • MarketDataService recupera datos con normalización")
        print("   • End-to-end flow completo y funcional")
        print()
        
        return True
    
    except Exception as e:
        print(f"\n❌ TEST FALLIDO: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = main()
    exit(0 if success else 1)