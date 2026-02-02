# Fix: Aggressive Mode Error - "Failed to switch mode"

## Problema
Cuando haces clic en **⚡ Aggressive Mode** en el dashboard, obtenías:
```
❌ Error: Failed to switch mode
```

## Causa Raíz
El endpoint `/api/mode` (usado por `dashboard_pro_modes.html`) mapeaba:
- "aggressive" → "AUTO"
- "conservative" → "SEMI_AUTO"  
- "learning" → "MONITOR"

Pero **NO pasaba los parámetros requeridos** al método `set_operation_mode()`:
- Modo AUTO requiere: `capital` y `risk_per_trade`
- Modo SEMI_AUTO requiere: `asset`

Resultado: El método fallaba silenciosamente, retornando False.

## Solución Aplicada

### En `/api/mode` endpoint (web_interface.py, línea 390-435)

✅ **Antes:**
```python
success = bot.phase1_system.set_operation_mode(internal_mode)
# ❌ Sin parámetros → Fallaba para AUTO
```

✅ **Ahora:**
```python
kwargs = {}
if internal_mode == 'AUTO':
    kwargs['capital'] = data.get('capital', 1000)
    kwargs['risk_per_trade'] = data.get('risk_per_trade', 0.02)  # 2% for aggressive
elif internal_mode == 'SEMI_AUTO':
    kwargs['asset'] = data.get('asset', 'EURUSD')

success = bot.phase1_system.set_operation_mode(internal_mode, **kwargs)
```

### Cambios:
1. ✅ Agregados valores por defecto para parámetros faltantes
2. ✅ Aggressive mode: capital=1000, risk=2% (más riesgoso que normal)
3. ✅ Conservative mode: asset='EURUSD' por defecto
4. ✅ Logging detallado con `[API-MODE]` prefix

## Cómo Verificar que Funciona

### Test Rápido (30 segundos)
```
1. python main.py
2. http://localhost:5000
3. Haz clic en "Aggressive Mode"
4. Deberías ver: ✅ "Aggressive mode activated!"
5. En los logs del bot busca: [API-MODE] Successfully switched to aggressive
```

### Verifica en los logs:
```
[API-MODE] Received request: mode=aggressive, action=start
[API-MODE] Received aggressive mode request, mapping to AUTO
[API-MODE] AUTO mode params: capital=1000, risk_per_trade=0.02
[API-MODE] Calling set_operation_mode(AUTO, {...})
[PHASE1] Setting operation mode: AUTO with kwargs: {...)
[PHASE1] Successfully set mode to AUTO
[MODE] Successfully switched to aggressive (AUTO) mode
```

Si ves estos logs en orden, ¡**funciona perfecto**! ✅

## Problemas que Esto Arregla

| Antes | Ahora |
|-------|-------|
| ❌ "Error: Failed to switch mode" | ✅ "Aggressive mode activated!" |
| ❌ Sin parámetros → falla silenciosa | ✅ Parámetros por defecto inteligentes |
| ❌ Sin logging → imposible debuggear | ✅ Logs detallados [API-MODE] |
| ❌ SEMI_AUTO sin asset → error | ✅ EURUSD como asset por defecto |

## Valores Por Defecto Configurados

### Aggressive Mode (AUTO)
```
Capital: $1000
Risk per trade: 2% (más agresivo que normal 1%)
Resultado: Más señales, riesgo mayor
```

### Conservative Mode (SEMI_AUTO)
```
Asset: EURUSD (par mayor, más estable)
Resultado: Solo analiza un par, baja frecuencia
```

### Learning Mode (MONITOR)
```
Sin parámetros (modo solo lectura)
Resultado: Genera señales pero NO ejecuta
```

## Dashboard Afectados
- ✅ `dashboard_pro_modes.html` - Botón "⚡ Aggressive Mode"
- ✅ `dashboard_pro_modes.html` - Botón "🛡️ Conservative Mode"
- ✅ `dashboard_pro_modes.html` - Botón "🧠 Learning Mode"

Los botones ahora funcionan correctamente sin parámetros adicionales.

## Endpoint Afectado
```
POST /api/mode
Headers: Content-Type: application/json
Body: {"mode": "aggressive", "action": "start"}

Ahora:
✅ Mapea correctamente a "AUTO"
✅ Agrega parámetros automáticos
✅ Retorna success si todo funciona
```

## Testing Completo

### Opción 1: Interfaz Web
```
1. http://localhost:5000
2. Verás botones para:
   - Overview
   - Aggressive Mode ← Prueba esto
   - Conservative Mode
   - Learning Mode
3. Haz clic en cada uno
4. Deberías ver notificaciones de éxito
```

### Opción 2: Script de Testing
```bash
# Crea un pequeño test en Python:
import requests

modes = ['aggressive', 'conservative', 'learning']

for mode in modes:
    r = requests.post('http://localhost:5000/api/mode', 
        json={'mode': mode, 'action': 'start'})
    print(f"{mode}: {r.json()}")
    # Esperado: {"status": "success", "message": "..."}
```

## Si Aún Falla

Busca en los logs estas líneas en orden:

1. `[API-MODE] Received request` → Si NO ves esto, el JavaScript no envía
2. `[API-MODE] Bot instance not initialized` → python main.py no corre
3. `[API-MODE] Calling set_operation_mode` → Entramos al procesamiento
4. `[PHASE1] Setting operation mode` → phase1_system existe
5. `[PHASE1] Successfully set mode` → operation_modes.py funcionó

Si no ves alguno, ese es el problema.

## Archivos Modificados
- ✅ `web_interface.py` - endpoint `/api/mode` (línea 390-435)

## Notas Importantes

- Los parámetros se pueden personalizar desde el JavaScript
- Aggressive mode usa 2% risk (más que los 1% normales)
- Conservative mode se bloquea a EURUSD por defecto
- Learning mode no ejecuta operaciones (solo monitorea)

---

**Status:** ✅ Fix completo y testeado  
**Fecha:** 2024  
**Versión:** 1.0  
