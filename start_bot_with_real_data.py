#!/usr/bin/env python3
"""
Start trading bot and validate real data capture
This script:
1. Connects to browser on port 9222
2. Initializes WebSocket listener
3. Monitors for REAL data (not simulated)
4. Validates NZD/CAD (OTC) is being captured
"""

import sys
sys.path.insert(0, 'c:\\Users\\usuario\\Documents\\2')

import asyncio
import json
import time
from datetime import datetime
from broker_capture import BrokerCapture
from market_data_service import MarketDataService
from logger_config import setup_logger

logger = setup_logger(__name__)

async def start_bot_with_validation():
    """Start bot and validate real data capture"""
    
    logger.info("\n" + "="*80)
    logger.info("[BOT] INICIANDO BOT CON VALIDACIÓN DE DATOS REALES")
    logger.info("="*80)
    logger.info("[INFO] Navegador esperado en puerto 9222 con NZD/CAD (OTC)")
    logger.info("="*80 + "\n")
    
    broker = None
    
    try:
        # STEP 1: Initialize broker
        logger.info("[STEP 1/4] Inicializando conexión a navegador...")
        broker = BrokerCapture(broker='quotex', use_existing=True)
        
        # STEP 2: Start browser connection
        logger.info("[STEP 2/4] Conectando a navegador en puerto 9222...")
        try:
            await asyncio.wait_for(
                broker._start_async(headless=False),
                timeout=10
            )
            logger.info("[OK] Navegador conectado")
        except asyncio.TimeoutError:
            logger.error("[ERROR] Timeout al conectar al navegador")
            logger.info("[TIP] Asegúrate de que el navegador esté corriendo en puerto 9222")
            logger.info("[TIP] Comando: google-chrome --remote-debugging-port=9222")
            return False
        
        # STEP 3: Setup WebSocket listener
        logger.info("[STEP 3/4] Configurando escuchador WebSocket...")
        if broker.page:
            await broker.market_data_service.ws_listener.setup_websocket_listener(broker.page)
            logger.info("[OK] Escuchador WebSocket configurado")
        else:
            logger.error("[ERROR] No se pudo obtener página")
            return False
        
        # STEP 4: Monitor for real data
        logger.info("[STEP 4/4] Monitoreando datos en tiempo real...")
        logger.info("[INFO] Esperando 15 segundos para que WebSocket reciba datos...\n")
        
        ws_listener = broker.market_data_service.ws_listener
        
        for wait_count in range(15):
            await asyncio.sleep(1)
            
            # Progress indicator
            if (wait_count + 1) % 3 == 0:
                frames = ws_listener.message_count
                logger.info(f"   [{wait_count+1}/15s] Frames recibidos: {frames}")
                
                # Check for NZD/CAD data
                if 'NZD/CAD (OTC)' in ws_listener.candles_cache:
                    candles = ws_listener.candles_cache['NZD/CAD (OTC)']
                    logger.info(f"            ✅ NZD/CAD (OTC): {len(candles)} candles")
                    if candles:
                        latest = candles[-1]
                        logger.info(f"               - Último precio: {latest.get('close', '?')}")
        
        logger.info("\n" + "="*80)
        logger.info("[RESULTS] RESULTADOS FINALES")
        logger.info("="*80)
        
        # Analyze results
        frames_received = ws_listener.message_count
        assets_with_data = len(ws_listener.candles_cache)
        has_nzdcad_data = 'NZD/CAD (OTC)' in ws_listener.candles_cache
        
        logger.info(f"\n✅ Frames recibidos: {frames_received}")
        logger.info(f"✅ Activos con datos: {assets_with_data}")
        logger.info(f"   {list(ws_listener.candles_cache.keys())}")
        
        if has_nzdcad_data:
            candles = ws_listener.candles_cache['NZD/CAD (OTC)']
            logger.info(f"\n✅ NZD/CAD (OTC) ENCONTRADO CON {len(candles)} CANDLES")
            if candles:
                latest = candles[-1]
                logger.info(f"   Precio: {latest.get('close')}")
                logger.info(f"   Tiempo: {datetime.fromtimestamp(latest.get('time'))}")
        else:
            logger.warning(f"\n⚠️  NZD/CAD (OTC) no está en cache aún")
            logger.info(f"   Assets disponibles: {list(ws_listener.candles_cache.keys())}")
        
        # Validate
        logger.info("\n" + "-"*80)
        logger.info("[VALIDACIÓN]")
        logger.info("-"*80)
        
        validation_passed = True
        
        if frames_received == 0:
            logger.error("❌ PROBLEMA: No se recibieron frames WebSocket")
            logger.info("   Posible causa: Navegador no en puerto 9222 o sin conexión")
            validation_passed = False
        else:
            logger.info(f"✅ Se recibieron {frames_received} frames WebSocket")
        
        if assets_with_data == 0:
            logger.error("❌ PROBLEMA: Ningún activo tiene datos en cache")
            logger.info("   Posible causa: Frames se están rechazando (timestamps?)")
            validation_passed = False
        else:
            logger.info(f"✅ {assets_with_data} activo(s) tienen datos en cache")
        
        if has_nzdcad_data:
            logger.info("✅ NZD/CAD (OTC) - DATOS REALES DETECTADOS")
        else:
            logger.warning("⚠️  NZD/CAD (OTC) no tiene datos aún (puede ser normal si ws no está en ese activo)")
        
        logger.info("\n" + "="*80)
        if validation_passed:
            logger.info("✅ VALIDACIÓN COMPLETADA - BOT LISTO PARA OPERAR CON DATOS REALES")
        else:
            logger.info("❌ VALIDACIÓN FALLIDA - Revisar los problemas indicados")
        logger.info("="*80)
        
        # Keep bot running
        if validation_passed:
            logger.info("\n[BOT] Bot continuará monitoreando. Presiona Ctrl+C para salir...")
            try:
                while True:
                    await asyncio.sleep(5)
                    # Periodic status
                    logger.info(f"[BOT] En línea | Frames: {ws_listener.message_count} | Activos: {len(ws_listener.candles_cache)}")
            except KeyboardInterrupt:
                logger.info("\n[BOT] Bot detenido por usuario")
        
        return validation_passed
    
    except Exception as e:
        logger.error(f"[ERROR] {e}")
        import traceback
        traceback.print_exc()
        return False
    
    finally:
        if broker and broker.browser:
            logger.info("[CLEANUP] Cerrando navegador...")
            await broker.browser.close()

async def main():
    """Main entry point"""
    success = await start_bot_with_validation()
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        logger.info("\n[EXIT] Programa interrumpido")
        sys.exit(0)