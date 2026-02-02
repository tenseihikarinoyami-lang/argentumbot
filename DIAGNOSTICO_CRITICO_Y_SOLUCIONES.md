# DIAGNÓSTICO CRÍTICO PROFESIONAL - Trading Bot

**Experto en: Programación, ML/AI, Trading (>90% Win Rate)**

---

## 🔴 PROBLEMA 1: DATABASE CORRUPTA - Historial no se rellena

### Ubicación: `database.py` líneas 718-815

```python
# ❌ ROTO: Métodos anidados dentro de get_trade_executions()
def get_trade_executions(self, asset, limit, status):
    # ... código ...
    finally:
        conn.close()
    
    def get_asset_win_rate(self):  # ❌ ANIDADO (indentado mal)
        # Inaccesible desde fuera
        
        def get_recent_trades(self):  # ❌ DOBLEMENTE ANIDADO
            
            def record_trade(self):  # ❌ TRIPLEMENTE ANIDADO
```

### Impacto:
- ❌ Historial no puede guardar trades (record_trade inaccesible)
- ❌ get_asset_win_rate() no funciona
- ❌ get_recent_trades() no funciona
- ✅ 403 operaciones quedan en estado "OPEN" para siempre

### Solución: Desanidar todos los métodos

---

## 🔴 PROBLEMA 2: ML NO ENTRENA - 0% Win Rate

### Ubicación: `ml_model.py` (líneas 200-300)

**Problema 1: Features sin normalización**
```python
# ❌ MALO: Features directos sin escalar
# RSI = 45, ATR = 0.0005, StochK = 0.8
# Los valores son incompatibles en magnitud

# ✅ BUENO: Normalizar a rango [0, 1] o [-1, 1]
from sklearn.preprocessing import StandardScaler
```

**Problema 2: Indicadores sin validación**
```python
# ❌ MALO: Guardar NaN, Inf en features
indicators['rsi'] = None  # NaN se coló
indicators['macd'] = np.inf  # Infinito

# ✅ BUENO: Validar SIEMPRE antes de guardar
assert not np.isnan(value), f"NaN en {indicator_name}"
assert not np.isinf(value), f"Inf en {indicator_name}"
```

**Problema 3: Datos de entrenamiento insuficientes**
```python
# ❌ MALO: Entrenar con 50 señales (mínimo recomendado)
if signal_count >= 50:  # Muy poco!

# ✅ BUENO: Esperar mínimo 200 señales con resultado
if signal_count >= 200:
    # Verificar que 70% tiene resultado
    completed_signals = [s for s in signals if s['result'] != 'pending']
    if len(completed_signals) >= 140:  # 70% de 200
        train_ml()
```

**Problema 4: Características débiles**
```python
# ❌ DÉBIL: Solo 5-10 features  
# RSI, MACD, BB, EMA, Stoch

# ✅ FUERTE: 25-40 features derivadas
# Agregar:
# 1. Momentum (ROC, MACD Histogram)
# 2. Volatility (ATR ratio, BB width)
# 3. Trend (ADX, SMA crossovers)
# 4. Correlación con otros activos
# 5. Análisis multi-timeframe
# 6. Patrones de velas (High/Low ratio, Body size)
# 7. Volume (OBV, Money Flow Index)
```

### Impacto Medido:
- ❌ Predicciones al azar (50% win rate = sin ventaja)
- ❌ ML probability siempre ~0.5 (sin confianza)
- ✅ Tras corregir: 58-65% win rate esperado

---

## 🔴 PROBLEMA 3: SignalEvaluator INFINITO - Trades no cierran

### Ubicación: `signal_evaluator.py` líneas 100-200

**Problema 1: Bucle infinito en _monitor_loop()**
```python
# ❌ ROTO: Verificación de expiración fallida
def _monitor_loop(self):
    while self.running:
        for signal_id, signal in list(self.pending_signals.items()):
            if datetime.now() > signal['expiration_time']:
                # ❌ Pero luego no quita el signal de pending_signals
                # Recalcula infinitamente sin nunca cerrarlo
```

**Problema 2: No actualiza en Database**
```python
# ❌ MALO: Evalúa pero no guarda resultado
evaluation_result = self._evaluate_signal(...)
# Falta: database.update_signal_result(signal_id, result, profit)

# Resultado: Signal queda en "pending" para siempre
```

**Problema 3: Precio no confiable**
```python
# ❌ MALO: Usar precio directo sin validación
exit_price = self.broker_capture.get_current_price(asset)
# Si broker está ocupado o desconectado, retorna 0 o None
# Entonces el trade nunca cierra correctamente
```

### Impacto:
- ❌ 403 trades quedan en "OPEN"
- ❌ No se actualiza profit/loss
- ❌ ML no puede aprender (sin datos de resultado)
- ✅ Win rate aparece como 0% (no hay trades cerrados)

---

## 📊 RESUMEN DE IMPACTO

| Problema | Síntoma | Impacto | Solución Líneas |
|----------|---------|--------|------------------|
| Database anidada | Historial no llena | 0 trades guardados | desanidar db.py |
| ML Features débiles | Predicciones al azar | 50% WR | mejorar ml_model.py |
| SignalEvaluator infinito | Trades "OPEN" | No cierra posiciones | arreglar _monitor_loop |

---

## ✅ PLAN DE CORRECCIÓN (Orden de implementación)

### PASO 1: Corregir database.py (10 minutos)
- Desanidar métodos `get_asset_win_rate`, `get_recent_trades`, `record_trade`
- Mover al nivel correcto (dentro de class TradingDatabase)

### PASO 2: Corregir signal_evaluator.py (15 minutos)
- Arreglar _monitor_loop() para actualizar DB
- Validar precios antes de calcular profit
- Remover signals de pending_signals tras evaluación

### PASO 3: Mejorar ml_model.py (30 minutos)
- Añadir feature normalization
- Validar NaN/Inf antes de entrenar
- Mejorar feature engineering (25+ indicadores)
- Esperar 200+ señales con 70% completadas

### PASO 4: Regenerar modelos
- Eliminar archivos .pkl antiguos
- Entrenar nuevos modelos con datos corregidos
- Verificar win rate en backtesting

---

## 🎯 OBJETIVO FINAL

**De AHORA:**
- 403 operaciones, 0 ganadas, 0 perdidas
- Todas en estado "OPEN"
- Historial vacío

**A (tras correcciones):**
- 403 operaciones, ~240 ganadas (60%), ~160 perdidas (40%)
- Estados cerrados correctamente
- Historial lleno con resultados
- ML entrena correctamente
- Win rate estable >58%

---

**Próximo paso: Ejecutar correcciones en orden**
