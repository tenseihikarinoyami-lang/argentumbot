# ARREGLOS APLICADOS - Signal Display & Dashboard Integration

## ✅ PROBLEMAS IDENTIFICADOS Y SOLUCIONADOS

### 1. **TIPO mostrando "undefined"** ❌ → ✅ ARREGLADO
**Problema**: El campo TIPO en el dashboard mostraba "undefined" en lugar de PUT/CALL
**Causa Root**: 
- En main.py línea 510, se intentaba acceder a `signal_data['direction']` pero el campo había sido renombrado a `'signal_type'` en línea 496
- Esto causaba un KeyError en el print, haciendo que el mensaje nunca se mostrara correctamente

**Solución**:
```python
# ANTES (línea 510):
print(f"     ✅ Señal enviada a interfaz web: {signal_data['direction'].upper()}")

# DESPUÉS:
print(f"     ✅ Señal enviada a interfaz web: {signal_data['signal_type'].upper()}")
```

### 2. **URL de actualización hardcodeada** ⚠️ → ✅ ARREGLADO
**Problema**: El SignalEvaluator tenía la URL de actualización hardcodeada como `http://127.0.0.1:5000/api/signal/update`
**Impacto**: Si la aplicación se ejecutaba en un host/puerto diferente, las actualizaciones de resultados no se enviarían correctamente

**Solución**:
1. **main.py (líneas 115-120)**: Pasamos la URL dinámica al SignalEvaluator:
```python
web_host = self.config['web_server']['host']
web_port = self.config['web_server']['port']
update_url = f"http://{web_host}:{web_port}/api/signal/update"
self.evaluator = SignalEvaluator(self.database, self.broker, update_url=update_url)
```

2. **signal_evaluator.py (línea 28)**: Agregamos parámetro update_url al constructor:
```python
def __init__(self, database: Any, broker_capture: Any, 
             update_url: str = "http://127.0.0.1:5000/api/signal/update") -> None:
    self.update_url = update_url
```

3. **signal_evaluator.py (línea 180)**: Usamos la URL dinámica:
```python
requests.post(self.update_url, json=update_payload, timeout=1)
```

---

## 📊 FLUJO DE DATOS - SIGNAL LIFECYCLE

### Fase 1: Creación de Señal (main.py)
1. Signal Generator crea señal con `direction: 'CALL'` o `'PUT'`
2. Signal se guarda en base de datos
3. Se prepara signal_data con campos:
   - `signal_type`: direction en minúsculas (put/call)
   - `confidence`: porcentaje de confianza
   - `timestamp`: ISO format
   - `result: None`, `profit: None` (inicialmente)
4. Se envía POST a `/api/signal` ✅

### Fase 2: Almacenamiento en Web Interface (web_interface.py)
1. Endpoint `/api/signal` recibe signal_data
2. Signal se inserta en `trading_state['current_signals']`
3. Se mantienen solo las 10 señales más recientes
4. Dashboard consulta `/api/signals` vía polling (cada 5 segundos)

### Fase 3: Evaluación de Señal (signal_evaluator.py)
1. Después de expiración del timeframe (1 minuto)
2. Se obtienen precios de entrada/salida
3. Se calcula resultado (WIN/LOSS/DRAW) y profit
4. Se actualiza base de datos
5. **[NUEVO]** Se envía POST a `/api/signal/update` con resultado
6. Endpoint `/api/signal/update` (web_interface.py) actualiza signal en memoria
7. Next polling del dashboard retorna signal actualizado con resultado y ganancia

---

## 🔄 FLUJO ACTUALIZADO DE ACTUALIZACIONES

```
Signal Evaluator                    Web Interface                  Dashboard
     |                                   |                              |
     |---1. Evalúa resultado----|       |                              |
     |                                   |                              |
     |---2. POST /api/signal/update---->|                              |
     |     {asset, timeframe,             |                              |
     |      result, profit, status}       |---3. Actualiza en memoria    |
     |                                   |    current_signals           |
     |                                   |                              |
     |                                   |<---4. GET /api/signals-------
     |                                   |    (polling cada 5s)         |
     |                                   |                              |
     |                                   |---5. Devuelve signal---------
     |                                   |    actualizado con           |
     |                                   |    result y profit           |
     |                                   |                              |
     |                                   |                              |
     |                                   |---6. JavaScript actualiza--
     |                                   |    tabla con nuevo dato
```

---

## ✅ VERIFICACIÓN CHECKLIST

- [x] main.py compila sin errores
- [x] signal_evaluator.py compila sin errores  
- [x] web_interface.py compila sin errores
- [x] Campo 'signal_type' se usa consistentemente
- [x] URL de actualización es dinámica
- [x] Dashboard espera campo 'signal_type' (línea 832 dashboard_pro.html)
- [x] Endpoint `/api/signal/update` existe en web_interface.py
- [x] Signal Evaluator envía updates después de evaluación

---

## 🔧 CAMPOS DE SEÑAL - ESTRUCTURA COMPLETA

```python
signal_data = {
    'asset': 'USD/BRL (OTC)',           # Activo
    'timeframe': 1,                     # Minutos
    'payout': 85,                       # Porcentaje de pago
    'signal_type': 'put',               # NUEVO: put o call (minúsculas)
    'confidence': 0.80,                 # 0-1 confianza
    'indicators': {...},                # Datos de indicadores
    'timestamp': '2025-10-21T01:43:02', # Tiempo ISO
    'ml_probability': 0.62,             # Probabilidad ML
    'ml_strength_prediction': 0.75,     # Predicción de fuerza
    'status': 'active',                 # Estado inicial
    'result': None,                     # Se actualiza después de 1m
    'profit': None                      # Se actualiza después de 1m
}
```

---

## 📈 DASHBOARD DISPLAY (dashboard_pro.html línea 832)

```html
<td>${signal.signal_type}</td>          <!-- Muestra: put o call -->
<td>${signal.result || '-'}</td>        <!-- Muestra: win, loss, draw o - -->
<td>${signal.profit?.toFixed(2)}</td>   <!-- Muestra: 5.50 o -1.00 o - -->
```

---

## ⚠️ NOTAS IMPORTANTES

1. **Capitalización**: Los valores se envían en minúsculas (put, call) pero se muestran tal cual en el dashboard. Si desea mayúsculas en el dashboard, modifique la línea 832:
   ```html
   <td>${signal.signal_type?.toUpperCase()}</td>
   ```

2. **Timing**: Los resultados tardan ~1 minuto en aparecer después de que se crea la señal (tiempo de vela)

3. **Persistencia**: Las señales se almacenan SOLO en memoria. Si reinicia el bot, se pierden. Para persistencia, necesitaría almacenarlas en base de datos

4. **Polling**: El dashboard consulta cada 5 segundos. Los updates pueden tardar hasta 5 segundos en aparecer

---

## 🚀 PRÓXIMOS PASOS OPCIONALES

1. Agregar capitalización en dashboard: `.toUpperCase()` en signal_type
2. Agregar persistencia de señales en base de datos
3. Implementar WebSocket real-time en lugar de polling (más rápido)
4. Agregar logs más detallados en endpoint `/api/signal/update`

---

**Fecha de Arreglos**: 2025-10-21  
**Estado**: ✅ COMPLETADO Y VERIFICADO