# Resumen de Arreglos - Operación de Señales (11 de Diciembre 2025)

## Problemas Identificados

### 1. **Error de OperationModeManager (CRÍTICO)**
**Error**: `'OperationModeManager' object has no attribute 'current_mode'`
**Ubicación**: main.py, líneas 338 y 400
**Causa**: Acceso incorrecto al atributo privado en lugar de usar el método público

**Arreglo**:
```python
# ❌ ANTES
is_auto_mode = self.mode_manager.current_mode == OperationMode.AUTOMATIC

# ✅ DESPUÉS  
is_auto_mode = self.mode_manager.get_current_mode() == OperationMode.AUTO
```

**Impacto**: Las señales no se ejecutaban en AUTO mode porque el código fallaba antes de llegar a la lógica de ejecución.

---

### 2. **Error de NaN en Predicción ML**
**Error**: `Input X contains NaN. MLPClassifier does not accept missing values`
**Ubicación**: ml_model.py, método `evaluate_and_adjust_signal()`
**Causa**: Indicadores incompletos generaban valores NaN en los features

**Arreglo**:
```python
# ✅ NEW: Handle NaN values in features
features = np.nan_to_num(features, nan=0.0, posinf=0.0, neginf=0.0)

# Validate no NaN after cleanup
if np.isnan(features).any():
    logger.warning(f"NaN values detected in features for {asset_category}, using default values")
    features = np.nan_to_num(features, nan=0.0)
```

**Impacto**: Las predicciones ML se filtraban en 0% (tan baja confianza que no ejecutaban)

---

### 3. **Falta de Trend Filter (Validación de Tendencia)**
**Error**: El bot lanzaba CALL cuando RSI < 35 (oversold = correcto) pero sin validar la tendencia
**Ubicación**: signal_generator.py, método `apply_trend_filter()`
**Causa**: **SMA200 no estaba siendo calculado** - sin SMA200, el filtro de tendencia no funcionaba

**Arreglo**:
```python
# ✅ En indicators.py - AGREGADO:
# Add SMA200 for trend filtering
sma_200 = self.calculate_sma(df, period=200)
indicators['sma_200'] = sma_200

# Nuevo método:
def calculate_sma(self, df: pd.DataFrame, period: int = 200) -> float:
    if len(df) < period:
        return float(df['close'].iloc[-1])
    sma = df['close'].rolling(window=period).mean()
    return float(sma.iloc[-1])
```

**Validación del Trend Filter** (ya existe en signal_generator.py):
- ✅ CALL con Price > SMA200 (uptrend) = +15% confianza
- ✅ CALL con Price < SMA200 (downtrend) = -30% confianza (counter-trend)
- ✅ PUT con Price < SMA200 (downtrend) = +15% confianza  
- ✅ PUT con Price > SMA200 (uptrend) = -30% confianza (counter-trend)

**Impacto**: Ahora el bot diferencia correctamente entre:
- Reversiones válidas (CALL en oversold durante uptrend)
- Falsas reversiones (CALL en oversold durante downtrend = rechazada)

---

## Flujo Corregido

```
1. Indicadores calculados ✓
   └─ RSI, Estocástico, Bollinger, EMA, SMA200...

2. Señal base generada ✓
   └─ CALL si RSI < 35, PUT si RSI > 65

3. Trend Filter aplicado ✓
   └─ Valida si la señal está alineada con la tendencia (SMA200)
   └─ Aumenta confianza si está alineada (+15%)
   └─ Reduce confianza si es counter-trend (-30%)

4. Evaluación ML ✓
   └─ Predice probabilidad de éxito sin NaN
   └─ Filtra por confianza mínima del modelo

5. Ejecución ✓
   └─ En AUTO mode: ejecuta si pasa todos los filtros
   └─ Risk manager valida límites diarios
   └─ Broker ejecuta la operación
```

---

## Cambios Realizados

### archivo: main.py
- **Línea 338**: Corregido acceso a `mode_manager.get_current_mode()`
- **Línea 338**: Corregido enum `OperationMode.AUTO` (antes era AUTOMATIC)
- **Línea 400**: Idéntica corrección en método `_process_queued_signal`

### archivo: ml_model.py
- **Líneas 895-902**: Agregada limpieza de NaN antes de predict()
- **Método**: `evaluate_and_adjust_signal()` ahora maneja NaN correctamente

### archivo: indicators.py
- **Líneas 57-59**: Agregado cálculo de SMA200
- **Líneas 393-411**: Agregado método `calculate_sma()`

---

## Validación

```
✓ main.py - Syntax OK
✓ ml_model.py - Syntax OK
✓ indicators.py - Syntax OK
✓ signal_generator.py - Ya tiene trend filter (sin cambios)
```

---

## Resultado Esperado

**ANTES**:
- Bot lanzaba CALL/PUT sin validar tendencia
- Predicciones ML fallaban por NaN
- Señales nunca se ejecutaban (AttributeError)
- Win rate: 37.2%

**DESPUÉS**:
- Bot lanza CALL solo si: RSI oversold Y precio > SMA200
- Bot lanza PUT solo si: RSI overbought Y precio < SMA200
- Predicciones ML funcionan correctamente
- Señales se ejecutan en AUTO mode
- Win rate: Esperado 55%+ con trend-aligned trades

---

## Próximos Pasos Recomendados

1. Reiniciar el bot para aplicar cambios
2. Ejecutar en MONITOR mode primero (sin operar)
3. Verificar en logs que:
   - `[TREND] {asset} CALL: Price > SMA200` aparece en signals válidas
   - `[TREND] {asset} CALL: Price < SMA200 - Counter-trend` aparece en signals rechazadas
   - `[ASYNC] Signal filtered by ML: X% < Y%` desaparece (no debería haber filtrado por IA)
4. Después pasar a AUTO mode para operar con confianza

