#!/usr/bin/env python3
"""
Test WebSocket data capture fix
Verifies that real market data is being captured correctly
"""

import time
import sys
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

from main import TradingBot

def test_websocket_capture():
    """Test that WebSocket is capturing real data"""
    print("\n" + "="*80)
    print("🧪 TESTING WEBSOCKET DATA CAPTURE")
    print("="*80 + "\n")
    
    try:
        # Initialize bot
        print("[1/4] Inicializando bot...")
        bot = TradingBot()
        
        print("[2/4] Iniciando conexión...")
        bot.start()
        
        print("[3/4] Esperando que WebSocket capture datos (30 segundos)...")
        time.sleep(30)
        
        print("[4/4] Verificando datos capturados...")
        
        # Check WebSocket listener status
        if hasattr(bot.broker, 'market_data_service') and hasattr(bot.broker.market_data_service, 'ws_listener'):
            ws_listener = bot.broker.market_data_service.ws_listener
            debug_status = ws_listener.get_debug_status()
            
            print(f"\n✅ WEBSOCKET STATUS:")
            print(f"   Frames recibidos: {debug_status['message_count']}")
            print(f"   Tipos de frame: {debug_status['frame_types']}")
            print(f"   Activos en cache: {len(debug_status['cached_assets'])}")
            print(f"   Activos: {debug_status['cached_assets']}")
            
            if debug_status['cached_candles_count']:
                print(f"\n✅ CANDLES EN CACHE:")
                for asset, count in debug_status['cached_candles_count'].items():
                    print(f"   {asset}: {count} velas")
            
            if debug_status['cached_quotes']:
                print(f"\n✅ PRECIOS EN CACHE:")
                for asset, price in debug_status['cached_quotes'].items():
                    print(f"   {asset}: {price}")
            
            if debug_status['recent_events']:
                print(f"\n✅ EVENTOS RECIENTES:")
                for event in debug_status['recent_events'][-5:]:
                    print(f"   {event}")
            
            # Test a specific asset
            test_assets = bot.config.get('assets', [])[:2]
            if test_assets:
                print(f"\n🧪 PROBANDO CON ACTIVOS: {test_assets}")
                for asset in test_assets:
                    try:
                        # Try to get candles using the fixed method
                        import asyncio
                        candles = asyncio.run(
                            bot.broker._capture_candles_from_chart_async(asset, 1, "[TEST]")
                        )
                        if candles and len(candles) > 0:
                            print(f"   ✅ {asset}: OBTENIDOS {len(candles)} candles REALES")
                            print(f"      Primer candle: {candles[0]}")
                        else:
                            print(f"   ❌ {asset}: No se obtuvieron datos")
                    except Exception as e:
                        print(f"   ❌ {asset}: Error - {e}")
        else:
            print("❌ MarketDataService no inicializado correctamente")
        
        print("\n" + "="*80)
        print("✅ TEST COMPLETADO")
        print("="*80 + "\n")
        
    except Exception as e:
        print(f"\n❌ ERROR EN TEST: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("Limpiando...")

if __name__ == '__main__':
    test_websocket_capture()