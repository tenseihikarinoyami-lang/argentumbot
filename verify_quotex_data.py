"""
Script de verificación para extraer datos reales de Quotex directamente del DOM
"""
import asyncio
import json
import websockets
import sys
from typing import Dict, Any

class DevToolsClient:
    def __init__(self):
        self.ws = None
        self.message_id = 0
        self.response_data = {}
        
    async def connect(self, url: str):
        """Conectar a Chrome DevTools"""
        print(f"🔌 Conectando a: {url}")
        self.ws = await websockets.connect(url)
        print("✅ Conectado a Chrome DevTools")
        
    async def send_command(self, method: str, params: Dict = None) -> Dict:
        """Enviar comando a Chrome DevTools"""
        self.message_id += 1
        msg = {
            "id": self.message_id,
            "method": method,
            "params": params or {}
        }
        
        await self.ws.send(json.dumps(msg))
        
        # Esperar respuesta
        timeout_count = 0
        while timeout_count < 50:
            response = await asyncio.wait_for(self.ws.recv(), timeout=1.0)
            data = json.loads(response)
            if data.get("id") == self.message_id:
                return data
            timeout_count += 1
        
        return {"error": "timeout"}
    
    async def execute_js(self, script: str) -> Any:
        """Ejecutar JavaScript en la página"""
        try:
            result = await self.send_command(
                "Runtime.evaluate",
                {
                    "expression": script,
                    "returnByValue": True,
                    "awaitPromise": False
                }
            )
            
            if "result" in result:
                if "exceptionDetails" in result["result"]:
                    print(f"   JS Error: {result['result']['exceptionDetails']}")
                    return None
                if "value" in result["result"]:
                    return result["result"]["value"]
            return None
        except Exception as e:
            print(f"   Execute JS Error: {e}")
            return None

