#!/usr/bin/env python3
"""
Complete WebSocket diagnostic to understand why real data isn't being captured
"""

import asyncio
import sys
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

sys.path.insert(0, 'c:\\Users\\usuario\\Documents\\2')

from broker_capture import BrokerCapture
from data_interceptor import WebSocketInterceptor
from market_data_service import MarketDataService
import time

async def diagnose():
    """Run complete diagnostic"""
    
    logger.info("\n" + "="*80)
    logger.info("[DIAGNÓSTICO] Iniciando diagnóstico completo de WebSocket")
    logger.info("="*80 + "\n")
    
    # Step 1: Connect to Chrome
    logger.info("[1] Conectando a Chrome en puerto 9222...")
    try:
        broker = BrokerCapture(broker='quotex')
        await broker._start_async(headless=False)
        logger.info("[OK] Conectado a Chrome\n")
    except Exception as e:
        logger.error(f"[ERROR] No se pudo conectar: {e}\n")
        return
    
    # Step 2: Check page
    logger.info("[2] Verificando página...")
    if not broker.page:
        logger.error("[ERROR] No hay página conectada\n")
        return
    logger.info(f"[OK] Página: {await broker.page.title()}\n")
    
    # Step 3: Initialize market data service
    logger.info("[3] Inicializando servicio de datos de mercado...")
    try:
        await broker.market_data_service.initialize(broker.page)
        logger.info("[OK] Servicio de datos inicializado\n")
    except Exception as e:
        logger.error(f"[ERROR] Fallo al inicializar: {e}\n")
        return
    
    # Step 4: Get WebSocket listener
    ws_listener = broker.market_data_service.ws_listener
    logger.info(f"[4] WebSocket listener creado")
    logger.info(f"    - Mensajes recibidos: {ws_listener.message_count}")
    logger.info(f"    - Assets en cache: {list(ws_listener.quotes_cache.keys())}")
    logger.info(f"    - Tipos de frame: {ws_listener.frame_types}\n")
    
    # Step 5: Navigate to NZD/CAD and capture for 10 seconds
    logger.info("[5] Navegando a NZD/CAD (OTC)...")
    try:
        await broker.navigate_to_asset("NZD/CAD (OTC)")
        logger.info("[OK] Navegando...esperando WebSocket...\n")
    except Exception as e:
        logger.warning(f"[WARN] Error navegando: {e}\n")
    
    # Wait 10 seconds for WebSocket data
    logger.info("[6] Capturando datos WebSocket por 10 segundos...")
    for i in range(10):
        await asyncio.sleep(1)
        logger.info(f"    [{i+1}/10] Mensajes: {ws_listener.message_count} | "
                   f"Assets: {list(ws_listener.quotes_cache.keys())} | "
                   f"Prices: {dict(list(ws_listener.quotes_cache.items())[:3])}")
    
    # Step 7: Final report
    logger.info("\n" + "="*80)
    logger.info("[DIAGNÓSTICO FINAL]")
    logger.info("="*80)
    logger.info(f"\n📊 ESTADÍSTICAS GLOBALES:")
    logger.info(f"   • Mensajes WebSocket recibidos: {ws_listener.message_count}")
    logger.info(f"   • Tipos de frame encontrados: {ws_listener.frame_types}")
    logger.info(f"\n💾 CACHE DE DATOS:")
    logger.info(f"   • Assets en quotes_cache: {len(ws_listener.quotes_cache)}")
    for asset, price in list(ws_listener.quotes_cache.items())[:5]:
        logger.info(f"     - {asset}: {price}")
    
    logger.info(f"\n   • Assets en candles_cache: {len(ws_listener.candles_cache)}")
    for asset, candles in list(ws_listener.candles_cache.items())[:3]:
        logger.info(f"     - {asset}: {len(candles)} candles")
    
    logger.info(f"\n   • Assets en payouts_cache: {len(ws_listener.payouts_cache)}")
    for asset, payout in list(ws_listener.payouts_cache.items())[:5]:
        logger.info(f"     - {asset}: {payout}%")
    
    # Step 8: Try to get data through market data service
    logger.info(f"\n🔍 INTENTANDO OBTENER DATOS A TRAVÉS DE MARKET DATA SERVICE:")
    test_assets = ["NZD/CAD (OTC)", "NZDCAD_otc", "nzd/cad_otc"]
    for test_asset in test_assets:
        df = broker.market_data_service.get_candles(test_asset, 1)
        price = broker.market_data_service.get_price(test_asset)
        payout = broker.market_data_service.get_payout(test_asset)
        logger.info(f"   • {test_asset}:")
        logger.info(f"     - Candles: {'✅' if df is not None else '❌'} ({len(df) if df is not None else 0} filas)")
        logger.info(f"     - Price: {'✅' if price else '❌'} ({price})")
        logger.info(f"     - Payout: {'✅' if payout else '❌'} ({payout}%)")
    
    logger.info("\n" + "="*80)
    logger.info("[FIN DIAGNÓSTICO]")
    logger.info("="*80 + "\n")

if __name__ == "__main__":
    asyncio.run(diagnose())