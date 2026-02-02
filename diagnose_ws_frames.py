"""
Diagnóstico de frames WebSocket de Quotex
Captura el formato real de los frames para actualizar el parser
"""

import asyncio
from playwright.async_api import async_playwright
import time

async def diagnose_websocket():
    async with async_playwright() as p:
        browser = await p.chromium.launch(
            args=['--remote-debugging-port=9222'],
            headless=False
        )
        
        context = await browser.new_context()
        page = await context.new_page()
        
        frames_captured = []
        
        def on_websocket(ws):
            print(f"[WS] Conexión WebSocket establecida: {ws.url}")
            
            def on_frame(payload):
                frames_captured.append(payload)
                
                # Mostrar información del frame
                try:
                    # Convertir bytes a string
                    if isinstance(payload, bytes):
                        frame_str = payload.decode('utf-8', errors='ignore')
                    else:
                        frame_str = str(payload)
                    
                    # Mostrar primeros caracteres
                    frame_preview = frame_str[:100] if len(frame_str) > 100 else frame_str
                    frame_hex = ' '.join(f'{ord(c):02x}' for c in frame_str[:20])
                    
                    print(f"\n[FRAME #{len(frames_captured)}]")
                    print(f"  Tipo: {type(payload).__name__}")
                    print(f"  Largo: {len(payload) if isinstance(payload, bytes) else len(frame_str)} bytes")
                    print(f"  Primeros chars: {repr(frame_str[:50])}")
                    print(f"  Hex: {frame_hex}")
                    
                    # Buscar patrones comunes
                    if 'quote' in frame_str.lower():
                        print(f"  ✓ Contiene 'quote'")
                    if 'candle' in frame_str.lower():
                        print(f"  ✓ Contiene 'candle'")
                    if 'ohlc' in frame_str.lower():
                        print(f"  ✓ Contiene 'ohlc'")
                    if frame_str.startswith('42'):
                        print(f"  ✓ Comienza con '42' (socket.io)")
                    if frame_str.startswith('43'):
                        print(f"  ✓ Comienza con '43' (socket.io binary)")
                    if frame_str[0:1] == '\u2666':  # Diamante
                        print(f"  ✓ Comienza con carácter especial (diamante)")
                        
                except Exception as e:
                    print(f"  Error procesando: {e}")
                    
            ws.on('framereceived', on_frame)
        
        page.on('websocket', on_websocket)
        
        print("[*] Navegando a Quotex...")
        try:
            await page.goto('https://quotex.io', wait_until='networkidle', timeout=10000)
        except:
            print("[!] Timeout esperado, continuando...")
        
        print("[*] Esperando 30 segundos para capturar frames...")
        for i in range(30):
            await asyncio.sleep(1)
            print(f"  {i+1}/30 - Frames capturados: {len(frames_captured)}")
            
            if len(frames_captured) > 5:
                break
        
        print(f"\n[RESUMEN] Total de frames capturados: {len(frames_captured)}")
        
        if frames_captured:
            print("\n[ANÁLISIS DE PATRONES]")
            prefixes = {}
            for frame in frames_captured[:20]:
                try:
                    if isinstance(frame, bytes):
                        s = frame.decode('utf-8', errors='ignore')
                    else:
                        s = str(frame)
                    prefix = s[:5] if len(s) > 5 else s
                    prefixes[prefix] = prefixes.get(prefix, 0) + 1
                except:
                    pass
            
            print("Prefijos encontrados:")
            for prefix, count in sorted(prefixes.items(), key=lambda x: x[1], reverse=True):
                print(f"  {repr(prefix)}: {count} frames")
        
        await browser.close()

if __name__ == '__main__':
    print("Iniciando diagnóstico de WebSocket frames...")
    asyncio.run(diagnose_websocket())
    print("Diagnóstico completado.")