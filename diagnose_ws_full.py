"""
Full WebSocket Diagnostics for Quotex
Conecta a Chrome remoto y captura información detallada sobre WebSockets
"""

import asyncio
from playwright.async_api import async_playwright

async def diagnose_websockets():
    """Diagnóstico completo de WebSockets en Quotex"""
    
    async with async_playwright() as p:
        try:
            print("\n" + "="*70)
            print("🔍 DIAGNÓSTICO COMPLETO DE WEBSOCKETS PARA QUOTEX")
            print("="*70 + "\n")
            
            # Conectar a Chrome
            print("[1/4] Conectando a Chrome en puerto 9222...")
            browser = await p.chromium.connect_over_cdp('http://localhost:9222')
            print("✅ Conectado a Chrome")
            
            # Obtener contexto y página
            context = browser.contexts[0]
            page = None
            
            print(f"\n[2/4] Buscando página de Quotex (encontradas {len(context.pages)} páginas)...")
            for p_temp in context.pages:
                url = p_temp.url.lower()
                title = (await p_temp.title()).lower()
                print(f"   - Página: {title}")
                print(f"     URL: {url}")
                if 'quotex' in url or 'quotex' in title:
                    page = p_temp
                    await page.bring_to_front()
                    print("     ✅ ESTO ES QUOTEX")
            
            if not page and context.pages:
                page = context.pages[0]
                await page.bring_to_front()
                print("   ⚠️  Usando primera página disponible")
            
            if not page:
                print("❌ No se encontró página de Quotex")
                await browser.close()
                return
            
            print("\n[3/4] Escaneando WebSockets en esta página...")
            
            # Variables globales para capturar datos
            ws_connections = []
            frame_data = []
            frame_count = [0]  # usar lista para poder modificar en nested function
            
            def handle_websocket(ws):
                ws_info = {
                    'url': ws.url,
                    'frames': []
                }
                ws_connections.append(ws_info)
                print(f"   📡 WebSocket detectado: {ws.url}")
                
                def handle_frame(payload):
                    frame_count[0] += 1
                    try:
                        payload_str = payload.decode('utf-8', errors='ignore')[:100]  # primeros 100 chars
                        ws_info['frames'].append(payload_str)
                        if frame_count[0] <= 20:  # mostrar primeros 20 frames
                            print(f"      Frame {frame_count[0]}: {payload_str[:60]}...")
                    except Exception as e:
                        pass
                
                ws.on('framereceived', handle_frame)
            
            # Registrar listener a nivel de página y contexto
            page.on('websocket', handle_websocket)
            if hasattr(context, 'on'):
                context.on('websocket', handle_websocket)
            
            print("   ✅ Listeners registrados. Esperando conexiones...")
            
            # Esperar a que se abra una nueva conexión (timeout 10s)
            try:
                ws = await asyncio.wait_for(page.wait_for_event('websocket'), timeout=10.0)
                print(f"   ✅ Nueva conexión: {ws.url}")
            except asyncio.TimeoutError:
                print("   ℹ️  No se detectaron nuevas conexiones en 10s")
            
            # Esperar un poco más para capturar frames
            print("\n[4/4] Esperando frames de WebSocket (10 segundos)...")
            await asyncio.sleep(10)
            
            print(f"\n{'='*70}")
            print(f"RESULTADOS:")
            print(f"{'='*70}")
            print(f"✅ Conexiones WebSocket detectadas: {len(ws_connections)}")
            print(f"✅ Frames recibidos totales: {frame_count[0]}")
            
            for i, ws_info in enumerate(ws_connections, 1):
                print(f"\n📡 WebSocket #{i}")
                print(f"   URL: {ws_info['url']}")
                print(f"   Frames: {len(ws_info['frames'])}")
                if ws_info['frames']:
                    print(f"   Primeros 3 frames:")
                    for j, frame in enumerate(ws_info['frames'][:3], 1):
                        prefix = frame[:10]
                        print(f"      {j}. {prefix}...")
            
            if frame_count[0] == 0:
                print("\n⚠️  NO SE RECIBIERON FRAMES")
                print("   Posibles razones:")
                print("   - WebSocket abierto ANTES de registrar listeners")
                print("   - Quotex no usa WebSocket para datos de precios")
                print("   - Los datos se envían por HTTP (polling)")
            
            print(f"\n{'='*70}\n")
            
            await browser.close()
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(diagnose_websockets())