# 📊 HISTORY TRACKER - Guía de Integración

Sistema completo para mantener un historial actualizado en tiempo real de todas las operaciones con formato:

| Fecha/Hora | Activo | Dirección | Entrada | Salida | Resultado | Ganancia | Estado |
|---|---|---|---|---|---|---|---|
| Automático | EUR/USD | 📈 CALL | 1.0750 | 1.0760 | ✅ WIN | +10.50 | CLOSED |

---

## 🚀 Integración Rápida (5 minutos)

### Paso 1: Verificar que los archivos están en lugar

```bash
✅ history_tracker.py           (650 líneas)
✅ history_api_sync.py          (450 líneas)
✅ dashboard_history.html       (900 líneas - ACTUALIZADO)
```

### Paso 2: Importar en main.py (línea ~30)

```python
from history_tracker import HistoryTracker
from history_api_sync import integrate_history_api, create_history_middleware
```

### Paso 3: Inicializar en __init__ (línea ~110)

```python
# Después de: self.database = Database()
self.history_tracker = HistoryTracker(db_path='timeseries.db')
self.history_middleware = create_history_middleware(self.history_tracker)
```

### Paso 4: Registrar API en Flask (línea ~150)

```python
# En la función que crea la app Flask:
if app:
    integrate_history_api(app, self.database, self.history_tracker)
```

### Paso 5: Registrar trades cuando se ejecutan

**Antes (sin tracking):**
```python
def execute_trade(self, signal):
    # ... código existente ...
    self.broker.place_trade(signal)
```

**Después (con tracking):**
```python
def execute_trade(self, signal):
    # Registrar trade en historial
    trade_id = self.history_middleware.log_trade_execution({
        'asset': signal['asset'],
        'direction': signal['direction'].upper(),
        'entry_price': signal['entry_price'],
        'entry_time': datetime.now(),
        'confidence': signal.get('confidence', 0.0),
        'indicators': {
            'rsi': signal.get('rsi'),
            'macd': signal.get('macd'),
            'trend': signal.get('trend')
        }
    })
    
    # ... código existente ...
    result = self.broker.place_trade(signal)
    
    # Guardar el ID para después
    if trade_id and result:
        signal['_trade_id'] = trade_id
```

### Paso 6: Registrar resultados cuando se cierren trades

**Agregar después de ejecutar exit:**
```python
def _on_trade_closed(self, signal, exit_price, profit):
    if signal.get('_trade_id'):
        self.history_middleware.log_trade_result(
            signal['_trade_id'],
            {
                'exit_price': exit_price,
                'exit_time': datetime.now(),
                'result': 'WIN' if profit > 0 else ('LOSS' if profit < 0 else 'DRAW'),
                'profit': profit
            }
        )
```

---

## 📈 Características Implementadas

### ✅ Actualización Automática
- **Dashboard se actualiza cada 5 segundos** 
- Botón para habilitar/deshabilitar auto-refresh
- Muestra operaciones más recientes con ⭐

### ✅ Tabla Completa de Historial
```
Fecha/Hora      │ Activo   │ Dirección │ Entrada  │ Salida   │ Resultado │ Ganancia  │ Estado
2025-12-23 14:30│ EUR/USD  │ 📈 CALL   │ 1.0750   │ 1.0760   │ ✅ WIN    │ +10.50    │ CLOSED
2025-12-23 14:25│ GBP/USD  │ 📉 PUT    │ 1.2600   │ 1.2595   │ ❌ LOSS   │ -5.25     │ CLOSED
```

### ✅ Estadísticas en Vivo
- Total de trades
- Trades ganadores ✅
- Trades perdedores ❌
- Ganancia total 💰
- Win Rate %

### ✅ Filtros Disponibles
- Por activo (EUR/USD, etc)
- Por estado (OPEN/CLOSED)
- Últimos 7, 30, 90 días
- Búsqueda personalizada

### ✅ Exportación
- Descargar como CSV
- Imprimir historial
- Copiar datos

---

## 🔌 API REST Endpoints

El sistema proporciona estos endpoints automáticamente:

### Obtener Historial
```
GET /api/history/trades?asset=EUR/USD&status=closed&days=30&limit=500
```

Respuesta:
```json
{
  "status": "success",
  "trades": [
    {
      "id": 1,
      "timestamp": "2025-12-23T14:30:00",
      "asset": "EUR/USD",
      "direction": "CALL",
      "entry_price": 1.0750,
      "exit_price": 1.0760,
      "result": "WIN",
      "profit": 10.50,
      "status": "CLOSED"
    }
  ],
  "count": 100
}
```

### Crear Trade
```
POST /api/history/trades
Content-Type: application/json

{
  "asset": "EUR/USD",
  "direction": "CALL",
  "entry_price": 1.0750,
  "entry_time": "2025-12-23T14:30:00",
  "confidence": 0.85,
  "indicators": {
    "rsi": 65,
    "macd": "bullish"
  }
}
```

### Actualizar Trade
```
PUT /api/history/trades/1
Content-Type: application/json

{
  "exit_price": 1.0760,
  "exit_time": "2025-12-23T14:35:00",
  "result": "WIN",
  "profit": 10.50
}
```

### Obtener Estadísticas
```
GET /api/history/stats?days=30
```

### Validar Trade
```
GET /api/history/trades/1/validate
```

### Exportar CSV
```
GET /api/history/export/csv?days=30
```

---

## 📊 Estructura de Base de Datos

Se crean automáticamente 3 tablas:

