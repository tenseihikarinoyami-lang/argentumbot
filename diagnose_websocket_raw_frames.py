#!/usr/bin/env python
"""
🔍 DIAGNÓSTICO RAW WebSocket Frames - Captura exacta de lo que Quotex envía
Conecta a Chrome puerto 9222 y captura frames RAW sin procesar
"""

import asyncio
import json
import base64
from playwright.async_api import async_playwright
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class WebSocketRawCapture:
    def __init__(self):
        self.frames = []
        self.frame_count = 0
        self.start_time = None
        
    async def run(self):
        async with async_playwright() as p:
            # Conectar a Chrome existente en puerto 9222
            browser = await p.chromium.connect_over_cdp("http://localhost:9222")
            context = browser.contexts[0]
            page = context.pages[0]
            
            logger.info("✅ Conectado a Chrome. Navegando a Quotex...")
            await page.goto("https://qxbroker.com/es/demo-trade", timeout=60000)
            
            # Esperar a que la página cargue
            await asyncio.sleep(3)
            
            # Interceptar WebSocket frames
            async def on_ws_message(ws):
                pass
            
            async def on_page_message(payload_type, **kwargs):
                pass
            
            # Usar CDP para capturar Network.webSocketFrameReceived
            client = await page.context.new_cdp_session(page)
            
            await client.send("Network.enable")
            
            def on_frame(**kwargs):
                self.frame_count += 1
                
                if self.frame_count == 1:
                    self.start_time = kwargs.get('timestamp', 0)
                
                # Frame data
                frame_data = kwargs.get('webSocketFrame', {})
                payload_data = frame_data.get('payloadData', '')
                
                # Mostrar en diferentes formatos
                is_binary = frame_data.get('binaryData', False) if 'binaryData' in frame_data else False
                mask_bit = frame_data.get('mask', False) if 'mask' in frame_data else False
                
                frame_info = {
                    'count': self.frame_count,
                    'payload_length': len(payload_data),
                    'payload_hex': payload_data[:200].encode().hex() if payload_data else '',
                    'payload_text': payload_data[:200] if payload_data else '',
                }
                
                # Si es binario o tiene \x04, intentar mostrar parseable
                if payload_data.startswith('42'):
                    frame_info['type'] = 'Socket.io Message (42)'
                    after_42 = payload_data[2:]
                    frame_info['after_42'] = after_42[:200]
                    
                    # Intentar parsear JSON
                    try:
                        parsed = json.loads(after_42)
                        frame_info['parsed_json'] = str(parsed)[:200]
                    except:
                        pass
                
                elif payload_data.startswith('43'):
                    frame_info['type'] = 'Socket.io Binary (43)'
                    frame_info['after_43'] = payload_data[2:20]
                
                elif payload_data.startswith('2'):
                    frame_info['type'] = 'Ping (2)'
                
                elif payload_data.startswith('[') or payload_data.startswith('{'):
                    frame_info['type'] = 'Direct JSON'
                    try:
                        parsed = json.loads(payload_data)
                        frame_info['parsed_json'] = str(parsed)[:200]
                    except:
                        pass
                
                self.frames.append(frame_info)
                
                # Mostrar cada frame importante
                logger.info(f"[FRAME {self.frame_count}] {frame_info['type'] if 'type' in frame_info else 'Unknown'}")
                logger.info(f"  Payload: {frame_info['payload_text'][:150]}")
                if 'parsed_json' in frame_info:
                    logger.info(f"  Parsed: {frame_info['parsed_json']}")
                
                # Si es asset name con precio, marcar
                if 'parsed_json' in frame_info:
                    parsed_str = frame_info['parsed_json']
                    if 'NZDCAD' in parsed_str or 'otc' in parsed_str.lower():
                        logger.warning(f"  🎯 ASSET DETECTED: {frame_info['parsed_json'][:100]}")
            
            # Configurar listener
            client.on("Network.webSocketFrameReceived", on_frame)
            
            logger.info("⏳ Esperando 60 segundos para capturar frames...")
            await asyncio.sleep(60)
            
            # Resumen
            logger.info(f"\n{'='*80}")
            logger.info(f"📊 RESUMEN: {self.frame_count} frames capturados")
            logger.info(f"{'='*80}\n")
            
            # Agrupar por tipo
            types = {}
            for f in self.frames:
                t = f.get('type', 'Unknown')
                types[t] = types.get(t, 0) + 1
            
            logger.info("📈 Distribución por tipo:")
            for t, count in sorted(types.items(), key=lambda x: -x[1]):
                logger.info(f"  {t}: {count}")
            
            # Mostrar algunos frames de activos OTC
            logger.info("\n🎯 Frames con assets OTC:")
            otc_frames = [f for f in self.frames if 'otc' in f.get('payload_text', '').lower()]
            for f in otc_frames[:10]:  # Mostrar primeros 10
                logger.info(f"  Frame {f['count']}: {f['payload_text'][:100]}")
            
            await client.detach()
            await browser.close()

if __name__ == "__main__":
    capture = WebSocketRawCapture()
    asyncio.run(capture.run())