"""
Script para interceptar tráfico de red y WebSocket de Quotex
"""
import asyncio
import json
import websockets
import sys
from typing import Dict, Any, List
import time

class DevToolsNetworkMonitor:
    def __init__(self):
        self.ws = None
        self.message_id = 0
        self.network_events = []
        self.websocket_messages = []
        
    async def connect(self, url: str):
        """Conectar a Chrome DevTools"""
        print(f"🔌 Conectando a DevTools: {url}")
        self.ws = await websockets.connect(url)
        print("✅ Conectado")
        
    async def send_command(self, method: str, params: Dict = None) -> Dict:
        """Enviar comando a Chrome DevTools"""
        self.message_id += 1
        msg = {
            "id": self.message_id,
            "method": method,
            "params": params or {}
        }
        
        await self.ws.send(json.dumps(msg))
        
        # Esperar respuesta (con timeout corto)
        try:
            response = await asyncio.wait_for(self.ws.recv(), timeout=2.0)
            data = json.loads(response)
            return data
        except asyncio.TimeoutError:
            return {"error": "timeout"}
    
    async def listen_events(self, duration: int = 10):
        """Escuchar eventos de red por un tiempo determinado"""
        print(f"\n📡 Escuchando eventos de red por {duration} segundos...")
        
        # Habilitar network
        await self.send_command("Network.enable")
        print("✓ Network monitoring habilitado")
        
        # Recopilar eventos
        start_time = time.time()
        while time.time() - start_time < duration:
            try:
                response = await asyncio.wait_for(self.ws.recv(), timeout=1.0)
                data = json.loads(response)
                
                # Procesar eventos de red
                if "method" in data:
                    method = data["method"]
                    params = data.get("params", {})
                    
                    if "Network." in method:
                        self._process_network_event(method, params)
                    
            except asyncio.TimeoutError:
                pass
            except json.JSONDecodeError:
                pass
            except Exception as e:
                print(f"  Error procesando evento: {e}")
        
        print(f"\n✓ Captura completada. Eventos recolectados: {len(self.network_events)}")
    
    def _process_network_event(self, method: str, params: Dict):
        """Procesar evento de red"""
        
        if "responseReceived" in method:
            request = params.get("response", {})
            url = request.get("url", "")
            status = request.get("status")
            headers = request.get("headers", {})
            
            # Filtrar solo eventos relevantes
            if any(keyword in url for keyword in ["qx", "quotex", "socket", "ws", "ohlc", "candle"]):
                self.network_events.append({
                    "type": "response",
                    "url": url,
                    "status": status,
                    "content_type": headers.get("content-type", "")
                })
                print(f"  📨 Response: {status} {url[:80]}")
        
        elif "webSocketFrameReceived" in method:
            frame = params.get("response", {})
            payload_data = frame.get("payloadData", "")
            
            if payload_data and len(payload_data) < 500:  # Solo payloads pequeños (metadata)
                self.websocket_messages.append({
                    "type": "ws_frame",
                    "data": payload_data[:200],
                    "opcode": frame.get("opcode")
                })
                print(f"  🔌 WebSocket: {payload_data[:100]}")

async def main():
    monitor = DevToolsNetworkMonitor()
    
    try:
        # Conectar
        await monitor.connect("ws://localhost:9222/devtools/page/D27C61223234E6D0EE284325BFF0FDEC")
        
        print("\n" + "="*70)
        print("📊 MONITOR DE TRÁFICO DE RED Y WEBSOCKET - QUOTEX")
        print("="*70)
        
        # Escuchar eventos
        await monitor.listen_events(duration=15)
        
        # Resumen
        print("\n" + "="*70)
        print("📊 RESUMEN")
        print("="*70)
        
        print(f"\n📨 Eventos de red capturados: {len(monitor.network_events)}")
        for event in monitor.network_events[:5]:
            print(f"   - {event['url'][:70]}")
        
        print(f"\n🔌 WebSocket frames capturados: {len(monitor.websocket_messages)}")
        for msg in monitor.websocket_messages[:5]:
            print(f"   - {msg['data'][:70]}")
        
        if not monitor.network_events and not monitor.websocket_messages:
            print("\n⚠️  No se capturaron eventos")
            print("   - Posible: El gráfico está dentro de un iframe")
            print("   - Posible: Se necesita mantener Quotex en primer plano")
        
    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if monitor.ws:
            await monitor.ws.close()

if __name__ == "__main__":
    asyncio.run(main())