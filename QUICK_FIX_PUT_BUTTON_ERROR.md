# SOLUCIÓN RÁPIDA: Error "Could not find PUT button"

## Problema
El bot no puede encontrar el botón PUT en Quotex después de intentar 10 selectores.

## Causa Raíz
Los selectores CSS/XPath para el botón PUT están desactualizados o la estructura HTML de Quotex cambió.

## Soluciones (en orden de prioridad)

### 1. PRIMERO: Diagnosticar los selectores reales (5 minutos)

```powershell
# Asegúrate que Quotex esté abierto en Chrome
python DIAGNOSE_PUT_BUTTON_SELECTORS.py
```

Esto creará un archivo `put_call_selectors.json` con los selectores correctos.

### 2. SEGUNDO: Actualizar selectores basado en diagnóstico

Si el archivo `put_call_selectors.json` se crea correctamente, abre el archivo y busca:
- Los `put_selectors` reales que encontró
- Copia los primeros 3-5 selectores

Luego:
1. Abre `trade_executor_auto_mode.py`
2. Línea 335: Reemplaza los primeros selectores de `put_selectors` con los que encontraste

### 3. TERCERO: Versión rápida - Usar selectores mejorados

Ya hemos actualizado los selectores en `trade_executor_auto_mode.py` con:
- ✅ Selectores CSS válidos (sin comas en selectores individuales)
- ✅ Variantes de texto (CALL/Call, PUT/Put)
- ✅ Variantes de dirección (call/up, put/down)
- ✅ Mejor manejo de errores y logs de diagnóstico

**Simplemente reinicia el bot:**

```powershell
python main.py
```

### 4. Si el bot sigue sin encontrar el botón:

Verifica los logs para ver cuál es el último selector que intentó. Los logs ahora muestran:
- Cuántos elementos encontró para cada selector
- El tipo exacto de error (timeout, no encontrado, etc.)

```
[AUTO-TRADE] Found 0 elements found for selector: button[class*='put']
[AUTO-TRADE] Found 3 element(s) for selector: button[class*='down']
[AUTO-TRADE] Clicked PUT button using selector: button[class*='down']
```

### 5. Solución manual si los selectores automáticos fallan

Abre la consola del desarrollador en Quotex:
1. Presiona F12
2. Abre la pestaña "Elements"
3. Busca los botones PUT/CALL
4. Copia su estructura HTML (class, id, data-* attributes)
5. Crea un selector basado en eso

Ejemplo de lo que buscar:
```html
<!-- Si ves esto en el HTML: -->
<button class="js-button-down put-button" data-action="put">PUT</button>

<!-- Usa este selector: -->
button[class*='put']
<!-- O: -->
button[class*='down']
<!-- O: -->
button[data-action='put']
```

## Cambios ya aplicados

✅ Actualizado `trade_executor_auto_mode.py`:
- Mejorados selectores PUT con variantes (put/down)
- Mejorados selectores CALL con variantes (call/up)
- Mejor manejo de errores con logs detallados
- Validación de elementos encontrados antes de hacer click

## Monitoreo

Observa los logs:
```
2025-12-23 03:22:05 - [AUTO-TRADE] Trying PUT selector (1/70): button[class*='put']
2025-12-23 03:22:05 - [AUTO-TRADE] Found 1 element(s) for selector: button[class*='put']
2025-12-23 03:22:05 - [AUTO-TRADE] ✅ Clicked PUT button using selector: button[class*='put']
```

Si ves "Found 0 elements" para todos los selectores, ejecuta el script de diagnóstico.

## Próximos pasos
1. Reinicia el bot con las mejoras
2. Si sigue fallando, ejecuta `DIAGNOSE_PUT_BUTTON_SELECTORS.py`
3. Comparte los resultados del diagnóstico para ajustes más precisos
