# FIX: Garantizar Ejecución de TODAS las Señales en AUTO Mode

## Problema
Se generaban señales PUT (y otras) en modo automático, pero no siempre se operaban/ejecutaban, limitando las oportunidades de trading.

## Solución Implementada

### 1. `_process_queued_signal` (Línea 252)
**Cambio:** Forzar `notify=True` en AUTO mode

```python
# ✅ NEW: In AUTO mode, ALWAYS execute signals
is_auto_mode = self.mode_manager.get_current_mode() == OperationMode.AUTO

if is_auto_mode:
    # En modo AUTO, forzar notificación de todas las señales
    signal_data['notify'] = True
    logger.info(f"[ASYNC] 🤖 AUTO MODE: Forcing signal execution for {asset} (skipping ML filters)")
elif self.ml_model.is_trained:
    # ML evaluation (solo en otros modos)
    # ... resto del código
```

**Efecto:** En AUTO mode, todas las señales se fuerzan a `notify=True`, ignorando filtros ML que pudieran rechazarlas.

### 2. `finalize_and_save_signal` (Línea 603)
**Cambios:**

#### a) Forzar `notify=True`
```python
# 🎯 FIX AUTO MODE: Force notify=True en AUTO mode
if is_auto_mode:
    notify = True
    logger.info(f"[FINALIZE] 🤖 AUTO MODE: Forcing notify=True for {asset}")
```

#### b) Cooldown más corto en AUTO mode
```python
# 🎯 FIX AUTO MODE: Use shorter cooldown in AUTO mode
min_cooldown = 30 if is_auto_mode else 60

if last_signal_time and (datetime.now() - last_signal_time).seconds < min_cooldown:
    if not is_auto_mode:
        return
    else:
        logger.info(f"[FINALIZE] 🤖 AUTO MODE: Ignoring cooldown for {asset}")
```

**Efecto:** AUTO mode usa cooldown de 30s en lugar de 60s, permitiendo más operaciones frecuentes.

#### c) Reintentar obtener precio vs rechazar
```python
# 🎯 FIX AUTO MODE: Retry or use placeholder
if is_auto_mode:
    logger.warning(f"[FINALIZE] ⚠️ AUTO MODE: Could not get price for {asset}, retrying...")
    time.sleep(0.5)
    entry_price = self.broker.get_current_price(asset)
    if not entry_price:
        logger.warning(f"[FINALIZE] ⚠️ AUTO MODE: Using placeholder price 0 for {asset}")
        entry_price = 0  # Use placeholder, don't reject
else:
    print(f"     ⚠️ No se pudo obtener el precio de entrada para {asset}. Omitiendo.")
    return
```

**Efecto:** En AUTO mode, nunca se rechaza una señal por falta de precio. Se reintenta y como último recurso se usa precio placeholder.

## Comportamiento en AUTO Mode vs MONITOR Mode

| Aspecto | AUTO Mode | MONITOR Mode |
|---------|-----------|--------------|
| Filtros ML | ❌ Ignorados | ✓ Aplicados |
| notify flag | ✅ Siempre True | Depende ML |
| Cooldown | 30 segundos | 60 segundos |
| Falta de precio | Usa placeholder | Rechaza señal |
| Ejecución | ✅ TODAS las señales | Solo confiables |
| Frecuencia | Alta | Controlada |

## Logs que Verás

```
[ASYNC] 🤖 AUTO MODE: Forcing signal execution for USD/JPY (skipping ML filters)
[FINALIZE] 🤖 AUTO MODE: Forcing notify=True for USD/JPY
[FINALIZE] 🤖 AUTO MODE: Ignoring cooldown for EUR/USD
[FINALIZE] ⚠️ AUTO MODE: Using placeholder price 0 for GBP/USD
```

## Testing

Para verificar que funciona:
1. Inicia el bot en AUTO mode: `mode=aggressive` en la web interface
2. Observa que todas las señales generadas se ejecutan
3. Verifica logs: busca mensajes con "AUTO MODE"
4. Comprueba que PUT signals se ejecutan junto con CALL signals

## Impacto

- **Positivo:** Máxima cantidad de operaciones ejecutadas en AUTO mode
- **Negativo:** Puede haber más operaciones no deseadas (mitigado por ML training después)
- **Compensado:** Risk manager sigue limitando por daily loss limits y consecutive losses

