#!/usr/bin/env python3
"""
Decode actual Quotex WebSocket frame format
"""

import asyncio
from playwright.async_api import async_playwright
import json
import base64

async def decode_frames():
    """Decode Quotex WebSocket frames to understand format"""
    print("\n" + "="*80)
    print("🔍 DECODIFICADOR DE FRAMES QUOTEX")
    print("="*80 + "\n")
    
    async with async_playwright() as p:
        try:
            browser = await p.chromium.connect_over_cdp('http://localhost:9222')
            context = browser.contexts[0]
            page = context.pages[0]
            
            print(f"📄 {await page.title()}\n")
            
            frame_samples = []
            
            def track_websocket(ws):
                """Track WebSocket frames"""
                def on_frame_received(payload):
                    if len(frame_samples) < 20:  # Recolectar solo primeros 20
                        try:
                            # Obtener diferentes representaciones
                            text_repr = payload.decode('utf-8', errors='ignore')[:200]
                            hex_start = payload[:20].hex()
                            
                            frame_samples.append({
                                'text': text_repr,
                                'hex': hex_start,
                                'len': len(payload),
                                'raw': payload
                            })
                            
                            print(f"[Frame {len(frame_samples)}]")
                            print(f"  Texto: {text_repr}")
                            print(f"  Hex: {hex_start}")
                            print(f"  Tamaño: {len(payload)} bytes\n")
                        except Exception as e:
                            print(f"  Error: {e}\n")
                
                ws.on('framereceived', on_frame_received)
            
            page.on('websocket', track_websocket)
            print("⏳ Recolectando frames...\n")
            
            # Esperar a que se recolecten frames
            for _ in range(5):
                await asyncio.sleep(1)
                if len(frame_samples) >= 20:
                    break
            
            print("\n" + "="*80)
            print("📊 ANÁLISIS DE FRAMES")
            print("="*80 + "\n")
            
            # Analizar patrones
            print("🔍 Prefijos únicos:")
            prefixes = {}
            for frame in frame_samples:
                # Obtener primeros 2 caracteres
                try:
                    first_chars = frame['text'][:2]
                    if first_chars not in prefixes:
                        prefixes[first_chars] = 0
                    prefixes[first_chars] += 1
                except:
                    pass
            
            for prefix, count in prefixes.items():
                print(f"   '{prefix}': {count} frames")
            
            # Analizar si contiene datos legibles
            print("\n🔍 Contenido de frames:")
            for i, frame in enumerate(frame_samples[:3], 1):
                print(f"\nFrame {i}:")
                
                # Intentar diferentes decodificaciones
                raw = frame['raw']
                
                # 1. UTF-8 directo
                try:
                    utf8 = raw.decode('utf-8', errors='strict')
                    if utf8.startswith('['):
                        print(f"  ✓ JSON Array: {utf8[:100]}...")
                        try:
                            arr = json.loads(utf8)
                            print(f"    Array length: {len(arr)}")
                            if len(arr) > 0:
                                print(f"    First element: {str(arr[0])[:100]}...")
                        except:
                            pass
                except:
                    pass
                
                # 2. Base64 decodificado
                try:
                    b64_decoded = base64.b64decode(raw)
                    utf8 = b64_decoded.decode('utf-8', errors='strict')
                    print(f"  ✓ Base64 decoded: {utf8[:100]}...")
                except:
                    pass
                
                # 3. Hex análisis
                hex_str = raw[:30].hex()
                print(f"  Hex: {hex_str}")
            
            print("\n" + "="*80)
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(decode_frames())