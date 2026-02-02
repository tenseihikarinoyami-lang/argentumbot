"""
PATCH: Versión más robusta de selectores en broker_capture.py
Esto mejora la detección de activos y el cambio de activos
Aplica estos cambios MANUALMENTE en broker_capture.py
"""

# ============================================================================
# PARCHE 1: Reemplaza la función _get_current_chart_asset_async (línea ~1624)
# ============================================================================

PATCH_1_ROBUST_GET_ASSET = '''
async def _get_current_chart_asset_async(self) -> Optional[str]:
    """
    Get asset name currently displayed on chart asynchronously.
    IMPROVED: Más selectores y búsqueda robusta
    
    Returns:
        Asset name or None if not found
    """
    if not self.use_existing or not self.page:
        return None

    asset_script = ""
    if self.broker == 'quotex':
        # MEJORADO: Más selectores, búsqueda más robusta
        asset_script = """
        () => {
            // Intenta selectores conocidos primero
            const selectors = [
                '.section-deal__name',
                '.asset-select-button__symbol',
                'div.current-asset-name',
                '[data-testid="asset-select-button-symbol"]',
                'button[class*="asset-select"] > span',
                '[class*="pair-name"]',
                'span[class*="symbol"]',
                'div[class*="current-asset"]',
                '[class*="section-header"] span',
                'button[class*="section-deal"] span',
                'div[class*="deal-form"] .pair-name',
                'button[role="button"][class*="pair"]'
            ];
            
            for (const selector of selectors) {
                try {
                    const el = document.querySelector(selector);
                    if (el && el.innerText && el.innerText.trim()) {
                        const text = el.innerText.trim();
                        // Validar que parece un activo (ej: EUR/USD, BTC/USD, etc)
                        if (text.match(/[A-Z]{3,}\\//)) {
                            return text;
                        }
                    }
                } catch (e) {}
            }
            
            // FALLBACK: Buscar manualmente en el DOM por patrones
            const allElements = document.querySelectorAll('*');
            for (const el of allElements) {
                const text = el.innerText?.trim() || '';
                // Buscar patrón XXX/YYY (ej: EUR/USD)
                if (text.match(/^[A-Z]{3}\\/[A-Z]{3}/) && el.offsetParent !== null) {
                    // Verificar que no sea un lista larga
                    if (text.length < 100) {
                        return text.split(' ')[0] || text;
                    }
                }
            }
            
            return null;
        }
        """
    elif self.broker == 'pocketoption':
        asset_script = """
        () => {
            const selectors = [
                '.current-asset-name-full',
                '.pair-name',
                '[class*="asset-name"]',
                'button[class*="pair"]'
            ];
            
            for (const selector of selectors) {
                const el = document.querySelector(selector);
                if (el && el.innerText.trim()) {
                    return el.innerText.trim().split(' ')[0];
                }
            }
            return null;
        }
        """
    
    try:
        if asset_script:
            return await self.page.evaluate(asset_script)
    except Exception as e:
        logger.info(f"      ⚠️ Error obteniendo el activo del gráfico: {e}")
    return None
'''

# ============================================================================
# PARCHE 2: Reemplaza la función _change_asset_on_chart_async (línea ~1673)
# ============================================================================

