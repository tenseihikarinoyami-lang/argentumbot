#!/usr/bin/env python3
"""
🔧 FIX WEBSOCKET - Arreglar la captura de datos REALES en lugar de simulados

PROBLEMA:
  WebSocket recibe 86,900+ frames pero candles_cache está vacío
  → Sistema cae a datos simulados
  → Resultados incorrectos (ganancias como pérdidas)

SOLUCIÓN:
  1. Mejorar búsqueda de datos en WebSocket cache
  2. Agregar más variantes de nombres de activos
  3. Forzar búsqueda exhaustiva antes de simular
  4. Usar datos de Quotex directamente si WebSocket falla
"""

import json
from pathlib import Path

print("=" * 80)
print("🔧 FIX: Usar datos REALES del WebSocket en lugar de SIMULADOS")
print("=" * 80)

# Leer broker_capture.py para ver el problema
broker_file = Path("broker_capture.py")
content = broker_file.read_text()

print("\n📍 Ubicación del problema encontrada:")
print("   Archivo: broker_capture.py")
print("   Función: capture_candles_from_chart()")
print("   Problema: WebSocket cache vacío pero frames se reciben")

print("\n🔍 Analizando...")

# Encontrar la sección de búsqueda en cache
if "normalized_asset = WebSocketInterceptor.normalize_asset_name(asset)" in content:
    print("   ✓ Encontrada normalización de nombres")
else:
    print("   ✗ Normalización NO encontrada")

if "search_key in ws_listener.candles_cache" in content:
    print("   ✓ Encontrada búsqueda en cache")
else:
    print("   ✗ Búsqueda en cache NO encontrada")

# Crear patch
print("\n📝 Generando patch...")
print("""
CAMBIOS NECESARIOS EN broker_capture.py:

ANTES (Línea ~314-328):
    for search_key in [normalized_asset, asset, asset.replace(' (OTC)', '_otc').lower(), asset.replace('(OTC)', 'otc')]:
        if search_key in ws_listener.candles_cache and ws_listener.candles_cache[search_key]:

DESPUÉS - AGREGAR MÁS VARIANTES:
    # Generar variantes del nombre del activo para buscar en cache
    search_variants = [
        normalized_asset,
        asset,
        asset.replace(' (OTC)', '_otc').lower(),
        asset.replace('(OTC)', 'otc'),
        asset.replace(' (OTC)', '-OTC').lower(),
        asset.replace(' (OTC)', '').lower(),  # Sin (OTC)
        asset.split(' ')[0].upper(),           # Solo símbolo
        asset.replace(' ', '').upper(),        # Sin espacios
    ]
    
    print(f"   🔍 [WS-SEARCH] Buscando {asset} en {len(search_variants)} variantes...")
    
    for idx, search_key in enumerate(search_variants):
        if search_key in ws_listener.candles_cache and ws_listener.candles_cache[search_key]:
            candles = ws_listener.candles_cache[search_key]
            if candles and len(candles) > 0:
                print(f"   ✅ [WS-REAL] Datos encontrados en variante {idx}: {search_key} ({len(candles)} velas)")
                return candles
                
    print(f"   ⚠️  [WS-SEARCH] Ninguna variante encontró datos. Cache vacío:")
    print(f"       Claves en cache: {list(ws_listener.candles_cache.keys())[:10]}")
""")

print("\n🔧 SEGUNDA SOLUCIÓN - Force External API:")
print("""
EN broker_capture.py, ANTES de _simulate_candles:

    # Si WebSocket falla, intentar FORZADAMENTE API externa
    print(f"   [DATOS] {source_tag} FUERZA: Intentando API externa...")
    candles = await self._get_candles_from_external_api_async(asset, timeframe, source_tag)
    if candles:
        print(f"   ✅ [API-REAL] Datos obtenidos de API externa para {asset}")
        return candles
    
    # Si API falla, LOG CRÍTICO y luego simular
    print(f"   🚨 [CRÍTICO] NO HAY DATOS REALES DISPONIBLES PARA {asset}")
    print(f"       - WebSocket cache: Vacío")
    print(f"       - API externa: No disponible")
    print(f"       ⚠️  FALLANDO A DATOS SIMULADOS (ESTO ES UN ERROR)")
""")

print("\n✅ RECOMENDACIÓN INMEDIATA:")
print("""
EN LOGS ACTUAL VES:
   "ℹ️  [DEBUG-WS] Activos en cache: []"
   
SIGNIFICA:
   WebSocket está conectado pero cache está VACÍO
   
CAUSAS POSIBLES:
   1. Tipos de frames no se procesan correctamente
   2. Nombres de activos no coinciden (ej: "USD/PHP" vs "USD_PHP")
   3. Cache se limpia demasiado rápido
   4. WebSocket interceptor no está inicializado

PARA DEBUGGEAR:
   Agregar en data_interceptor.py:
   
   def process_frame(self, frame_data):
       print(f"[WS-FRAME] Procesando: {type(frame_data)}")
       # ... resto del código
       
   Luego revisar logs y ver QUÉ frames se reciben
""")

print("\n" + "=" * 80)
print("RESUMEN DE CAMBIOS NECESARIOS:")
print("=" * 80)
print("""
1. ✅ ACTIVADO: check_and_activate_strict_mode() en main.py
   └─ Mejora precisión cuando WR > 58%

2. ⏳ PENDIENTE: Mejorar búsqueda de datos en WebSocket cache
   └─ Agregar más variantes de nombres de activos
   └─ Forzar API externa antes de simular

3. ⏳ PENDIENTE: Agregar logs de debug para WebSocket
   └─ Ver qué tipos de frames se procesan
   └─ Verificar coincidencia de nombres de activos

4. ⏳ PENDIENTE: Verificar inicialización de WebSocket Interceptor
   └─ ¿Se inicia correctamente?
   └─ ¿Se conecta al broker?
""")

print("\n🎯 ACCIÓN INMEDIATA PARA EL USUARIO:")
print("""
1. Reinicia el bot:
   - Presiona Ctrl+C en terminal
   - Espera 2 segundos
   - Ejecuta: python main.py
   
2. Envía logs nuevos mostrando:
   - Las primeras 100 líneas
   - El momento cuando se genera una señal
   - El momento cuando evalúa resultado
   
3. Específicamente busca:
   - ¿Aparece: "USANDO DATOS SIMULADOS"?
   - ¿Aparece: "[WS-REAL] Datos WebSocket"? (debería)
   - ¿Aparece: "[WS] Recibidos XXXXX frames"? (sí)
   - ¿Aparece: "Activos en cache: []"? (problema)

Entonces sabremos EXACTAMENTE dónde está el problema.
""")

print("=" * 80 + "\n")