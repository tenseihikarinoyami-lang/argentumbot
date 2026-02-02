#!/usr/bin/env python3
"""
🔍 Diagnóstico de WebSocket - Investigar por qué está usando datos SIMULADOS
cuando tiene 86,900+ frames recibidos
"""

import requests
import json
from datetime import datetime

print("=" * 80)
print("🔍 DIAGNÓSTICO: ¿POR QUÉ USA DATOS SIMULADOS CON 86,900+ FRAMES?")
print("=" * 80)

# 1. Verificar API del bot
print("\n1️⃣ VERIFICANDO CONEXIÓN A BOT (puerto 5000)...")
try:
    resp = requests.get("http://localhost:5000/api/statistics", timeout=3)
    if resp.status_code == 200:
        stats = resp.json()
        print("   ✅ Bot conectado")
        print(f"      - Total señales: {stats.get('total', 0)}")
        print(f"      - Win Rate: {stats.get('win_rate', 0):.1f}%")
        print(f"      - Estado Bot: {stats.get('bot_status', 'N/A')}")
    else:
        print(f"   ❌ Status {resp.status_code}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# 2. Verificar señales actuales
print("\n2️⃣ VERIFICANDO SEÑALES EN DASHBOARD...")
try:
    resp = requests.get("http://localhost:5000/api/signals", timeout=3)
    if resp.status_code == 200:
        signals = resp.json()
        print(f"   ✅ {len(signals)} señales en dashboard")
        if signals:
            sig = signals[0]
            print(f"      - Última: {sig.get('asset')} {sig.get('signal_type')} @ {sig.get('timeframe')}m")
            print(f"      - Entry: {sig.get('entry_price', 'N/A')}")
            print(f"      - Exit: {sig.get('exit_price', 'N/A')}")
            print(f"      - Resultado: {sig.get('result', 'pendiente')}")
    else:
        print(f"   ❌ Status {resp.status_code}")
except Exception as e:
    print(f"   ❌ Error: {e}")

# 3. Diagnóstico del problema
print("\n3️⃣ ANÁLISIS DEL PROBLEMA...")
print("""
SÍNTOMAS OBSERVADOS:
  ✓ WebSocket: 86,900+ frames recibidos ✅
  ✓ Bot: Funcionando ✅
  ✓ API: Respondiendo ✅
  ✗ Datos: SIMULADOS ❌
  
CAUSA PROBABLE:
  El WebSocket recibe frames pero NO se convierten en velas OHLC
  
INVESTIGACIÓN NECESARIA:
  1. ¿Dónde se procesan los frames en velas?
     → Archivo: data_interceptor.py
     → Función: WebSocketInterceptor.process_frame()
     → Problema: Posiblemente no procesa correctamente los tipos de frames
  
  2. ¿Dónde se almacena candles_cache?
     → Archivo: broker_capture.py
     → Línea: capture_candles_from_chart()
     → Estado: candles_cache vacío aunque frames se reciben
  
  3. ¿Cómo fluye el dato?
     WebSocket frames
       ↓ (recibidos: 86,900+)
     WebSocketInterceptor.process_frame()
       ↓ (¿SE PROCESA?)
     candles_cache / ws_listener.candles_cache
       ↓ (¿VACÍO?)
     broker_capture.get_dataframe()
       ↓ (¿NO ENCUENTRA DATOS?)
     _simulate_candles()
       ↓ (FALLBACK)
     DATOS SIMULADOS ❌
  
LOGS QUE VEMOS:
  ✅ "[WS] Recibidos 86900 frames" ← Se reciben
  ❌ "🎯 Activos en cache: []" ← Pero cache está VACÍO
  ❌ "¡¡¡USANDO DATOS SIMULADOS!!!" ← Cae al fallback

INVESTIGACIÓN PASO A PASO:
""")

print("\n4️⃣ VERIFICAR CONFIGURACIÓN...")
try:
    with open("config.json", "r") as f:
        config = json.load(f)
        print("   ✅ config.json cargado")
        
        # Verificar activos
        assets = config.get('assets', [])
        print(f"      - Activos configurados: {len(assets)}")
        if assets:
            print(f"        Primero: {assets[0]}")
        
        # Verificar timeframes
        timeframes = config.get('timeframes', [])
        print(f"      - Timeframes: {timeframes}")
        
        # Verificar WebSocket
        ws_config = config.get('broker', {}).get('websocket', {})
        print(f"      - WebSocket activo: {ws_config.get('enabled', False)}")
        
except Exception as e:
    print(f"   ❌ Error: {e}")

print("\n5️⃣ RECOMENDACIONES...")
print("""
🔧 SOLUCIONES A INTENTAR:

A) VERIFICAR QUE WEBSOCKET PROCESA FRAMES:
   1. Abre browser dev tools (F12)
   2. Network → WS
   3. Busca: wss://ws2.qxbroker.com/socket.io/
   4. Verifica que recibe frames continuamente
   
B) ACTIVAR LOGS DEBUG EN data_interceptor.py:
   1. Buscar: WebSocketInterceptor
   2. Agregar prints en process_frame()
   3. Ver si se procesan correctamente
   
C) VERIFICAR NORMALIZACIÓN DE NOMBRES:
   En broker_capture.py capture_candles_from_chart()
   - Asset en config: "USD/PHP (OTC)"
   - WebSocket puede tener: "USD/PHP_otc" o "USD/PHP_OTC"
   - La normalización puede estar fallando
   
D) OPCIÓN NUCLEAR: FORZAR DATOS REALES
   En broker_capture.py, función capture_candles_from_chart():
   - Desabilitar simulación
   - Forzar a obtener datos de API externa
   - Usar datos históricos de Quotex directamente
""")

print("\n6️⃣ SCRIPT DE DEBUG...")
print("""
Para siguiente reinicio, agregar estos prints en:

📄 data_interceptor.py → process_frame():
   print(f"[WS-DEBUG] Frame: tipo={type}, asset={asset}, ...")
   
📄 broker_capture.py → capture_candles_from_chart():
   print(f"[CACHE-DEBUG] candles_cache keys: {list(self.market_data_service.ws_listener.candles_cache.keys())}")
   print(f"[CACHE-DEBUG] Buscando: {normalized_asset}")
   print(f"[CACHE-DEBUG] En cache: {search_key in ws_listener.candles_cache}")
""")

print("\n" + "=" * 80)
print("📋 PRÓXIMOS PASOS:")
print("=" * 80)
print("""
1. Reinicia el bot: Ctrl+C en terminal
2. Busca en logs: "USANDO DATOS SIMULADOS"
3. Mira línea anterior para ver CUÁL fue el último intento fallido
4. Eso te indicará dónde está el problema
5. Comparte los logs específicos para diagnóstico exacto
""")
print("=" * 80 + "\n")