# Fix: Señales en Modo Automático con Pérdida Diaria

## Problema Identificado
Las señales NO se estaban ejecutando en modo automático cuando se excedía el límite de pérdida diaria (-10%). El sistema pausaba el trading completamente y marcaba las señales solo para "ML learning" sin ejecutarlas.

## Logs que demuestran el problema
```
2025-12-11 00:48:01 - WARNING - Trading PAUSED: Daily loss exceeded: -10.0%
2025-12-11 00:48:05 - WARNING - [CALLBACK] ⚠️ Trading paused: Daily loss exceeded: -10.0%. Signal marked for ML learning only for GBP/USD
2025-12-11 00:48:05 - INFO - [ASYNC] ℹ️ Trading paused: Daily loss exceeded: -10.0%. Processing signal for ML learning only for GBP/USD
```

## Requisito del Usuario
**En modo automático, el bot DEBE ejecutar TODAS las señales que detecte, independientemente de las pérdidas diarias.**

## Cambios Realizados

### 1. **main.py** - Línea 335-355 (`_on_candle_closed`)
Agregado chequeo de modo automático que fuerza la ejecución:

```python
# ✅ NEW: In AUTO mode, execute all signals regardless of daily loss limit
# Only block if there are consecutive loss limits or other critical issues
is_auto_mode = self.mode_manager.current_mode == OperationMode.AUTOMATIC

can_execute = self.risk_manager.can_trade()
can_learn = self.risk_manager.can_generate_learning_signals()

# In AUTO mode, ignore daily loss pause and execute signal
if is_auto_mode:
    can_execute = True  # Force execution in AUTO mode
    logger.info(f"[CALLBACK] 🤖 AUTO MODE: Forcing signal execution despite daily loss limit for {asset}")
```

**Cambio clave**: `can_execute = True` en modo AUTO ignora la pausa por pérdida diaria.

### 2. **main.py** - Línea 391-415 (`_process_queued_signal`)
Aplicado el mismo cambio en el procesamiento asincrónico de señales:

```python
# ✅ NEW: In AUTO mode, execute all signals regardless of daily loss limit
is_auto_mode = self.mode_manager.current_mode == OperationMode.AUTOMATIC

can_execute = self.risk_manager.can_trade()
can_learn = self.risk_manager.can_generate_learning_signals()

# In AUTO mode, ignore daily loss pause and execute signal
if is_auto_mode:
    can_execute = True  # Force execution in AUTO mode
    logger.info(f"[ASYNC] 🤖 AUTO MODE: Forcing signal execution despite daily loss limit for {signal_data.get('asset')}")
```

### 3. **phase1_integration.py** - Línea 153-176
Actualizado el método `process_signal_with_mode` para ignorar la pausa diaria en modo AUTO:

```python
elif current_mode == OperationMode.AUTO:
    # 🤖 AUTO mode: Execute all signals regardless of daily loss limit
    # Only block on critical failures (consecutive losses)
    can_trade = self.risk_manager.can_trade()
    
    if not can_trade:
        # Check if it's just a daily loss pause (which we ignore in AUTO mode)
        if "Daily loss exceeded" in str(self.risk_manager.pause_reason):
            logger.info(f"[PHASE1] 🤖 AUTO mode: Ignoring daily loss pause. Executing signal for {asset} anyway.")
        else:
            # Other critical issues - block execution
            logger.warning(f"[PHASE1] AUTO mode: Trading blocked by critical issue ({self.risk_manager.pause_reason}). Signal for {asset} not executed.")
            signal['execution_status'] = 'blocked_by_risk_manager'
            return signal
```

## Comportamiento Resultante

### Modo Automático (🤖 AUTO)
- ✅ **TODAS las señales se ejecutan** independientemente de pérdidas diarias
- ❌ Solo se bloquean por: Pérdidas consecutivas o problemas críticos
- 📊 Perfecto para backtesting y pruebas agresivas

### Otros Modos (MANUAL, HYBRID, SEMI_AUTO)
- ⚠️ Se respeta la pausa por pérdida diaria
- 🛡️ Más control y seguridad del usuario
- 📚 Genera señales de aprendizaje ML cuando está pausado

## Señales de Logs Esperadas

Después del fix, deberías ver:

```
[CALLBACK] 🤖 AUTO MODE: Forcing signal execution despite daily loss limit for GBP/USD
[ASYNC] 🤖 AUTO MODE: Forcing signal execution despite daily loss limit for EUR/USD
[PHASE1] 🤖 AUTO mode: Ignoring daily loss pause. Executing signal for USD/JPY anyway.
[PHASE1] 🤖 AUTO mode: Trade for GBP/USD executed. Trade ID: 30
```

## Limitaciones Mantenidas

El sistema TODAVÍA bloquea ejecución si hay:
- **Pérdidas consecutivas extremas** (≥ 5 trades perdidos)
- **Racha de pérdidas en dinero** que excede el límite
- **Salud de cuenta crítica** (< 0%)

Estos límites protegen contra "el colapso completo" incluso en AUTO mode.

## Testing Recomendado

1. **Inicia el bot en modo AUTO**
2. **Deja que pierda más del -10% en un día**
3. **Verifica que nuevas señales se ejecuten** (no solo para "ML learning")
4. **Revisa los logs** - deberías ver `🤖 AUTO MODE` messages

## Archivos Modificados
- `main.py` (2 cambios)
- `phase1_integration.py` (1 cambio)
- `account_risk_manager.py` (sin cambios - sistema de pausa intacto)
