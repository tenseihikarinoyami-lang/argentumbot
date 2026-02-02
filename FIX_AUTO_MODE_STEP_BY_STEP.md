# ⚠️ FIX: Bot en Modo Automático No Ejecuta Operaciones

## Problemas Encontrados

1. **✗ Asset no se detecta**: `Asset detectado: None`
   - Los selectores CSS están desactualizados para la versión actual de Quotex
   
2. **✗ Cambio de activo falla**: "No se encontró el botón de selección"
   - El selector del botón no coincide con la estructura actual de la página
   - El campo de búsqueda no se encuentra
   
3. **✗ Modelos ML muy débiles**: Accuracy ~47-55% (adivinanza aleatoria)
   - Los datos de entrenamiento son insuficientes o ruidosos

## Solución: Paso a Paso

### PASO 1: Diagnóstico de Selectores CSS

**Antes de ejecutar el bot:**

1. Abre **Chrome con acceso remoto**:
   ```powershell
   chrome.exe --remote-debugging-port=9222
   ```

2. Navega a: https://qxbroker.com/es/demo-trade

3. Espera a que **cargue completamente** (5-10 segundos)

4. En otra **PowerShell**, ejecuta:
   ```powershell
   cd c:\Users\usuario\Documents\2
   python DIAGNOSE_QUOTEX_SELECTORS.py
   ```

5. **Copia la salida** en un archivo, ej: `SELECTORS_QUOTEX_ACTUAL.txt`

### PASO 2: Actualizar Selectores en broker_capture.py

Una vez tengas los selectores correctos del diagnóstico:

**En `broker_capture.py` línea ~1639** (función `_get_current_chart_asset_async`):

```python
# ANTES:
asset_script = """
() => {
    const selectors = [
        '.section-deal__name',
        '.asset-select-button__symbol',
        'div.current-asset-name',
        // ... más selectores incorrectos
    ];
```

**DESPUÉS** (reemplaza con los selectores que encontraste):
```python
asset_script = """
() => {
    const selectors = [
        // ✅ Reemplaza AQUÍ con los selectores que funcionan
        '.NUEVO-SELECTOR-DEL-DIAGNOSTICO',
        '[class*="asset"] > span',
        // ...
    ];
```

**En `broker_capture.py` línea ~1689** (función `_change_asset_on_chart_async`):

```python
# ANTES:
asset_selector_buttons = [
    'button[class*="asset-select"]',
    '.section-deal__name',
    '.left-sidebar-header__asset'
]

search_input_selectors = [
    'input[class*="search-input"]',
    'input[placeholder*="Buscar"]',
    'input[type="text"]'
]
```

**DESPUÉS** (reemplaza con lo correcto):
```python
asset_selector_buttons = [
    # ✅ Reemplaza con el botón que encontraste
    '[class*="CORRECTO-SELECTOR"]',
    // ...
]

search_input_selectors = [
    # ✅ Reemplaza con el input que encontraste
    'input[class*="CORRECTO"]',
    // ...
]
```

### PASO 3: Probar el Cambio de Asset

Una vez actualices los selectores, prueba:

```powershell
cd c:\Users\usuario\Documents\2
python -c "
from broker_capture import BrokerCapture
import asyncio

broker = BrokerCapture(broker='quotex')
broker.start()

# Espera 5 segundos para que se conecte
import time
time.sleep(5)

# Prueba obtener el asset actual
current = broker.get_current_chart_asset()
print(f'✓ Asset actual: {current}')

# Prueba cambiar a otro asset
result = broker.change_asset_on_chart('EUR/USD')
print(f'✓ Cambio exitoso: {result}')
"
```

### PASO 4: Entrenar Modelos ML Correctamente

El problema de baja precisión (47-55%) indica que:

1. **Datos de entrenamiento insuficientes o ruidosos**
2. **Características no discriminativas**

**Solución temporal: Desactivar filtro ML en modo AUTO**

En `main.py` línea ~324, el código YA HACE ESTO:

```python
if is_auto_mode:
    signal_data['notify'] = True
    logger.info(f"[ASYNC] 🤖 AUTO MODE: Forcing signal execution for {asset} (skipping ML filters)")
```

✅ **Esto ya está configurado correctamente**

### PASO 5: Ejecutar el Bot Corregido

```powershell
# Terminal 1: Abre Chrome
chrome.exe --remote-debugging-port=9222

# Terminal 2: Ejecuta el bot
cd c:\Users\usuario\Documents\2
python main.py
```

## Verificación

Después de los cambios, deberías ver:

```
✅ [AUTO-ASSET] === INICIANDO DESCUBRIMIENTO DE ACTIVOS ===
✅ [AUTO-ASSET] [1/2] Obteniendo activo actual del gráfico...
✓ Asset detectado: EUR/USD  ← (NO debe ser "None")
✅ [AUTO-ASSET] EUR/USD tiene 85% - BUENO para trading
✓ [CHANGE-ASSET] Click exitoso en: [botón encontrado] ← (NO debe fallar)
✓ [CHANGE-ASSET] Cambio confirmado: USD/BRL (OTC)
```

## Si Aún No Funciona

1. **Asegúrate que Quotex está completamente cargado** (ve el gráfico)
2. **Comprueba que Chrome tiene acceso remoto**: `chrome.exe --remote-debugging-port=9222`
3. **Revisa la consola de Chrome** (F12) para ver si hay errores JavaScript
4. **Los selectores pueden cambiar** si Quotex actualiza su interfaz

## Notas Importantes

- Los selectores en Quotex **cambian con las actualizaciones**
- Ejecuta el diagnóstico cada vez que Quotex se actualice
- El modo AUTO ya **ignora filtros ML** y ejecuta todas las señales
- Si los selectores siguen siendo problemáticos, puedes usar **métodos alternativos de captura** (WebSocket, datos del DOM, etc.)
