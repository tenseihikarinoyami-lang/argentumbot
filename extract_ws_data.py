#!/usr/bin/env python3
"""
Extract real WebSocket data from Quotex
More robust version with better error handling
"""

import asyncio
from playwright.async_api import async_playwright
import json
import time

async def extract_data():
    """Extract WebSocket data"""
    print("\n" + "="*80)
    print("🔍 EXTRACTOR DE DATOS WEBSOCKET QUOTEX")
    print("="*80 + "\n")
    
    async with async_playwright() as p:
        try:
            browser = await p.chromium.connect_over_cdp('http://localhost:9222')
            context = browser.contexts[0]
            
            # Buscar página Quotex
            target_page = None
            for page in context.pages:
                title = (await page.title()).lower()
                url = page.url.lower()
                print(f"📄 Página encontrada: {await page.title()} ({url[:50]}...)")
                
                if 'quotex' in url or 'qxbroker' in url or 'trading' in title:
                    target_page = page
                    print(f"   ✅ Seleccionada como objetivo\n")
                    break
            
            if not target_page:
                print("❌ No se encontró página Quotex")
                if context.pages:
                    target_page = context.pages[0]
                    print(f"   Usando primera página: {await target_page.title()}\n")
                else:
                    return
            
            # Setup WebSocket tracking
            frames_captured = []
            
            def on_websocket(ws):
                """Track WebSocket connection"""
                print(f"📡 WebSocket conectado: {ws.url[:80]}...\n")
                
                def on_frame(payload):
                    """Capture frame data"""
                    if len(frames_captured) < 30:
                        try:
                            # Decodificar
                            text = payload.decode('utf-8', errors='ignore')
                            hex_rep = payload[:10].hex()
                            
                            frames_captured.append({
                                'text': text,
                                'hex': hex_rep,
                                'full': payload
                            })
                            
                            # Mostrar con número de frame
                            frame_num = len(frames_captured)
                            first_100 = text[:100].replace('\n', '\\n')
                            print(f"[Frame #{frame_num}] {first_100}...")
                            
                        except Exception as e:
                            pass
                
                ws.on('framereceived', on_frame)
            
            target_page.on('websocket', on_websocket)
            print("🔗 WebSocket listener registrado")
            print("⏳ Capturando 30 frames...\n")
            
            # Esperar
            start = time.time()
            while len(frames_captured) < 30 and (time.time() - start) < 30:
                await asyncio.sleep(0.5)
            
            print(f"\n✅ Capturados {len(frames_captured)} frames en {time.time()-start:.1f}s\n")
            
            # ANÁLISIS
            print("="*80)
            print("📊 ANÁLISIS")
            print("="*80 + "\n")
            
            # Tipo de prefijos
            prefixes = {}
            for frame in frames_captured:
                text = frame['text']
                if len(text) >= 1:
                    prefix = text[0]
                    prefixes[prefix] = prefixes.get(prefix, 0) + 1
            
            print("Primeros caracteres:")
            for char, count in sorted(prefixes.items(), key=lambda x: -x[1]):
                print(f"  '{char}' ({ord(char)}): {count} frames")
            
            # Analizar si son JSON arrays
            print("\nJSON Arrays:")
            json_count = 0
            for frame in frames_captured:
                text = frame['text'].strip()
                if text.startswith('['):
                    try:
                        data = json.loads(text)
                        json_count += 1
                        if json_count <= 3:
                            print(f"  ✓ Array con {len(data)} elementos")
                            if len(data) > 0:
                                first = str(data[0])[:80]
                                print(f"    [0]: {first}...")
                    except:
                        pass
            
            print(f"\n  Total JSON arrays: {json_count}/{len(frames_captured)}")
            
            # Analizar contenido específico
            print("\n🎯 Búsqueda de patrones:")
            patterns = {
                'precio': sum(1 for f in frames_captured if 'price' in f['text'].lower() or any(c.isdigit() for c in f['text'][:20])),
                'quote': sum(1 for f in frames_captured if 'quote' in f['text'].lower()),
                'asset': sum(1 for f in frames_captured if 'asset' in f['text'].lower()),
                'stream': sum(1 for f in frames_captured if 'stream' in f['text'].lower()),
            }
            
            for pattern, count in patterns.items():
                print(f"  {pattern}: {count} frames contienen este texto")
            
            print("\n" + "="*80 + "\n")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(extract_data())