### `trade_executions`
```sql
id              INTEGER PRIMARY KEY
timestamp       DATETIME (auto)
asset           TEXT
direction       TEXT (CALL/PUT)
entry_price     REAL
exit_price      REAL
entry_time      DATETIME
exit_time       DATETIME
result          TEXT (WIN/LOSS/DRAW)
profit          REAL
status          TEXT (OPEN/CLOSED)
confidence      REAL
indicators      JSON
notes           TEXT
updated_at      DATETIME (auto)
```

### `history_updates`
```sql
id              INTEGER PRIMARY KEY
trade_id        INTEGER (FK)
update_type     TEXT
old_value       TEXT
new_value       TEXT
updated_at      DATETIME (auto)
```

### `live_statistics`
```sql
id              INTEGER PRIMARY KEY
timestamp       DATETIME (auto)
total_trades    INTEGER
wins            INTEGER
losses          INTEGER
draws           INTEGER
total_profit    REAL
win_rate        REAL
avg_profit      REAL
asset           TEXT
period_minutes  INTEGER
```

---

## 🎯 Ejemplo Completo en main.py

```python
from history_tracker import HistoryTracker
from history_api_sync import integrate_history_api, create_history_middleware
from datetime import datetime

class TradingBot:
    def __init__(self):
        # ... código existente ...
        
        # Inicializar history tracker
        self.history_tracker = HistoryTracker(db_path='timeseries.db')
        self.history_middleware = create_history_middleware(self.history_tracker)
    
    def setup_flask_app(self, app):
        # ... código existente ...
        
        # Registrar API de historial
        integrate_history_api(app, self.database, self.history_tracker)
    
    def on_signal_execution(self, signal):
        """Se llama cuando se ejecuta una señal"""
        try:
            # Registrar en historial
            trade_id = self.history_middleware.log_trade_execution({
                'asset': signal['asset'],
                'direction': signal['direction'].upper(),
                'entry_price': signal['entry_price'],
                'entry_time': datetime.now(),
                'confidence': signal.get('confidence', 0.0),
                'indicators': signal.get('indicators', {})
            })
            
            # Guardar ID en la señal para después
            signal['_trade_id'] = trade_id
            
            # Continuar con ejecución normal
            return self.execute_trade(signal)
        
        except Exception as e:
            logger.error(f"Error registrando trade: {e}")
            return False
    
    def on_signal_result(self, signal, exit_price, profit):
        """Se llama cuando se obtiene el resultado"""
        try:
            if signal.get('_trade_id'):
                self.history_middleware.log_trade_result(
                    signal['_trade_id'],
                    {
                        'exit_price': exit_price,
                        'exit_time': datetime.now(),
                        'result': self._determine_result(profit),
                        'profit': profit
                    }
                )
        
        except Exception as e:
            logger.error(f"Error registrando resultado: {e}")
    
    def _determine_result(self, profit):
        if profit > 0:
            return 'WIN'
        elif profit < 0:
            return 'LOSS'
        else:
            return 'DRAW'
```

---

## 🔍 Monitoreo

### Ver Log en Tiempo Real
```bash
tail -f logs/bot.log | grep HISTORY
```

Verás mensajes como:
```
✅ Trade guardado: ID=1, Asset=EUR/USD, Direction=CALL
✅ Trade actualizado: ID=1, Result=WIN, Profit=10.50
✅ Sincronización completada: {'created': 5, 'updated': 2, 'errors': 0}
```

### Verificar Salud
```bash
curl http://localhost:5000/api/history/health
```

Respuesta:
```json
{
  "status": "healthy",
  "last_trade": "2025-12-23T14:30:00",
  "total_trades": 245,
  "win_rate": 58.5,
  "timestamp": "2025-12-23T14:35:00"
}
```

---

## ✅ Checklist de Integración

- [ ] Copiar `history_tracker.py` al directorio raíz
- [ ] Copiar `history_api_sync.py` al directorio raíz
- [ ] Actualizar `dashboard_history.html` (ya hecho)
- [ ] Importar módulos en `main.py` (línea ~30)
- [ ] Inicializar `history_tracker` en `__init__` (línea ~110)
- [ ] Registrar API en Flask (línea ~150)
- [ ] Agregar llamadas a `log_trade_execution()` en ejecución
- [ ] Agregar llamadas a `log_trade_result()` en cierre
- [ ] Ejecutar `python main.py`
- [ ] Abrir `http://localhost:5000/dashboard_history.html`
- [ ] Verificar que se actualiza cada 5 segundos ✅

---

## 🐛 Troubleshooting

### Dashboard no se actualiza
**Solución:**
```bash
# 1. Verificar que auto-refresh está ON (botón verde)
# 2. Abrir Console (F12) y buscar errores
# 3. Verificar que API está disponible:
curl http://localhost:5000/api/history/trades
```

### Trades no se guardan
**Solución:**
```python
# Verificar que history_middleware está inicializado
print(self.history_middleware)  # Debe imprimir <HistoryMiddleware object>

# Verificar que se llama a log_trade_execution()
logger.info(f"Trade ID guardado: {trade_id}")
```

### Error "ImportError: No module named 'history_tracker'"
**Solución:**
```bash
# Verificar que archivo está en directorio raíz
ls -la history_tracker.py

# Si no existe, copiar desde backup
cp BACKUPS/history_tracker.py ./
```

---

## 📞 Soporte

Para cambios o mejoras al sistema de historial:

1. Editar `history_tracker.py` para lógica de BD
2. Editar `history_api_sync.py` para API REST
3. Editar `dashboard_history.html` para UI
4. Ejecutar `python main.py` para recargar

---

**Status:** ✅ LISTO PARA PRODUCCIÓN
**Versión:** 1.0
**Última actualización:** 2025-12-23
**Complejidad:** MEDIA
**ROI:** ALTO (mejor control de operaciones)
