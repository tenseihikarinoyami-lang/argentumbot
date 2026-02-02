#!/usr/bin/env python3
"""
Final verification: Simulates complete analysis cycle with real data capture
"""

import sys
sys.path.insert(0, r'c:\Users\usuario\Documents\2')

import json
from data_interceptor import WebSocketInterceptor

def simulate_complete_analysis_cycle():
    """Simulate a complete bot analysis cycle with multiple currencies"""
    print("\n" + "="*80)
    print("🚀 SIMULACIÓN COMPLETA DE CICLO DE ANÁLISIS CON DATOS REALES")
    print("="*80 + "\n")
    
    # Currencies to test (same as in config.json)
    test_currencies = [
        ('EUR/USD', 1.0850),
        ('GBP/USD (OTC)', 1.2750),
        ('USD/JPY', 150.85),
        ('USD/BRL (OTC)', 5.1200),
        ('AUD/USD', 0.6850),
        ('NZD/USD', 0.6150),
        ('USD/CAD', 1.3650),
        ('USD/CHF', 0.9250),
    ]
    
    print(f"📊 CONFIGURACIÓN DEL TEST:")
    print(f"   Activos a analizar: {len(test_currencies)}")
    print(f"   Timeframe: 1 minuto\n")
    
    # Initialize WebSocket listener
    ws_listener = WebSocketInterceptor()
    
    print("📡 FASE 1: Captura de datos del WebSocket")
    print("-" * 80)
    
    # Simulate WebSocket receiving data for each currency
    for asset, base_price in test_currencies:
        # Simulate multiple candles for each asset
        for i in range(5):
            candle = {
                'asset': asset,
                'time': 1697980264 + (i * 60),
                'open': base_price + (i * 0.001),
                'high': base_price + (i * 0.001) + 0.005,
                'low': base_price + (i * 0.001) - 0.005,
                'close': base_price + (i * 0.001) + 0.002,
            }
            message = ["option.ohlc", candle]
            frame_data = json.dumps([message]).encode('utf-8')
            frame = b'\x04' + frame_data
            ws_listener._on_frame_received(frame)
        
        print(f"   ✅ {asset}: 5 candles capturados")
    
    print(f"\n📊 FASE 2: Verificación de datos capturados")
    print("-" * 80)
    
    debug_status = ws_listener.get_debug_status()
    print(f"   Total frames: {debug_status['message_count']}")
    print(f"   Activos únicos: {len(debug_status['cached_assets'])}")
    print(f"   Candles por activo: {list(debug_status['cached_candles_count'].values())}\n")
    
    print(f"📊 FASE 3: Análisis de cada moneda")
    print("-" * 80)
    
    analysis_results = []
    
    for asset, _ in test_currencies:
        candles = ws_listener.get_candles(asset, max_age_seconds=60)
        
        if candles and len(candles) > 0:
            latest = candles[-1]
            
            # Simple trend analysis
            if len(candles) >= 2:
                prev_close = candles[-2]['close']
                curr_close = latest['close']
                trend = "📈 BULL" if curr_close > prev_close else "📉 BEAR"
            else:
                trend = "➡️  NEUTRAL"
            
            # Calculate volatility
            highs = [c['high'] for c in candles]
            lows = [c['low'] for c in candles]
            volatility = ((max(highs) - min(lows)) / min(lows)) * 100
            
            result = {
                'asset': asset,
                'candles': len(candles),
                'latest_price': latest['close'],
                'trend': trend,
                'volatility': volatility
            }
            analysis_results.append(result)
            
            print(f"   {asset}:")
            print(f"      Candles: {len(candles)}")
            print(f"      Último cierre: {latest['close']:.4f}")
            print(f"      Tendencia: {trend}")
            print(f"      Volatilidad: {volatility:.2f}%\n")
        else:
            print(f"   ❌ {asset}: SIN DATOS\n")
    
    print(f"📊 FASE 4: Resumen de resultados")
    print("-" * 80)
    
    success_rate = (len(analysis_results) / len(test_currencies)) * 100
    
    print(f"\n   ✅ Análisis completados: {len(analysis_results)}/{len(test_currencies)} ({success_rate:.0f}%)")
    
    if len(analysis_results) > 0:
        # Find best opportunities
        bull_count = sum(1 for r in analysis_results if "BULL" in r['trend'])
        bear_count = sum(1 for r in analysis_results if "BEAR" in r['trend'])
        
        print(f"   📈 Oportunidades BULL: {bull_count}")
        print(f"   📉 Oportunidades BEAR: {bear_count}")
        
        # Highest volatility
        highest_vol = max(analysis_results, key=lambda x: x['volatility'])
        print(f"   🔥 Mayor volatilidad: {highest_vol['asset']} ({highest_vol['volatility']:.2f}%)")
    
    print("\n" + "="*80)
    
    if len(analysis_results) == len(test_currencies):
        print("✅ SIMULACIÓN COMPLETADA CON ÉXITO - TODOS LOS ACTIVOS ANALIZADOS")
    else:
        print(f"⚠️  SIMULACIÓN COMPLETADA - {len(test_currencies) - len(analysis_results)} activos sin datos")
    
    print("="*80 + "\n")
    
    print("📝 PRÓXIMOS PASOS:")
    print("   1. Ejecutar con datos reales: chrome.exe --remote-debugging-port=9222")
    print("   2. Luego ejecutar: python main.py")
    print("   3. Verificar en los logs que dice '[WS-REAL] Datos WebSocket en tiempo real'")
    print("   4. Confirmar que NO aparece '¡¡¡USANDO DATOS SIMULADOS!!!'\n")
    
    return len(analysis_results) == len(test_currencies)

if __name__ == '__main__':
    success = simulate_complete_analysis_cycle()
    sys.exit(0 if success else 1)