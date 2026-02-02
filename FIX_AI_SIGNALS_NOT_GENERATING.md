# FIX: La IA No Está Generando Señales

## Problema Identificado

```
[AI-GEN] DataFrame vacío para CAD/CHF (OTC)
```

La IA recibe un DataFrame vacío o inválido porque:
1. **No se pasa el dataframe** desde `_on_candle_closed()` al generador de señales
2. **El monitor cambia de activo muy rápido** (cada 2-5 segundos), sin dar tiempo para analizar velas

## Solución: 3 Cambios Necesarios

---

## PASO 1: Modificar main.py para pasar el DataFrame

En `main.py`, busca la línea ~268 en el método `_on_candle_closed()`:

### ANTES:
```python
signal = self.signal_generator.generate_signal(asset, indicators_1m, is_otc, aggressive_mode=True)
```

### DESPUÉS:
```python
signal = self.signal_generator.generate_signal(
    asset, 
    indicators_1m, 
    is_otc, 
    aggressive_mode=True,
    dataframe=df_1m  # ← AGREGAR ESTA LÍNEA
)
```

---

## PASO 2: Aumentar Tiempo Entre Cambios de Activos

En `main.py`, busca el archivo `real_time_monitor.py` (o revisa dónde se cambian los activos).

Necesitas que el monitor espere **30-60 segundos** entre cambios de activo, no cada 2-5 segundos.

### Opción A: Editar config.json
```json
{
  "monitor_settings": {
    "asset_rotation_seconds": 60,
    "min_time_per_asset": 60
  }
}
```

### Opción B: Editar real_time_monitor.py
Busca el método que cambia de activo y aumenta el delay:
```python
# Cambiar de:
time.sleep(2)  # 2 segundos

# A:
time.sleep(30)  # 30 segundos MÍNIMO
```

---

## PASO 3: Aumentar Número de Velas para Análisis

En `main.py`, línea ~250, busca:
```python
if len(df_1m) < 20:
```

Cámbialo a:
```python
if len(df_1m) < 50:  # Aumentar de 20 a 50 velas mínimo
```

---

## Verificación Rápida

Después de estos cambios, deberías ver:

✅ **ANTES** (Problema):
```
[CALLBACK] Dataframe from callback: True (len=865)
[AI-GEN] DataFrame vacío para CAD/CHF (OTC)  ← AQUÍ FALLA
```

✅ **DESPUÉS** (Funciona):
```
[CALLBACK] Dataframe from callback: True (len=865)
[AI-GEN] Generando señal para CAD/CHF (OTC) con IA avanzada...
[AI-GEN] ✓ Señal generada para CAD/CHF: DIR=CALL CONF=71%
```

---

## Script de Corrección Automática

Si prefieres que lo haga automáticamente, ejecuta:

```bash
python fix_ai_signal_generation.py
```

(Te lo crearé si lo necesitas)

---

## Explicación Técnica

### ¿Por qué falla la IA?

1. **DataFrame NULL**: El método `generate_signal()` en `AIEnhancedSignalGenerator` no recibe el DataFrame porque `_on_candle_closed()` no lo pasa en los kwargs.

2. **Cambios demasiado rápidos**: Aunque se pasara el DataFrame, si el monitor cambia cada 2 segundos, la IA nunca ve velas completas para analizar patrones.

### ¿Por qué esto arregla?

1. **Pasar DataFrame**: Ahora la IA tiene acceso a todos los datos OHLCV (open, high, low, close).

2. **Esperar 30-60 segundos**: Da tiempo suficiente para que:
   - Se formen 30-60 velas de 1 minuto
   - Los patrones sean claros
   - Los indicadores tengan valores significativos
   - La IA pueda analizar correctamente

---

## Configuración Recomendada Completa

En `config.json`, agrega:

```json
{
  "broker": "quotex",
  "timeframes": [1, 5],
  "monitor_settings": {
    "asset_rotation_seconds": 60,
    "min_time_per_asset": 60,
    "min_candles_before_signal": 50
  },
  "ml_settings": {
    "min_confidence": 0.60,
    "min_ml_win_probability": 0.60
  },
  "ai_settings": {
    "advanced_mode": true,
    "pattern_detection": true
  }
}
```

---

## Testing Rápido

Después de los cambios:

```bash
# 1. Iniciar bot
python run_bot_with_advanced_ai.py

# 2. Ver si hay señales en los primeros 60 segundos
# Deberías ver:
# [AI-GEN] ✓ Señal generada para EUR/USD: DIR=CALL CONF=68%
# [CALLBACK] ✓ Signal generated! Confidence: 68%
# ✅ SEÑAL ENVIADA: EUR/USD - CALL (1min)
```

---

## Línea de Tiempo Esperada

```
T=0s:  Bot inicia, selecciona EUR/USD
T=1-30s: Acumula velas, analiza patrones
T=30s: ✓ PRIMERA SEÑAL GENERADA
T=60s: Cambia a GBP/USD
T=90s: ✓ SEGUNDA SEÑAL GENERADA
...y así sucesivamente
```

---

## Si Aún No Funciona

1. **Verificar que el DataFrame llegue**:
   ```python
   logger.info(f"[DEBUG] DataFrame type: {type(df_1m)}, len: {len(df_1m) if df_1m is not None else 'None'}")
   ```

2. **Verificar que los indicadores sean válidos**:
   ```python
   logger.info(f"[DEBUG] Indicators: {indicators_1m.keys()}")
   ```

3. **Reducir threshold de confianza temporalmente**:
   ```json
   "min_confidence": 0.55
   ```

---

## Resumen de Cambios

| Elemento | Cambio | Por Qué |
|----------|--------|--------|
| DataFrame | Pasar en kwargs a `generate_signal()` | IA necesita acceso a datos |
| Rotación | Aumentar a 60 segundos | Tiempo para analizar patrones |
| Velas Mínimas | Aumentar a 50 | Mejor análisis de indicadores |
| Confianza | Bajar a 0.60 | Más tolerante inicialmente |

---

**Status**: Listo para aplicar

Aplica estos 3 cambios y la IA debería empezar a generar señales normalmente.
