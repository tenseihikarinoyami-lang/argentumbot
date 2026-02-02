#!/usr/bin/env python3
"""
Test script to verify WebSocket data capture from Quotex
Connects to Chrome on port 9222 and listens to WebSocket events
"""

import asyncio
from playwright.async_api import async_playwright
import json
import time

async def test_websocket():
    """Test WebSocket connection and data capture"""
    print("\n" + "="*80)
    print("🔧 WEBSOCKET DATA CAPTURE TEST")
    print("="*80 + "\n")
    
    async with async_playwright() as p:
        try:
            # Conectar a Chrome en puerto 9222
            print("📌 Conectando a Chrome en puerto 9222...")
            browser = await p.chromium.connect_over_cdp('http://localhost:9222')
            print("✅ Conectado a Chrome\n")
            
            # Obtener la primera página (Quotex)
            context = browser.contexts[0]
            if not context.pages:
                print("❌ No hay páginas abiertas")
                return
            
            page = context.pages[0]
            print(f"📄 Página: {await page.title()}")
            print(f"🔗 URL: {page.url}\n")
            
            # Variables para tracking
            websockets = {}
            frame_count = 0
            events_seen = {}
            
            def track_websocket(ws):
                """Track new WebSocket connections"""
                print(f"📡 [NUEVA WS] {ws.url}")
                websockets[ws.url] = {'frames': 0, 'bytes': 0}
                
                def on_frame_sent(payload):
                    nonlocal frame_count
                    frame_count += 1
                    try:
                        text = payload.decode('utf-8', errors='ignore')[:100]
                        print(f"   ↗️  [ENVIADO] {text}...")
                    except:
                        pass
                
                def on_frame_received(payload):
                    nonlocal frame_count
                    frame_count += 1
                    websockets[ws.url]['frames'] += 1
                    websockets[ws.url]['bytes'] += len(payload)
                    
                    try:
                        text = payload.decode('utf-8', errors='ignore')
                        
                        # Mostrar solo los primeros frames para no saturar output
                        if websockets[ws.url]['frames'] <= 5:
                            print(f"   ⬇️  [RECIBIDO] {text[:80]}...")
                        
                        # Analizar eventos
                        if text.startswith('42'):
                            try:
                                data = json.loads(text[2:])
                                if isinstance(data, list) and len(data) >= 1:
                                    event = data[0]
                                    if event not in events_seen:
                                        events_seen[event] = 0
                                    events_seen[event] += 1
                                    
                                    # Mostrar si es nuevo evento
                                    if events_seen[event] == 1:
                                        print(f"   🎯 [EVENTO] Detectado: {event}")
                            except:
                                pass
                        elif text.startswith('43'):
                            print(f"   📦 [BINARIO] Datos base64: {text[2:80]}...")
                        elif text == '2':
                            if websockets[ws.url]['frames'] % 20 == 0:
                                print(f"   💓 [PING] Frame #{websockets[ws.url]['frames']}")
                    except:
                        pass
                
                ws.on('framesent', on_frame_sent)
                ws.on('framereceived', on_frame_received)
            
            # Registrar listener de WebSockets
            page.on('websocket', track_websocket)
            print("🔗 WebSocket listener registrado\n")
            
            # Esperar 30 segundos para capturar datos
            print("⏳ Capturando datos durante 30 segundos...\n")
            for i in range(30):
                await asyncio.sleep(1)
                print(f"   [{i+1}/30] Activas: {len(websockets)}, Frames: {frame_count}, Eventos únicos: {len(events_seen)}")
            
            # Mostrar resumen
            print("\n" + "="*80)
            print("📊 RESUMEN")
            print("="*80)
            
            print(f"\n🔗 WebSockets capturados: {len(websockets)}")
            for ws_url, data in websockets.items():
                print(f"   • {ws_url}")
                print(f"     - Frames recibidos: {data['frames']}")
                print(f"     - Bytes: {data['bytes']}")
            
            print(f"\n🎯 Eventos detectados: {len(events_seen)}")
            for event, count in sorted(events_seen.items(), key=lambda x: -x[1]):
                print(f"   • {event}: {count} veces")
            
            print(f"\n📈 Total de frames: {frame_count}")
            
            # Análisis de datos
            if 'quotes/stream' in events_seen:
                print("\n✅ ÉXITO: Se detectó el evento 'quotes/stream' (datos en tiempo real)")
                print(f"   Recibido {events_seen['quotes/stream']} veces")
            else:
                print("\n⚠️  AVISO: No se detectó 'quotes/stream'")
                print("   Eventos disponibles:", ', '.join(events_seen.keys()))
            
            print("\n" + "="*80 + "\n")
            
        except Exception as e:
            print(f"❌ Error: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_websocket())