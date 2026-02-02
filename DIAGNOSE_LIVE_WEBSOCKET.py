#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Monitor en TIEMPO REAL del WebSocket directamente
Captura y muestra EXACTAMENTE qué datos está recibiendo Quotex
"""

import sys
import os
import json
import logging
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

print("=" * 90)
print("🔴 MONITOR EN TIEMPO REAL DEL WEBSOCKET")
print("=" * 90)
print("\nEste script ejecutará el bot y mostrará EXACTAMENTE qué datos WebSocket llegan\n")

# Import broker_capture
try:
    from broker_capture import BrokerCapture
    print("✅ BrokerCapture importado")
except Exception as e:
    print(f"❌ Error importando BrokerCapture: {e}")
    sys.exit(1)

# Load config
try:
    with open("config.json") as f:
        config = json.load(f)
    print(f"✅ Config cargado: {len(config['assets'])} activos\n")
except Exception as e:
    print(f"❌ Error cargando config: {e}")
    sys.exit(1)

# Patch the WebSocketInterceptor to add verbose logging
from data_interceptor import WebSocketInterceptor

# Store original method
original_process_socket = WebSocketInterceptor._process_socket_io_message
original_process_asset = WebSocketInterceptor._process_asset_name_event

message_log = []

def patched_process_socket(self, data):
    """Log every message received"""
    if isinstance(data, list) and len(data) > 0:
        event_type = data[0]
        payload = data[1] if len(data) > 1 else None
        
        # Log asset name events (OTC events)
        if isinstance(event_type, str) and ('_otc' in event_type.lower() or 'USD' in event_type):
            entry = {
                'timestamp': datetime.now().isoformat(),
                'type': 'SOCKET_MESSAGE',
                'event': event_type,
                'data_len': len(data),
                'full_data': str(data)[:200]
            }
            message_log.append(entry)
            print(f"\n📨 [SOCKET MESSAGE] Event: {repr(event_type)}")
            print(f"   Full data: {data}")
            print(f"   Length: {len(data)}")
            for i, item in enumerate(data):
                print(f"   [{i}] type={type(item).__name__:6} value={repr(item)[:60]}")
    
    return original_process_socket(self, data)

def patched_process_asset(self, event_type, payload_data):
    """Log every asset name event"""
    entry = {
        'timestamp': datetime.now().isoformat(),
        'type': 'ASSET_EVENT',
        'asset': event_type,
        'payload_type': type(payload_data).__name__,
        'payload': repr(payload_data)[:100]
    }
    message_log.append(entry)
    
    normalized = WebSocketInterceptor.normalize_asset_name(event_type)
    print(f"\n🎯 [ASSET EVENT] {repr(event_type)} → {repr(normalized)}")
    print(f"   Payload type: {type(payload_data).__name__}")
    print(f"   Payload value: {repr(payload_data)}")
    
    return original_process_asset(self, event_type, payload_data)

# Apply patches
WebSocketInterceptor._process_socket_io_message = patched_process_socket
WebSocketInterceptor._process_asset_name_event = patched_process_asset

print("=" * 90)
print("🚀 Iniciando bot con monitoring...")
print("=" * 90)

import asyncio

async def main():
    """Run the broker capture and monitor WebSocket"""
    broker = BrokerCapture()
    
    try:
        # Start broker (this will connect to Chrome on port 9222)
        logger.info("\n▶️ Starting BrokerCapture...")
        await broker.start()
        
        logger.info("\n✅ BrokerCapture started")
        logger.info("🔍 Monitoriendo WebSocket...")
        logger.info("   Espera 10-15 segundos para que los datos comiencen a llegar\n")
        
        # Wait for data to arrive
        for i in range(15):
            await asyncio.sleep(1)
            
            # Show stats every 3 seconds
            if (i + 1) % 3 == 0:
                ws_listener = broker.market_data_service.ws_listener if broker.market_data_service else None
                if ws_listener:
                    cache_size = len(ws_listener.candles_cache)
                    quotes_size = len(ws_listener.quotes_cache)
                    message_count = ws_listener.message_count
                    print(f"\n📊 [{i+1}s] WebSocket Status:")
                    print(f"   • Mensajes recibidos: {message_count}")
                    print(f"   • Activos en candles_cache: {cache_size}")
                    print(f"   • Precios en quotes_cache: {quotes_size}")
                    
                    if cache_size > 0:
                        print(f"\n   ✅ DATOS LLEGANDO A CACHE:")
                        for asset, candles in list(ws_listener.candles_cache.items())[:3]:
                            print(f"      • {asset}: {len(candles)} velas")
        
        print("\n" + "=" * 90)
        print("📊 RESUMEN DE MONITOREO")
        print("=" * 90)
        
        ws_listener = broker.market_data_service.ws_listener if broker.market_data_service else None
        if ws_listener:
            print(f"\nTotal mensajes WebSocket: {ws_listener.message_count}")
            print(f"Total eventos registrados en log: {len(message_log)}")
            print(f"Activos en candles_cache: {len(ws_listener.candles_cache)}")
            
            if ws_listener.candles_cache:
                print(f"\n✅ ÉXITO: Datos están llegando a candles_cache:")
                for asset, candles in ws_listener.candles_cache.items():
                    latest_price = candles[-1]['close'] if candles else 'N/A'
                    print(f"   • {asset}: {len(candles)} velas (último: {latest_price})")
            else:
                print(f"\n❌ PROBLEMA: candles_cache está VACÍO")
                print(f"   Esto significa que los datos no se están guardando correctamente")
        
        print(f"\n" + "=" * 90)
        print("📝 REGISTRO DE EVENTOS:")
        print("=" * 90)
        
        if message_log:
            # Show first 20 events
            for i, entry in enumerate(message_log[:20]):
                print(f"\n[{i+1}] {entry['timestamp']}")
                print(f"    Type: {entry['type']}")
                for k, v in entry.items():
                    if k not in ['timestamp', 'type']:
                        print(f"    {k}: {v}")
        else:
            print("⚠️  Sin eventos capturados. Verifica que:")
            print("   1. Chrome esté corriendo con --remote-debugging-port=9222")
            print("   2. Quotex esté abierto en el navegador")
            print("   3. El navegador tenga datos de precios visibles")
        
    except KeyboardInterrupt:
        print("\n\n⏹️  Interrumpido por usuario")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
    finally:
        try:
            await broker.stop()
        except:
            pass

# Run
if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\nAbortado")
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()