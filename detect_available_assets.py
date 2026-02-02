#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
🔍 DETECTOR DE ACTIVOS DISPONIBLES
==================================

Script para detectar cuáles activos tienen datos disponibles en el WebSocket.
Ejecutar esto primero para identificar qué activos el bot puede realmente monitorear.
"""

import asyncio
import sys
import time
import logging
from datetime import datetime, timedelta
from typing import Set, Dict, List

# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class AvailableAssetsDetector:
    """Detecta activos disponibles en el WebSocket de Quotex."""
    
    def __init__(self):
        self.available_assets: Set[str] = set()
        self.unavailable_assets: Set[str] = set()
        self.websocket_data: Dict[str, any] = {}
        
    async def detect_assets(self, duration_seconds: int = 30) -> Dict[str, List[str]]:
        """
        Detecta activos disponibles escuchando WebSocket.
        
        Args:
            duration_seconds: Cuántos segundos escuchar
            
        Returns:
            Dict con activos disponibles e indisponibles
        """
        print("\n" + "=" * 80)
        print("🔍 DETECTOR DE ACTIVOS DISPONIBLES")
        print("=" * 80)
        print(f"\nEscuchando por {duration_seconds} segundos para detectar activos disponibles...\n")
        
        try:
            # Conectar a Chrome
            from playwright.async_api import async_playwright
            
            async with async_playwright() as p:
                try:
                    # Intentar conectar a Chrome existente
                    browser = await p.chromium.connect_over_cdp('http://localhost:9222')
                    context = browser.contexts[0]
                    
                    # Encontrar página de Quotex
                    page = None
                    for p in context.pages:
                        if 'quotex' in p.url.lower():
                            page = p
                            break
                    
                    if not page and context.pages:
                        page = context.pages[0]
                    
                    if not page:
                        print("❌ No se encontró página de Quotex")
                        return {'available': [], 'unavailable': []}
                    
                    print(f"✅ Conectado a: {await page.title()}")
                    print(f"   URL: {page.url}\n")
                    
                    # Configurar escucha de WebSocket
                    received_data = []
                    
                    async def handle_frame(frame):
                        try:
                            if frame.is_binary:
                                # Intentar decodificar datos binarios
                                text = frame.binary.decode('utf-8', errors='ignore')
                                received_data.append(text)
                        except:
                            pass
                    
                    # Registrar listener de WebSocket
                    page.on('websocket', lambda ws: ws.on('framesent', handle_frame))
                    
                    # Esperar a que lleguen datos
                    start_time = time.time()
                    while time.time() - start_time < duration_seconds:
                        await asyncio.sleep(0.5)
                        
                        # Mostrar progreso
                        elapsed = int(time.time() - start_time)
                        remaining = duration_seconds - elapsed
                        print(f"\r⏱️  Escuchando... {elapsed}s elapsed ({len(received_data)} eventos) [{remaining}s]", 
                              end='', flush=True)
                    
                    print("\n")
                    
                    # Analizar datos recibidos para extraer activos
                    print("📊 Analizando datos recibidos...")
                    
                    # Intentar extraer nombres de activos de los datos
                    asset_names = self._extract_asset_names(received_data)
                    
                    print(f"\n✅ Activos detectados: {len(asset_names)}")
                    for asset in sorted(asset_names):
                        print(f"   • {asset}")
                    
                    return {
                        'available': sorted(list(asset_names)),
                        'total_events': len(received_data)
                    }
                    
                except Exception as e:
                    print(f"❌ Error: {e}")
                    return {'available': [], 'unavailable': [], 'error': str(e)}
        
        except Exception as e:
            print(f"❌ Error conexión: {e}")
            return {'available': [], 'unavailable': [], 'error': str(e)}
    
    def _extract_asset_names(self, data_list: List[str]) -> Set[str]:
        """Extrae nombres de activos de datos WebSocket."""
        assets = set()
        
        for data in data_list:
            # Buscar patrones comunes de nombres de activos
            patterns = [
                r'([A-Z]{3}[A-Z]{3}_otc)',  # EURUSD_otc
                r'([A-Z]{3}_otc)',           # BTC_otc
                r'([A-Z]{3}[A-Z]{3})',       # EURUSD
            ]
            
            import re
            for pattern in patterns:
                matches = re.findall(pattern, data)
                for match in matches:
                    if match:
                        assets.add(match)
        
        return assets

async def main():
    """Función principal."""
    detector = AvailableAssetsDetector()
    result = await detector.detect_assets(duration_seconds=30)
    
    print("\n" + "=" * 80)
    print("RESULTADO")
    print("=" * 80)
    print(f"\n📍 Activos encontrados: {result.get('total_events', 0)} eventos")
    print(f"✅ {len(result.get('available', []))} activos disponibles:")
    
    for asset in result.get('available', []):
        print(f"   • {asset}")
    
    if result.get('error'):
        print(f"\n⚠️  Error: {result['error']}")
    
    print("\n" + "=" * 80)
    print("PRÓXIMOS PASOS:")
    print("=" * 80)
    print("\n1. Copia los activos disponibles arriba")
    print("2. Actualiza config.json con solo esos activos")
    print("3. Reinicia el bot\n")

if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n🛑 Cancelado por usuario")
        sys.exit(0)
    except Exception as e:
        logger.error(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)