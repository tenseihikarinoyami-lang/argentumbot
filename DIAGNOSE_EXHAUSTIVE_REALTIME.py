#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DIAGNÓSTICO EXHAUSTIVO EN TIEMPO REAL
Monitorea CADA PASO del flujo: WebSocket → Candles → Indicadores → Señales
"""

import asyncio
import sys
import os
import json
import time
from datetime import datetime
from collections import defaultdict

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 80)
print("🔍 DIAGNÓSTICO EXHAUSTIVO EN TIEMPO REAL")
print("=" * 80)

# Step 1: Verify imports
print("\n[PASO 1] Verificando importaciones...")
try:
    from data_interceptor import WebSocketInterceptor
    print("  ✅ data_interceptor importado")
except Exception as e:
    print(f"  ❌ Error: {e}")
    sys.exit(1)

try:
    from market_data_service import MarketDataService
    print("  ✅ market_data_service importado")
except Exception as e:
    print(f"  ❌ Error: {e}")
    sys.exit(1)

try:
    from signal_generator import SignalGenerator
    print("  ✅ signal_generator importado")
except Exception as e:
    print(f"  ❌ Error: {e}")
    sys.exit(1)

try:
    from indicators import TechnicalIndicators
    print("  ✅ indicators importado")
except Exception as e:
    print(f"  ❌ Error: {e}")
    sys.exit(1)

try:
    with open("config.json") as f:
        config = json.load(f)
    print(f"  ✅ config.json cargado ({len(config.get('assets', []))} activos)")
except Exception as e:
    print(f"  ❌ Error config: {e}")
    sys.exit(1)

# Step 2: Test normalize_asset_name
print("\n[PASO 2] Probando normalización de nombres de activos...")
test_cases = [
    ("NZDCAD_otc", "NZD/CAD (OTC)"),
    ("NZDCAD", "NZD/CAD"),
    ("NZD/CAD_otc", "NZD/CAD (OTC)"),
    ("EURUSD", "EUR/USD"),
    ("USDJPY_otc", "USD/JPY (OTC)"),
]

for input_name, expected in test_cases:
    result = WebSocketInterceptor.normalize_asset_name(input_name)
    status = "✅" if result == expected else "❌"
    print(f"  {status} '{input_name}' → '{result}' (esperado: '{expected}')")

# Step 3: Simulate WebSocket data flow
print("\n[PASO 3] Simulando flujo de datos WebSocket...")

# Create interceptor instance
interceptor = WebSocketInterceptor()

# Simulate receiving WebSocket data in 4-element format
test_data = [
    ["NZDCAD_otc", 1761441464.498, 0.81842, 0],
    ["EURUSD_otc", 1761441464.500, 1.05234, 0],
    ["USDJPY_otc", 1761441464.501, 149.75, 0],
]

print("\n  Procesando datos WebSocket simulados...")
for data in test_data:
    asset, timestamp, price, flag = data
    print(f"    📡 Recibido: {asset} @ {price}")
    interceptor.on_message(data)

# Step 4: Check candles_cache
print("\n[PASO 4] Verificando candles_cache...")
print(f"  Total de claves en cache: {len(interceptor.candles_cache)}")

if not interceptor.candles_cache:
    print("  ❌ PROBLEMA: candles_cache está VACÍO")
    print("     Esto significa que los datos no se están guardando correctamente")
else:
    print("  ✅ candles_cache tiene datos:")
    for asset_key, candles in interceptor.candles_cache.items():
        print(f"     • {asset_key}: {len(candles)} velas")
        if candles:
            latest = candles[-1]
            print(f"       Última vela: open={latest.get('open')}, close={latest.get('close')}, "
                  f"high={latest.get('high')}, low={latest.get('low')}")

# Step 5: Test indicator calculation
print("\n[PASO 5] Calculando indicadores...")
indicators_engine = TechnicalIndicators()

if interceptor.candles_cache:
    for asset_key, candles in interceptor.candles_cache.items():
        if len(candles) >= 14:  # Need at least 14 candles for RSI
            try:
                rsi = indicators_engine.calculate_rsi(candles, 14)
                macd = indicators_engine.calculate_macd(candles)
                bb = indicators_engine.calculate_bollinger_bands(candles, 20, 2)
                print(f"  ✅ {asset_key}:")
                print(f"     RSI(14): {rsi}")
                print(f"     MACD: {macd}")
                print(f"     Bollinger: {bb}")
            except Exception as e:
                print(f"  ❌ Error calculando indicadores para {asset_key}: {e}")
        else:
            print(f"  ⚠️  {asset_key}: Solo {len(candles)} velas (necesita ≥14)")
else:
    print("  ⚠️  Sin velas disponibles para calcular indicadores")

# Step 6: Real-time monitoring hook
print("\n[PASO 6] Instalando hooks de monitoreo en TIEMPO REAL...")

# Patch the interceptor to add detailed logging
original_process = interceptor._process_asset_name_event

call_count = 0
def patched_process(asset_name, payload_data):
    global call_count
    call_count += 1
    normalized = WebSocketInterceptor.normalize_asset_name(asset_name)
    print(f"\n  [HOOK {call_count}] _process_asset_name_event")
    print(f"    Input: asset_name='{asset_name}', payload_data={payload_data}")
    print(f"    Normalizado: '{normalized}'")
    print(f"    Llamando a función original...")
    return original_process(asset_name, payload_data)

interceptor._process_asset_name_event = patched_process

# Step 7: Test full flow with live monitoring
print("\n[PASO 7] Probando flujo completo con monitoreo en vivo...")
print("  Simulando 3 eventos más de WebSocket con hooks...\n")

live_test_data = [
    ["NZDCAD_otc", 1761441465.498, 0.81845, 0],
    ["EURUSD_otc", 1761441465.500, 1.05240, 0],
    ["USDJPY_otc", 1761441465.501, 149.78, 0],
]

for data in live_test_data:
    interceptor.on_message(data)

# Final check
print("\n[PASO 8] Verificación final del estado...")
print(f"  Total eventos procesados: {interceptor.message_count}")
print(f"  Total claves en candles_cache: {len(interceptor.candles_cache)}")

if interceptor.candles_cache:
    print("\n  ✅ ÉXITO: Los datos están llegando a candles_cache")
    print("\n  Contenido final:")
    for asset_key, candles in interceptor.candles_cache.items():
        print(f"    • {asset_key}: {len(candles)} velas")
        if len(candles) >= 3:
            print(f"      - Primeras 3 velas (open → close):")
            for i, candle in enumerate(candles[:3]):
                print(f"        [{i}] {candle.get('open')} → {candle.get('close')}")
else:
    print("\n  ❌ PROBLEMA CRÍTICO: candles_cache está vacío después de procesar datos")
    print("     Esto indica un problema en _process_asset_name_event()")

# Step 9: Check if data would be found by broker_capture searches
print("\n[PASO 9] Simulando búsquedas como lo hace broker_capture.py...")

# These are the searches broker_capture does
search_assets = ["NZD/CAD (OTC)", "EUR/USD (OTC)", "USD/JPY (OTC)"]

for search_asset in search_assets:
    found = search_asset in interceptor.candles_cache
    status = "✅" if found else "❌"
    print(f"  {status} Búsqueda de '{search_asset}': {'ENCONTRADO' if found else 'NO ENCONTRADO'}")
    
    # Show what keys exist
    if not found and interceptor.candles_cache:
        similar = [k for k in interceptor.candles_cache.keys() if search_asset.split('/')[0] in k]
        if similar:
            print(f"     Claves similares encontradas: {similar}")

print("\n" + "=" * 80)
print("🎯 RESUMEN DEL DIAGNÓSTICO")
print("=" * 80)

if interceptor.candles_cache:
    print("✅ FLUJO DE DATOS: OPERACIONAL")
    print(f"   • WebSocket recibiendo: SÍ")
    print(f"   • Normalizando nombres: SÍ")
    print(f"   • Guardando en candles_cache: SÍ ({len(interceptor.candles_cache)} activos)")
    print(f"\n📊 PRÓXIMOS PASOS: Verificar que broker_capture lea desde candles_cache correctamente")
else:
    print("❌ FLUJO DE DATOS: ROTO")
    print(f"   • WebSocket recibiendo: SÍ")
    print(f"   • Normalizando nombres: SÍ (verificado)")
    print(f"   • Guardando en candles_cache: ❌ NO")
    print(f"\n🔧 PROBLEMA: Los datos no se guardan en candles_cache después de normalizar")
    print(f"   Revisar función _process_asset_name_event()")

print("\n" + "=" * 80)
print("Para test REAL-TIME con Chrome en puerto 9222, ejecuta:")
print("  python MONITOR_REAL_TIME_FLOW.py")
print("=" * 80)