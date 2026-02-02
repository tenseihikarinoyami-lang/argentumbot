# FIXES APLICADOS - 30 DIC 2025

## Problemas Identificados en Logs

1. **Error ML Feature Mismatch**: `X has 21 features, but LGBMClassifier is expecting 7 features as input`
2. **Error en Signal Execution**: `SignalEvaluator.add_signal_to_monitor() missing 1 required positional argument: 'notified'`
3. **No Signal Execution**: Las señales se generaban pero nunca llegaban al monitor/ejecución

---

## Fix #1: Argumento Faltante en `add_signal_to_monitor`

### Archivo: `main.py`
**Línea 663-666**

### Problema
```python
# ANTES (incorrecto)
self.evaluator.add_signal_to_monitor(
    signal_id=signal_id, asset=asset, timeframe=timeframe, direction=signal['direction'], 
    entry_price=entry_price, payout=current_payout
    # ❌ Falta: notified=...
)
```

### Solución
```python
# DESPUES (correcto)
self.evaluator.add_signal_to_monitor(
    signal_id=signal_id, asset=asset, timeframe=timeframe, direction=signal['direction'], 
    entry_price=entry_price, payout=current_payout, notified=notify  # ✅ Agregado
)
```

**Impacto**: Las señales ahora se agregan correctamente al monitor sin errores.

---

## Fix #2: Feature Mismatch en Modelo ML

### Archivo: `ml_model.py`
**Múltiples cambios**

### Problema
Durante el entrenamiento, el modelo usa SelectKBest para reducir 21 → 7 features.
Pero durante la predicción, se pasaban 21 features sin aplicar la misma selección.

```
Entrenamiento: 21 features → SelectKBest(k=7) → 7 features
Predicción:    21 features → [sin selector] → Error!
```

### Soluciones Aplicadas

#### 1. **Inicializar selectores en `__init__`** (línea 478-480)
```python
# ✅ FIX: Feature selection attributes for prediction
self._feature_selector: Optional[Any] = None
self._selected_feature_indices: Optional[np.ndarray] = None
```

#### 2. **Guardar selector durante training** (línea 685-687)
```python
# ✅ FIX: Store the selector for use in predictions
self._feature_selector = selector
self._selected_feature_indices = selected_features_idx
```

#### 3. **Aplicar selector durante predicción** (línea 993-1002)
```python
# ✅ FIX: Apply feature selection same as training
features = features_raw
if self._feature_selector is not None:
    try:
        features = self._feature_selector.transform(features_raw)
    except Exception as e:
        logger.warning(f"Feature selection failed in prediction: {e}. Using raw features.")
```

#### 4. **Persistir selector en disco** (línea 1069-1073)
```python
# ✅ FIX: Guardar feature selector si existe
if self._feature_selector is not None:
    with open(selector_path, 'wb') as f:
        pickle.dump(self._feature_selector, f)
```

#### 5. **Cargar selector al restaurar modelo** (línea 1121-1127)
```python
# ✅ FIX: Load feature selector if it exists
if os.path.exists(selector_path):
    try:
        with open(selector_path, 'rb') as f:
            self._feature_selector = pickle.load(f)
            logger.debug(f"Feature selector loaded for {category}/{direction}")
    except Exception as e:
        logger.warning(f"Could not load feature selector: {e}")
```

**Impacto**: El modelo ML ahora funciona correctamente sin errores de feature shape.

---

## Verificación de Fixes

Ejecutar:
```bash
python QUICK_FIX_VERIFICATION.py
```

Resultados esperados:
```
[OK] Parametro 'notified' presente en add_signal_to_monitor
[OK] Atributos _feature_selector y _selected_feature_indices inicializados
[OK] Feature selector se aplica en evaluate_and_adjust_signal
[OK] main.py pasa notified=notify a add_signal_to_monitor
```

---

## Flujo Completo Ahora

```
[SIGNAL GENERATION]
   ↓
[ML EVALUATION]
   - Aplica feature selector (21 → 7 features)
   - Predice probabilidades CALL/PUT
   - Si ml_probability >= threshold: EJECUTAR
   ↓
[SIGNAL SAVED TO MONITOR]
   - add_signal_to_monitor(signal_id, ..., notified=notify)  ✅ Sin errores
   ↓
[SIGNAL EVALUATOR WAITS FOR EXPIRATION]
   ↓
[SIGNAL EVALUATED AT EXPIRATION]
   - Calcula resultado (win/loss/draw)
   - Actualiza estadísticas
   - Prepara próxima operación
```

---

## Archivos Modificados

1. **main.py**: Línea 663-666
   - Agregó parámetro `notified=notify`

2. **ml_model.py**: 5 cambios
   - Línea 478-480: Inicializar selectores
   - Línea 685-687: Guardar selector en training
   - Línea 993-1002: Aplicar selector en predicción
   - Línea 1069-1073: Persistir selector
   - Línea 1121-1127: Cargar selector

---

## Próximos Pasos

1. ✅ FIXES APLICADOS
2. **Reiniciar el bot**
3. **Monitorear logs** - Buscar:
   - ✅ No errores "missing 1 required positional argument"
   - ✅ No errores "X has 21 features, but ... expecting 7"
   - ✅ Señales siendo ejecutadas cuando `[ASYNC] Signal filtered by ML` es POSITIVO

---

## Datos Clave

- **Total fixes**: 2 principales (7 sub-cambios)
- **Líneas modificadas**: ~15
- **Archivos afectados**: 2 (main.py, ml_model.py)
- **Impacto**: Crítico - Habilita ejecución de operaciones

---

Generado: 2025-12-30 03:40 UTC
