#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FIX: Determinar POR QUÉ los precios no llegan a candles_cache

Análisis:
1. WebSocket está recibiendo eventos OTC
2. Pero NO hay precios en candles_cache
3. Esto significa que los datos se están rechazando en _process_asset_name_event

Hipótesis:
Los datos que llegan son [asset, UNIX_TIMESTAMP, no price],
NO son [asset, timestamp, price, flag]

Solución:
- Los precios REALES de Quotex llegan en OTROS eventos
- Necesitamos detectarlos e procesarlos correctamente
"""

import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 90)
print("🔧 ANÁLISIS DE CAPTURA DE PRECIOS WEBSOCKET")
print("=" * 90)

# Load current data_interceptor
from data_interceptor import WebSocketInterceptor

print("\n[PASO 1] Analizando la lógica actual de _process_asset_name_event...")
print("\nLógica actual:")
print("  ✓ Si recibe float > 1 billion → RECHAZA (UNIX timestamp)")
print("  ✓ Si recibe int 0-255 → RECHAZA (direction flag)")
print("  ✓ En otro caso → ACEPTA como precio")
print("\n❌ PROBLEMA:")
print("  Los eventos OTC llegan como ['NZDCAD_otc', 1761441013.367]")
print("  El 1761441013.367 es un UNIX timestamp, se RECHAZA correctamente")
print("  Pero... ¿Dónde están los PRECIOS REALES?")

print("\n" + "=" * 90)
print("[PASO 2] Buscando dónde están los precios reales...")
print("=" * 90)

print("\n📍 Ubicaciones donde podrían estar los precios:")
print("  1. Eventos 'quotes/stream' (NO OTC)")
print("  2. Eventos 'option.quotes'")
print("  3. Eventos 'quote' individual")
print("  4. Eventos OHLC en tiempo real")
print("  5. DOM del navegador")

print("\n" + "=" * 90)
print("[PASO 3] Hipótesis: El WebSocket envía 2 eventos")
print("=" * 90)

print("""
EVENTO 1: ['NZDCAD_otc', timestamp] ← Llegando ahora (rechazado correctamente)
          └─ Esto es una NOTIFICACIÓN que el precio de NZDCAD_otc cambió
          
EVENTO 2: ['quotes/stream', {assets data}] ← DEBERÍA estar llegando
          └─ Esto DEBERÍA contener el precio real
          
El problema: El EVENTO 2 NO se está procesando correctamente, o
             NO está llegando en el formato esperado
""")

print("\n" + "=" * 90)
print("[PASO 4] Solución: Mejorar _process_asset_name_event")
print("=" * 90)

print("""
CAMBIO PROPUESTO:

En lugar de rechazar silencios los timestamps,
deberíamos interpretarlos como "AVISO: El precio de este activo cambió"
y luego BUSCAR el precio en otro lugar:

  1. Buscar en quotes_cache (actualizado por otros eventos)
  2. Buscar en el último candle
  3. ESPERAR el evento 'quotes/stream' que traiga el precio real

MEJOR AÚN:
El timestamp podría ser una PISTA de QUÉ CANDLE cambió.
Podríamos usar ese timestamp para buscar el candle en el DOM si es necesario.
""")

print("\n" + "=" * 90)
print("[PASO 5] Verificar: ¿Está quotes_cache siendo llenado?")
print("=" * 90)

print("""
Si quotes_cache tiene precios, entonces:
  1. Los precios SÍ están siendo capturados
  2. Solo hay que USARLOS correctamente en broker_capture
  3. El problema sería en get_price_for_analysis()

Si quotes_cache está VACÍO, entonces:
  1. Los precios NO están siendo capturados en absoluto
  2. Hay que ADICIONAR manejo de nuevos eventos WebSocket
  3. O extraer precios del DOM
""")

print("\n" + "=" * 90)
print("[PASO 6] ACCIÓN INMEDIATA: Mejorar _process_asset_name_event")
print("=" * 90)

print("""
CAMBIO RECOMENDADO en data_interceptor.py, función _process_asset_name_event:

En lugar de solo rechazar timestamps, cuando recibamos un timestamp:
  1. Reconocer que es una notificación de cambio de precio
  2. INTENTAR obtener el precio de quotes_cache para ese activo
  3. Si existe en quotes_cache, CREAR un candle con ese precio
  4. Si no existe en quotes_cache, ESPERAR el próximo evento

CÓDIGO:
```python
if isinstance(payload_data, (int, float)):
    num_value = float(payload_data)
    
    # CASO NUEVO: Si es un timestamp Unix (> 1 billion)
    # Significa que el precio para este asset cambió
    # Intentar obtener el precio de quotes_cache
    if num_value > 1000000000:
        # Esto es un timestamp, pero es una señal de "precio actualizado"
        normalized_asset = WebSocketInterceptor.normalize_asset_name(event_type)
        if normalized_asset in self.quotes_cache:
            # TENEMOS el precio en cache!
            price_value = self.quotes_cache[normalized_asset]
            logger.info(f"   ✅ [PRICE-FROM-CACHE] {normalized_asset}: {price_value} (from timestamp signal)")
            # Guardar el candle
            ...
        else:
            # No tenemos el precio aún
            logger.debug(f"   ⏳ [AWAIT-PRICE] {normalized_asset}: timestamp received, awaiting quotes_cache")
            return
```

""")

print("\n" + "=" * 90)
print("[CONCLUSIÓN]")
print("=" * 90)

print("""
El VERDADERO PROBLEMA es que:

1. ✅ WebSocket detecta cambios: ['NZDCAD_otc', timestamp]
2. ❌ Pero NO captura el PRECIO en ese evento
3. ❌ quotes_cache probablemente ESTÁ VACÍO también

SOLUCIÓN A 2 PASOS:

PASO 1: Verificar si quotes_cache tiene datos
  - Si SÍ: usar quotes_cache en _process_asset_name_event cuando recibamos timestamps
  - Si NO: problema en otro evento WebSocket

PASO 2: Si quotes_cache está vacío
  - Buscar qué evento SÍ trae prices (puede ser 'quotes/stream')
  - Asegurar que ese evento se está procesando
  - O, como último recurso, extraer precios del DOM

ACCIÓN SIGUIENTE:
  Ejecutar diagnostic que muestre:
  - Contenido de quotes_cache en tiempo real
  - Cada evento WebSocket que se reciba
  - Dónde se está guardando cada dato
""")

print("\n" + "=" * 90)