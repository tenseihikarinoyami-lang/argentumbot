#!/usr/bin/env python3
"""
Test directo de extracción de datos del DOM desde Quotex.
Conecta a Chrome en puerto 9222 y extrae precios reales.
"""

import asyncio
import json
from playwright.async_api import async_playwright
import logging

logging.basicConfig(level=logging.DEBUG, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_dom_extraction():
    """Conecta a Chrome y extrae datos reales del gráfico."""
    
    async with async_playwright() as p:
        try:
            # Conectar a Chrome en puerto 9222
            logger.info("🔗 Conectando a Chrome en puerto 9222...")
            browser = await p.chromium.connect_over_cdp("http://127.0.0.1:9222")
            logger.info("✅ Conectado a Chrome")
            
            # Obtener contexto y página
            context = browser.contexts[0]
            page = context.pages[0] if context.pages else await context.new_page()
            
            logger.info(f"📄 URL actual: {page.url}")
            logger.info(f"📊 Título: {page.title()}")
            
            # Esperar a que el gráfico se cargue
            await page.wait_for_load_state('networkidle', timeout=5000)
            
            # 1. Extraer precios del DOM usando diferentes estrategias
            logger.info("\n" + "="*60)
            logger.info("ESTRATEGIA 1: Búsqueda de elementos con precios")
            logger.info("="*60)
            
            script1 = """
            () => {
                const results = {};
                
                // Buscar en todos los elementos de texto
                const walker = document.createTreeWalker(
                    document.body,
                    NodeFilter.SHOW_TEXT,
                    null
                );
                
                const prices = new Set();
                let node;
                while (node = walker.nextNode()) {
                    const text = node.textContent.trim();
                    // Buscar patrones de precios: números con puntos
                    const matches = text.match(/\\b([0-9]{1,6}\\.[0-9]{2,6})\\b/g);
                    if (matches) {
                        matches.forEach(m => {
                            const price = parseFloat(m);
                            if (price > 0.001 && price < 100000) {
                                prices.add(price);
                            }
                        });
                    }
                }
                
                results.prices_found = Array.from(prices).sort((a,b) => a-b);
                return results;
            }
            """
            
            try:
                result1 = await page.evaluate(script1)
                logger.info(f"✅ Precios encontrados: {result1['prices_found'][:10]}")  # Mostrar los primeros 10
            except Exception as e:
                logger.error(f"❌ Error en estrategia 1: {e}")
            
            # 2. Buscar elementos específicos del gráfico
            logger.info("\n" + "="*60)
            logger.info("ESTRATEGIA 2: Búsqueda en elementos del gráfico")
            logger.info("="*60)
            
            script2 = """
            () => {
                const results = {};
                
                // Buscar canvas (usado por TradingView y otros)
                const canvases = document.querySelectorAll('canvas');
                results.canvas_count = canvases.length;
                
                // Buscar SVG (usado para overlay de precios)
                const svgs = document.querySelectorAll('svg');
                results.svg_count = svgs.length;
                
                // Buscar elementos con clases que sugieran precios
                const priceSelectors = [
                    '[class*="price"]',
                    '[class*="rate"]',
                    '[class*="bid"]',
                    '[class*="ask"]',
                    '[data-test*="price"]'
                ];
                
                results.elements_with_price_classes = {};
                priceSelectors.forEach(selector => {
                    const els = document.querySelectorAll(selector);
                    if (els.length > 0) {
                        results.elements_with_price_classes[selector] = {
                            count: els.length,
                            texts: Array.from(els).slice(0, 3).map(e => e.textContent.trim())
                        };
                    }
                });
                
                // Buscar en atributos data-
                const elementsWithData = document.querySelectorAll('[data-price], [data-rate], [data-value]');
                results.elements_with_data_attrs = elementsWithData.length;
                if (elementsWithData.length > 0) {
                    results.sample_data_values = Array.from(elementsWithData).slice(0, 5).map(e => {
                        const obj = {};
                        for (let attr of e.attributes) {
                            if (attr.name.startsWith('data-')) {
                                obj[attr.name] = attr.value;
                            }
                        }
                        return obj;
                    });
                }
                
                return results;
            }
            """
            
            try:
                result2 = await page.evaluate(script2)
                logger.info(f"✅ Canvas encontrados: {result2['canvas_count']}")
                logger.info(f"✅ SVG encontrados: {result2['svg_count']}")
                logger.info(f"✅ Elementos con data-* encontrados: {result2['elements_with_data_attrs']}")
                if result2.get('elements_with_price_classes'):
                    logger.info(f"✅ Elementos con clases de precio: {result2['elements_with_price_classes']}")
                if result2.get('sample_data_values'):
                    logger.info(f"✅ Muestra de datos: {json.dumps(result2['sample_data_values'], indent=2)}")
            except Exception as e:
                logger.error(f"❌ Error en estrategia 2: {e}")
            
            # 3. Extraer objeto global de Quotex
            logger.info("\n" + "="*60)
            logger.info("ESTRATEGIA 3: Búsqueda en objetos globales")
            logger.info("="*60)
            
            script3 = """
            () => {
                const results = {};
                
                // Buscar objetos globales conocidos
                const globals = [
                    'window.__QUOTEX',
                    'window.__QUOTEX_DATA',
                    'window.quotex',
                    'window.chartData',
                    'window.candlesData',
                    'window.priceData'
                ];
                
                globals.forEach(path => {
                    try {
                        const parts = path.split('.');
                        let obj = window;
                        for (let part of parts.slice(1)) {
                            obj = obj[part];
                            if (!obj) throw new Error('undefined');
                        }
                        if (obj) {
                            if (typeof obj === 'object') {
                                results[path] = {
                                    type: 'object',
                                    keys: Object.keys(obj).slice(0, 10)
                                };
                            } else {
                                results[path] = {
                                    type: typeof obj,
                                    value: String(obj).slice(0, 100)
                                };
                            }
                        }
                    } catch (e) {
                        // no existe
                    }
                });
                
                return results;
            }
            """
            
            try:
                result3 = await page.evaluate(script3)
                logger.info(f"✅ Objetos globales encontrados:")
                for key, value in result3.items():
                    logger.info(f"   {key}: {value}")
            except Exception as e:
                logger.error(f"❌ Error en estrategia 3: {e}")
            
            # 4. Buscar elemento HTML que muestre el precio actual
            logger.info("\n" + "="*60)
            logger.info("ESTRATEGIA 4: Búsqueda de elemento de precio actual")
            logger.info("="*60)
            
            script4 = """
            () => {
                const results = {};
                
                // Búsqueda exhaustiva en el DOM
                const allElements = document.querySelectorAll('*');
                let highestPrice = 0;
                let priceElement = null;
                
                for (let el of allElements) {
                    const text = el.textContent.trim();
                    // Buscar un único número con decimales
                    if (text.length < 20 && /^[0-9]{1,6}\\.[0-9]{3,6}$/.test(text)) {
                        const price = parseFloat(text);
                        if (price > 0.001 && price < 100000) {
                            if (el.offsetHeight > 0 && el.offsetWidth > 0) { // Visible
                                if (price > highestPrice || priceElement === null) {
                                    highestPrice = price;
                                    priceElement = {
                                        text: text,
                                        tag: el.tagName,
                                        classes: el.className,
                                        id: el.id,
                                        parent_classes: el.parentElement?.className || '',
                                        position: {
                                            top: el.offsetTop,
                                            left: el.offsetLeft,
                                            height: el.offsetHeight,
                                            width: el.offsetWidth
                                        }
                                    };
                                }
                            }
                        }
                    }
                }
                
                results.price_element = priceElement;
                return results;
            }
            """
            
            try:
                result4 = await page.evaluate(script4)
                if result4.get('price_element'):
                    logger.info(f"✅ Elemento de precio encontrado:")
                    logger.info(f"   Precio: {result4['price_element']['text']}")
                    logger.info(f"   Elemento: {result4['price_element']['tag']}")
                    logger.info(f"   Clases: {result4['price_element']['classes']}")
                    logger.info(f"   Posición: {result4['price_element']['position']}")
                else:
                    logger.warning("⚠️ No se encontró elemento de precio")
            except Exception as e:
                logger.error(f"❌ Error en estrategia 4: {e}")
            
            # 5. Screenshot para referencia
            logger.info("\n" + "="*60)
            logger.info("Captura de pantalla para referencia")
            logger.info("="*60)
            
            screenshot_path = "c:\\Users\\usuario\\Documents\\2\\test_screenshot_dom.png"
            await page.screenshot(path=screenshot_path)
            logger.info(f"✅ Screenshot guardado en: {screenshot_path}")
            
            await browser.close()
            logger.info("\n✅ Test completado")
            
        except Exception as e:
            logger.error(f"❌ Error general: {e}")
            import traceback
            traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_dom_extraction())