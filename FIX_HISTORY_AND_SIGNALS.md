# FIX: Problemas de Historial No se Actualiza y Solo CALL Signals

## Problema 1: Historial Cacheado en 118 Trades

**Ubicación**: `web_interface.py` línea 1069
```python
trades = bot.database.get_trade_executions(asset=asset, status=status, limit=limit)
```

**Causa**: El método `get_trade_executions()` está consultando de la base de datos pero parece cacheado o hay un problema en cómo se guardan nuevos trades.

**Solución**:
1. Verificar que `history_tracker.save_trade_execution()` se está llamando correctamente
2. Asegurar que los trades nuevos se guardan en `timeseries.db` (tabla `trade_executions`)
3. El endpoint debe consultar `history_tracker` directamente, no `database`

## Problema 2: Solo CALL Signals, No PUT

**Ubicación**: `signal_generator.py` línea 446-456

**Código Problemático**:
```python
# ✅ CRITICAL FIX: Use SYMMETRICAL RSI thresholds (50 as neutral point)
if bullish_confirmations >= min_confirmations and rsi_value > 50:
    return 'CALL', bullish_confirmations

# PUT signal requires bearish setup AND bearish RSI
if bearish_confirmations >= min_confirmations and rsi_value < 50:
    return 'PUT', bearish_confirmations
```

**Causa Probable**:
1. Los indicadores pueden estar retornando RSI > 50 más frecuentemente
2. Las confirmaciones bullish se generan más que las bearish
3. Hay un sesgo en los indicadores EMA9 > EMA21 siempre siendo verdadero

**Debug Requerido**:
- Verificar valores reales de RSI, EMA9, EMA21, MACD en tiempo real
- Verificar count de bullish_confirmations vs bearish_confirmations
- Verificar si hay problema en los cálculos de indicadores

## Implementación del Fix

### Fix 1: Endpoint de Historial Actualizado
Cambiar `/api/trades_history` para consultar `HistoryTracker` directamente.

### Fix 2: Generar Más PUT Signals
- Reducir umbral de RSI de 50 a 45 para PUT (más sensible a bajadas)
- Agregar fallback de reversión de media cuando no hay confirmaciones
- Forzar paridad en generación de CALL vs PUT
