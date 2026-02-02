# FIX APLICADO: Botones ARRIBA/ABAJO de Quotex

## Cambios Realizados

### 1. trade_executor_auto_mode.py
- Actualizado `_click_trade_button()` para buscar "ARRIBA" en lugar de "CALL"
- Busca "ABAJO" en lugar de "PUT"
- Mantiene fallback a selectores CSS

**Cambios principales:**
```python
# Antes:
if (text === 'CALL' || text === 'PUT') { ... }

# Ahora:
quotex_text = "ARRIBA" if direction == "CALL" else "ABAJO"
if (text === 'ARRIBA' || text === 'ABAJO' || text === 'CALL' || text === 'PUT') { ... }
```

### 2. broker_capture.py
- Actualizado `_place_trade_async()` con JavaScript para buscar botones
- Primer método: Búsqueda de texto exacto ("ARRIBA"/"ABAJO")
- Segundo método: Búsqueda por clase/atributo (fallback)
- Tercer método: Búsqueda por texto parcial (fallback)

## Flujo de Ejecución Actual

```
Señal generada (CALL o PUT)
    ↓
execute_trade() llamado
    ↓
_click_trade_button(direction)
    ↓
JavaScript: Buscar botón con texto "ARRIBA" (si CALL) o "ABAJO" (si PUT)
    ↓
✓ Si encuentra → Click y return True
✓ Si no encuentra → Try CSS selectors
✓ Si aun no encuentra → Try keyboard shortcuts
    ↓
✓ Trade ejecutada → Active: 1/2 (éxito)
```

## Cómo Verificar

Después de reiniciar el bot, busca en los logs:

```
[AUTO-TRADE] OK Clicked CALL button (Method: text match: ARRIBA)
```

O para PUT:

```
[AUTO-TRADE] OK Clicked PUT button (Method: text match: ABAJO)
```

## Cambios en Selectores

Se añadieron búsquedas por:
- `'button[class*="arriba"]'` - Botones con clase "arriba"
- `'button[class*="abajo"]'` - Botones con clase "abajo"
- `'[role="button"][class*="arriba"]'` - Roles de botón con clase arriba
- `'[role="button"][class*="abajo"]'` - Roles de botón con clase abajo

## Archivos Modificados

1. **trade_executor_auto_mode.py** (línea 303)
   - Método _click_trade_button() completamente actualizado
   
2. **broker_capture.py** (línea 2193)
   - Método _place_trade_async() con nuevo JavaScript

## Próximos Pasos

1. Reinicia el bot: `python main.py`
2. Monitorea los logs
3. Confirma que ves:
   - `[AUTO-TRADE] OK Clicked CALL/PUT button`
   - `[OP-MANAGER] Active: 1/2` o `2/2`

## Si Aún No Funciona

Ejecuta diagnóstico para ver qué clases/atributos tienen realmente los botones:

```bash
python DIAGNOSE_QUOTEX_SELECTORS.py
```

Luego añade los nuevos selectores a los arrays en:
- `trade_executor_auto_mode.py` (línea 337-343)
- `broker_capture.py` (línea 2217-2226)