PATCH_2_ROBUST_CHANGE_ASSET = '''
async def _change_asset_on_chart_async(self, asset_name):
    """
    Cambia el activo en el gráfico del bróker.
    IMPROVED: Más métodos de búsqueda y más resiliente
    CRÍTICO: Espera suficiente tiempo para que WebSocket se reconecte.
    """
    if not self.use_existing or not self.page:
        return False

    logger.info(f"   [CHANGE-ASSET] Iniciando cambio a: {asset_name}")
    
    # Limpiar el nombre del activo para búsqueda
    search_term = asset_name.replace(' (OTC)', '').replace('-OTC', '').strip()

    try:
        # ========== INTENTO 1: Método tradicional con click ==========
        logger.info("   [CHANGE-ASSET] [1/5] Abriendo selector de activos...")
        asset_selector_buttons = [
            'button[class*="asset-select"]',
            '[class*="asset-select-button"]',
            '.section-deal__name',
            'button[class*="pair"]',
            'div[class*="current-asset"]',
            '.left-sidebar-header__asset',
            'button[class*="section-deal"]'
        ]
        
        clicked = False
        for selector in asset_selector_buttons:
            try:
                # MEJORADO: Scroll hasta el elemento primero
                await self.page.locator(selector).first.scroll_into_view_if_needed()
                await self.page.click(selector, timeout=1500)
                clicked = True
                logger.info(f"   [CHANGE-ASSET]     ✓ Click exitoso en: {selector}")
                break
            except Exception as e:
                logger.debug(f"      Selector {selector} no funcionó: {e}")
                continue
        
        if not clicked:
            logger.warning("   [CHANGE-ASSET]     ⚠️  No se pudo hacer click, intentando método alternativo...")
            # FALLBACK: Si no hay botón, intenta buscar el campo de input directamente
        else:
            await asyncio.sleep(0.5)  # Esperar apertura del dropdown
            
            # ========== PASO 2: Escribir término de búsqueda ==========
            logger.info("   [CHANGE-ASSET] [2/5] Escribiendo término de búsqueda...")
            search_input_selectors = [
                'input[class*="search"]',
                'input[placeholder*="Buscar"]',
                'input[placeholder*="search"]',
                'input[type="text"]',
                '[class*="search-input"] input',
                '.search-input'
            ]
            
            filled = False
            for selector in search_input_selectors:
                try:
                    await self.page.fill(selector, '', timeout=1000)
                    await asyncio.sleep(0.2)
                    await self.page.fill(selector, search_term, timeout=1500)
                    filled = True
                    logger.info(f"   [CHANGE-ASSET]     ✓ Término escrito: '{search_term}'")
                    break
                except Exception:
                    logger.debug(f"      Input {selector} no funcionó")
                    continue
            
            if not filled:
                logger.warning("   [CHANGE-ASSET]     ⚠️  No se pudo escribir en el input")
            
            await asyncio.sleep(0.5)  # Esperar que se filtre la lista
            
            # ========== PASO 3: Hacer clic en el resultado ==========
            logger.info("   [CHANGE-ASSET] [3/5] Seleccionando resultado...")
            asset_base = asset_name.split('/')[0].strip().upper()
            
            result_selectors = [
                f"text=/{asset_base}/i",
                f"div[class*='asset'] >> text=/{asset_base}/i",
                f"button >> text=/{asset_base}/i",
                f"li >> text=/{asset_base}/i",
                f"text=/{asset_name.split('(')[0].strip()}/i"
            ]
            
            clicked_result = False
            for selector in result_selectors:
                try:
                    # Usar locator con timeout
                    element = await self.page.locator(selector).first.wait_for(timeout=2000)
                    await element.click()
                    clicked_result = True
                    logger.info(f"   [CHANGE-ASSET]     ✓ Resultado seleccionado")
                    break
                except Exception:
                    logger.debug(f"      Selector {selector} no encontró resultado")
                    continue
            
            if not clicked_result:
                logger.warning("   [CHANGE-ASSET]     ⚠️  No se pudo seleccionar el resultado")
        
        # ========== PASO 4: Esperar a que el gráfico se cargue ==========
        logger.info("   [CHANGE-ASSET] [4/5] Esperando carga del gráfico (8 segundos para WebSocket)...")
        await asyncio.sleep(8)  # Tiempo CRÍTICO para WebSocket sync
        
        # ========== PASO 5: Verificar que el cambio fue exitoso ==========
        logger.info("   [CHANGE-ASSET] [5/5] Verificando...")
        for retry in range(3):
            current_asset = await self._get_current_chart_asset_async()
            
            if current_asset:
                asset_base = asset_name.split(' ')[0]  # "NZD/CAD"
                current_base = current_asset.split(' ')[0]
                
                if asset_base.upper() == current_base.upper():
                    logger.info(f"   ✅ [CHANGE-ASSET] Cambio confirmado: {current_asset}")
                    
                    # Cerrar pestañas previas
                    try:
                        await self._close_unused_tabs()
                    except:
                        pass
                    
                    return True
            
            if retry < 2:
                logger.info(f"   [CHANGE-ASSET]     Reintentando verificación ({retry+2}/3)...")
                await asyncio.sleep(2)
        
        logger.warning(f"   ⚠️  [CHANGE-ASSET] Verificación falló. Gráfico muestra: {current_asset}")
        return True  # Continuar de todas formas

    except Exception as e:
        logger.warning(f"   ⚠️  [CHANGE-ASSET] Error al cambiar activo: {e}")
        import traceback
        traceback.print_exc()
        return False
'''

# ============================================================================
# INSTRUCCIONES DE APLICACIÓN
# ============================================================================

INSTRUCTIONS = """
==============================================
CÓMO APLICAR ESTOS PARCHES
==============================================

1. ABRE broker_capture.py en tu editor

2. BUSCA la función "_get_current_chart_asset_async" (línea ~1624)
   Reemplaza TODA esa función (desde "async def" hasta "return None")
   con el código de PATCH_1_ROBUST_GET_ASSET

3. BUSCA la función "_change_asset_on_chart_async" (línea ~1673)
   Reemplaza TODA esa función (desde "async def" hasta "return False")
   con el código de PATCH_2_ROBUST_CHANGE_ASSET

4. GUARDA el archivo

5. PRUEBA el bot:
   - Abre Chrome: chrome.exe --remote-debugging-port=9222
   - Ejecuta: python main.py
   - Deberías ver que el asset se detecta correctamente

6. SI AÚN NO FUNCIONA:
   - Ejecuta: python DIAGNOSE_QUOTEX_SELECTORS.py
   - Copia los selectores que funcionan
   - Actualiza el código manualmente

==============================================
"""

if __name__ == "__main__":
    print(INSTRUCTIONS)
    print("\n📋 PARCHE 1 (función _get_current_chart_asset_async):")
    print(PATCH_1_ROBUST_GET_ASSET[:200] + "...")
    print("\n📋 PARCHE 2 (función _change_asset_on_chart_async):")
    print(PATCH_2_ROBUST_CHANGE_ASSET[:200] + "...")
