# Fix: Error en Cambio de Modo - "Failed to switch mode"

## Problema
La interfaz web muestra el error **"Failed to switch mode"** cuando intentas cambiar el modo de operación (Monitor, Semi Auto, Automático, Híbrido).

## Causa
El error se debía a:
1. **Falta de validación** de los parámetros en la interfaz web
2. **Falta de logging detallado** para diagnosticar dónde fallaba exactamente
3. **Manejo incompleto de errores** en el lado del cliente

## Soluciones Aplicadas

### 1. **web_interface.py** - Endpoint `/api/set_mode`
✅ **Añadido**:
- Validación explícita del modo antes de procesarlo
- Logging detallado en cada paso del proceso
- Mejor manejo de excepciones con información completa
- Validación de que `phase1_system` existe

**Cambios**:
```python
# ANTES
success = bot.phase1_system.set_operation_mode(mode, **kwargs)
if success:
    return jsonify({'status': 'success', ...}), 200
else:
    return jsonify({'status': 'error', 'message': 'Failed to switch mode'}), 400

# AHORA
# 1. Valida que mode es válido
# 2. Loguea cada paso
# 3. Da mensajes de error específicos
# 4. Valida parámetros obligatorios
```

### 2. **phase1_integration.py** - Método `set_operation_mode()`
✅ **Mejorado**:
- Validación explícita del string de modo
- Logging más detallado de cada paso
- Manejo seguro del `real_time_monitor` (verifica que exista)
- Mensajes de error con los modos válidos

### 3. **HTML/JavaScript** - Función `confirmModeSwitch()`
✅ **Corregido**:
- Validación de campos HTML antes de procesarlos
- Manejo de valores NaN en capital y risk
- Validación de que SEMI_AUTO tiene un activo
- Mejor manejo de errores de red
- Feedback visual al usuario (alertas con detalles)
- Logs en consola para debugging

## Cómo Testear

### Opción 1: Usando el Script de Test
```bash
python TEST_MODE_SWITCH.py
```

O con URL específica:
```bash
python TEST_MODE_SWITCH.py http://127.0.0.1:5000
```

### Opción 2: Manualmente desde la Web
1. Abre http://localhost:5000 en el navegador
2. Ve a "Modos de Operación"
3. Haz clic en un modo (ej: "Automático")
4. Completa los parámetros:
   - Capital: 1000
   - Riesgo: 1
5. Haz clic en "Confirmar"
6. Verifica los logs del bot

### Opción 3: Desde la Consola JavaScript
```javascript
// Abre DevTools (F12) y corre:
fetch('/api/set_mode', {
    method: 'POST',
    headers: {'Content-Type': 'application/json'},
    body: JSON.stringify({
        mode: 'AUTO',
        capital: 1000,
        risk_per_trade: 0.01
    })
}).then(r => r.json()).then(d => console.log(d));
```

## Qué Buscar en los Logs

Si algo falla, busca estos mensajes en los logs del bot:

```
[API] Received set_mode request: mode=AUTO, data={...}
[API] Calling phase1_system.set_operation_mode(...)
[PHASE1] Setting operation mode: AUTO with kwargs: {...}
[PHASE1] Successfully set mode to AUTO
```

### Si Ves Estos Errores

**"Bot not initialized"**
→ El bot no ha sido iniciado, ejecuta `python main.py` primero

**"Phase1 system not initialized"**
→ El sistema Phase1 no existe en el bot, verifica `main.py`

**"Invalid mode: XXX"**
→ El modo no es válido, usa: MONITOR, SEMI_AUTO, AUTO, HYBRID

**"Failed to switch mode - set_operation_mode returned False"**
→ Busca logs de `[PHASE1]` para ver por qué falló

## Archivos Modificados
- ✅ `web_interface.py` (línea 405-450)
- ✅ `phase1_integration.py` (línea 45-91)
- ✅ JavaScript en `web_interface.py` (línea 270-332)

## Próximos Pasos si Sigue Fallando

1. **Corre el script de test:**
   ```bash
   python TEST_MODE_SWITCH.py http://localhost:5000
   ```

2. **Revisa logs del bot:**
   ```bash
   tail -50 bot_live_output.txt | grep -i "phase1\|api\|mode"
   ```

3. **Abre DevTools (F12) en el navegador** y revisa:
   - Tab "Network" → Request a `/api/set_mode`
   - Tab "Console" → Mensajes de JavaScript

4. **Si los logs no muestran nada:**
   → El bot no está corriendo, ejecuta: `python main.py`

## Testing Rápido (3 minutos)

```
1. python main.py
2. En otra terminal: python TEST_MODE_SWITCH.py
3. En navegador: http://localhost:5000
4. Intenta cambiar a cada modo
5. Verifica que los logs del bot muestren "[PHASE1] Successfully set mode"
```

Si el test pasa pero la web falla, es un problema de JS - limpia cache (Ctrl+F5).
