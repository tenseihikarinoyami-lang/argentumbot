#!/usr/bin/env python3
"""
Live diagnostic for real data capture from WebSocket
Monitors in real-time if prices are being correctly extracted
"""

import sys
sys.path.insert(0, 'c:\\Users\\usuario\\Documents\\2')

import asyncio
import time
from datetime import datetime
from data_interceptor import WebSocketInterceptor
from broker_capture import BrokerCapture
from logger_config import setup_logger

logger = setup_logger(__name__)

class RealDataDiagnostic:
    def __init__(self):
        self.ws_interceptor = WebSocketInterceptor()
        self.start_time = time.time()
        
    async def run_diagnostic(self, duration_seconds=30):
        """Run live diagnostic monitoring"""
        
        logger.info("\n" + "="*80)
        logger.info("[DIAGNOSTIC] Iniciando diagnóstico de captura de datos REALES")
        logger.info("="*80)
        
        # Try to connect to browser
        logger.info("\n[STEP 1] Intentando conectar al navegador en puerto 9222...")
        
        broker = BrokerCapture(broker='quotex', use_existing=True)
        
        try:
            # Start browser
            await asyncio.wait_for(
                asyncio.create_task(self._connect_and_monitor(broker, duration_seconds)),
                timeout=duration_seconds + 10
            )
        except asyncio.TimeoutError:
            logger.error("[ERROR] Timeout esperando datos")
        except Exception as e:
            logger.error(f"[ERROR] {e}")
        finally:
            if broker.browser:
                await broker.browser.close()
    
    async def _connect_and_monitor(self, broker, duration):
        """Connect and monitor data"""
        try:
            # Start browser
            logger.info("[STEP 2] Iniciando navegador...")
            await broker._async_start_browser(headless=False)
            
            if not broker.page:
                logger.error("[ERROR] No se pudo obtener página del navegador")
                return
            
            # Setup WebSocket listener
            logger.info("[STEP 3] Configurando escuchador WebSocket...")
            await self.ws_interceptor.setup_websocket_listener(broker.page)
            
            # Wait for data
            logger.info(f"[STEP 4] Esperando datos por {duration} segundos...")
            logger.info("Monitoreando cache de WebSocket en tiempo real...\n")
            
            elapsed = 0
            check_interval = 2
            
            while elapsed < duration:
                await asyncio.sleep(check_interval)
                elapsed += check_interval
                
                logger.info(f"\n[CHECK @ {elapsed}s]")
                logger.info(f"   Frames recibidos: {self.ws_interceptor.message_count}")
                logger.info(f"   Tipos de frame: {self.ws_interceptor.frame_types}")
                
                if self.ws_interceptor.candles_cache:
                    logger.info(f"   ✅ Activos con datos:")
                    for asset, candles in self.ws_interceptor.candles_cache.items():
                        logger.info(f"      • {asset}: {len(candles)} candles")
                        if candles:
                            latest = candles[-1]
                            logger.info(f"         - Precio: {latest.get('close', '?')}")
                            logger.info(f"         - Tiempo: {latest.get('time', '?')}")
                else:
                    logger.info(f"   ❌ Sin datos en cache todavía")
                
                # Check quotes cache
                if self.ws_interceptor.quotes_cache:
                    logger.info(f"   ✅ Quotes en cache:")
                    for asset, price in self.ws_interceptor.quotes_cache.items():
                        logger.info(f"      • {asset}: {price}")
                
                # Specific check for NZD/CAD (OTC)
                if 'NZD/CAD (OTC)' in self.ws_interceptor.candles_cache:
                    logger.info(f"\n   🎯 OBJETIVO ENCONTRADO: NZD/CAD (OTC)")
                    logger.info(f"       ✅ Datos REALES siendo capturados correctamente!")
                    break
        
        except Exception as e:
            logger.error(f"[ERROR] {e}")
            import traceback
            traceback.print_exc()

async def main():
    """Main entry point"""
    diagnostic = RealDataDiagnostic()
    await diagnostic.run_diagnostic(duration_seconds=30)

if __name__ == "__main__":
    asyncio.run(main())