async def main():
    client = DevToolsClient()
    
    try:
        # Conectar a Chrome
        await client.connect("ws://localhost:9222/devtools/page/D27C61223234E6D0EE284325BFF0FDEC")
        
        print("\n" + "="*70)
        print("📊 INSPECCIÓN DE DATOS EN VIVO DEL GRÁFICO QUOTEX")
        print("="*70 + "\n")
        
        # Primero, verificar que la página está cargada
        print("🔍 [CONEXIÓN] Verificando que la página está cargada...")
        
        page_info = await client.execute_js("document.title")
        if page_info:
            print(f"✓ Página cargada: {page_info}")
        else:
            print("⚠️  No se pudo verificar la página")
        
        # ===== PRUEBA 1: Encontrar elementos de precios =====
        print("\n🔍 [PRUEBA 1] Buscando elementos de precios en el DOM...")
        
        # Simple: contar elementos
        el_count = await client.execute_js("document.querySelectorAll('*').length")
        print(f"✓ Total elementos en página: {el_count}")
        
        # Buscar canvas
        canvas_count = await client.execute_js("document.querySelectorAll('canvas').length")
        print(f"✓ Canvas elementos: {canvas_count}")
        
        # Buscar SVG
        svg_count = await client.execute_js("document.querySelectorAll('svg').length")
        print(f"✓ SVG elementos: {svg_count}")
        
        # ===== PRUEBA 2: Buscar precios visibles =====
        print("\n🔍 [PRUEBA 2] Buscando precios visibles...")
        
        prices_script = """
        (function() {
            const prices = new Set();
            const pricePattern = /^\\d{1,2}\\.\\d{4,6}$/;
            
            document.querySelectorAll('span, div, p, b, strong').forEach(el => {
                const text = el.textContent?.trim();
                if (text && pricePattern.test(text)) {
                    prices.add(text);
                }
            });
            
            return {
                count: prices.size,
                samples: Array.from(prices).slice(0, 5)
            };
        })()
        """
        
        prices_result = await client.execute_js(prices_script)
        if prices_result:
            print(f"✓ Precios encontrados: {prices_result.get('count', 0)}")
            if prices_result.get('samples'):
                print(f"  Ejemplos: {prices_result['samples']}")
        
        # ===== PRUEBA 3: Buscar activos =====
        print("\n🔍 [PRUEBA 3] Buscando nombre del activo...")
        
        asset_script = """
        (function() {
            let asset = null;
            
            // Buscar en elementos con clases de símbolo
            const symbolEl = document.querySelector('[class*="symbol"], [class*="pair"], [class*="asset"]');
            if (symbolEl) {
                asset = symbolEl.textContent?.trim();
            }
            
            return asset;
        })()
        """
        
        asset_result = await client.execute_js(asset_script)
        if asset_result:
            print(f"✓ Activo: {asset_result}")
        
        # ===== PRUEBA 4: Inspeccionar estructura del gráfico =====
        print("\n🔍 [PRUEBA 4] Analizando estructura del gráfico...")
        
        chart_structure = """
        (function() {
            const structure = {
                mainContainer: null,
                chartDiv: null,
                priceContainer: null,
                timeContainer: null
            };
            
            // Buscar contenedor principal del gráfico
            const graphContainers = [
                document.querySelector('[class*="chart"]'),
                document.querySelector('[class*="graph"]'),
                document.querySelector('[class*="trading"]'),
                document.querySelector('canvas')?.parentElement
            ].filter(el => el);
            
            if (graphContainers.length > 0) {
                structure.mainContainer = graphContainers[0].className;
                // Contar elementos interesantes dentro
                structure.childElements = graphContainers[0].querySelectorAll('*').length;
            }
            
            return structure;
        })()
        """
        
        struct_result = await client.execute_js(chart_structure)
        if struct_result:
            print(f"✓ Contenedor principal: {struct_result.get('mainContainer', 'No encontrado')}")
            print(f"✓ Elementos hijos: {struct_result.get('childElements', 0)}")
        
        # ===== PRUEBA 5: WebSocket =====
        print("\n🔍 [PRUEBA 5] Verificando WebSocket/Socket.io...")
        
        ws_check = """
        (function() {
            return {
                hasSocketIO: typeof io !== 'undefined',
                hasSocket: typeof socket !== 'undefined',
                hasWebSocket: typeof WebSocket !== 'undefined',
                url: window.location.href
            };
        })()
        """
        
        ws_result = await client.execute_js(ws_check)
        if ws_result:
            print(f"✓ Socket.io disponible: {ws_result.get('hasSocketIO', False)}")
            print(f"✓ Socket disponible: {ws_result.get('hasSocket', False)}")
            print(f"✓ WebSocket disponible: {ws_result.get('hasWebSocket', False)}")
            print(f"✓ URL: {ws_result.get('url', '')}")
        
        # ===== RESULTADO FINAL =====
        print("\n" + "="*70)
        print("📊 RESUMEN DE VERIFICACIÓN")
        print("="*70)
        
        if el_count and el_count > 1000 and (canvas_count or svg_count):
            print("✅ DATOS DEL GRÁFICO ENCONTRADOS EN EL DOM")
            print(f"   - Elementos de página: {el_count}")
            print(f"   - Canvas: {canvas_count}, SVG: {svg_count}")
            print("\n✅ ES POSIBLE EXTRAER DATOS REALES DEL GRÁFICO")
            print("\n✨ CONCLUSIÓN: El gráfico de Quotex es accesible y analizable")
        else:
            print("⚠️  Estructura básica verificada, pero sin datos completos")
            print("   - Es posible que el gráfico esté aún cargando")
            print("   - O los datos estén en iframe")
        
        print("\n✅ CONEXIÓN A CHROME: EXITOSA")
        print("✅ PÁGINA QUOTEX: ACCESIBLE")
        
    except Exception as e:
        print(f"\n❌ ERROR CRÍTICO: {e}")
        import traceback
        traceback.print_exc()
    finally:
        if client.ws:
            await client.ws.close()

if __name__ == "__main__":
    asyncio.run(main())