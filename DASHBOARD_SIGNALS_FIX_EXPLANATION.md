# 🔧 SOLUCIÓN: Dashboard y Señales No Funcionan

## 🔴 PROBLEMA IDENTIFICADO

El dashboard en `http://localhost:5000/dashboard_history.html` **no está funcionando** porque:

1. **El servidor Flask NO está escuchando en el puerto 5000**
   - Cuando intento acceder a `http://localhost:5000`, obtengo error "Bad Port"
   - Esto significa que `main.py` no está en ejecución

2. **Las señales pueden no estar guardándose correctamente**
   - Falta verificación de integridad de datos en la BD
   - Posible desincronización entre `trading_signals.db` y `timeseries.db`

3. **Los resultados no se registran**
   - `signal_evaluator.py` puede no estar actualizando el campo `result` de las señales
   - Los trades ejecutados no se enlazan correctamente con sus resultados

## ✅ SOLUCIONES

### Paso 1: Diagnosticar el estado actual

```bash
python DIAGNOSE_HISTORY_DASHBOARD.py
```

Este script verificará:
- Si la BD `trading_signals.db` contiene señales
- Si la BD `timeseries.db` contiene trades ejecutados
- Si hay resultados guardados
- Si el puerto 5000 está abierto

### Paso 2: Reparar la configuración

```bash
python FIX_DASHBOARD_AND_SIGNALS.py
```

Este script:
- ✅ Verifica que `config.json` tenga la configuración de `web_server`
- ✅ Valida el esquema de ambas bases de datos
- ✅ Verifica que los métodos de guardado estén presentes
- ✅ Crea un script de inicio simplificado
- ✅ Genera un dashboard de prueba

### Paso 3: Iniciar el bot correctamente

```bash
python main.py
```

**Importante**: El bot debe estar corriendo para que:
- El servidor Flask escuche en `localhost:5000`
- Se generen señales automáticamente
- Se ejecuten trades automáticamente
- Se registren los resultados

### Paso 4: Acceder al dashboard

Una vez que el bot esté corriendo:

```
http://localhost:5000                    → Dashboard principal
http://localhost:5000/dashboard_history.html → Historial (requiere que haya datos)
http://localhost:5000/dashboard_test.html    → Dashboard de prueba
```

## 🔍 VERIFICACIÓN DE DATOS

Para verificar que los datos se están guardando correctamente:

### Señales en trading_signals.db:
```python
import sqlite3
conn = sqlite3.connect('trading_signals.db')
cursor = conn.cursor()
cursor.execute('SELECT COUNT(*) FROM signals')
print(f"Total signals: {cursor.fetchone()[0]}")
```

### Trades en timeseries.db:
```python
import sqlite3
conn = sqlite3.connect('timeseries.db')
cursor = conn.cursor()
cursor.execute('SELECT COUNT(*) FROM trade_executions')
print(f"Total trades: {cursor.fetchone()[0]}")
```

## 🚀 FLUJO CORRECTO DE DATOS

```
┌─────────────────────────────────────────────────────────────┐
│ 1. Bot inicia (main.py)                                     │
│    ↓                                                         │
│ 2. Signal Generator crea señales automáticamente             │
│    ↓                                                         │
│ 3. Señal se guarda en trading_signals.db (save_signal)      │
│    ↓                                                         │
│ 4. Trade Executor ejecuta el trade en el broker             │
│    ↓                                                         │
│ 5. Trade se registra en timeseries.db (trade_executions)   │
│    ↓                                                         │
│ 6. Signal Evaluator monitorea el resultado (WIN/LOSS)       │
│    ↓                                                         │
│ 7. Resultado se actualiza en ambas BDs                      │
│    ↓                                                         │
│ 8. Dashboard obtiene datos via API /api/signals             │
│    ↓                                                         │
│ 9. UI muestra: Señal → Dirección → Resultado → Ganancia    │
└─────────────────────────────────────────────────────────────┘
```

## ⚠️ PROBLEMAS COMUNES Y SOLUCIONES

### "localhost:5000 not found"
**Causa**: El bot no está ejecutándose
**Solución**: 
```bash
python main.py
```

### "Dashboard vacío / sin datos"
**Causa**: El bot acaba de iniciar y aún no hay señales
**Solución**: 
- Esperar 5-10 minutos a que el bot genere señales
- Verificar logs: `tail -f logs/trading_bot.log`

### "Señales sin resultados (campo result = NULL)"
**Causa**: `signal_evaluator.py` no está actualizando correctamente
**Solución**:
- Verificar que `signal_evaluator.py` tiene método `update_signal_result()`
- Verificar que `main.py` llama a `evaluator.start_monitoring()`

### "Puerto 5000 ya está en uso"
**Causa**: Otra instancia del bot está corriendo
**Solución**:
```bash
# Windows
netstat -ano | findstr :5000
taskkill /PID <PID> /F

# Linux/Mac
lsof -i :5000
kill -9 <PID>
```

## 📊 ARCHIVOS RELACIONADOS

| Archivo | Función |
|---------|---------|
| `main.py` | Orquestador principal, inicia todos los componentes |
| `web_interface.py` | Servidor Flask, expone API endpoints |
| `database.py` | Operaciones con `trading_signals.db` |
| `history_tracker.py` | Operaciones con `timeseries.db` |
| `signal_evaluator.py` | Monitorea y actualiza resultados de señales |
| `trade_executor_auto_mode.py` | Ejecuta trades automáticamente |
| `config.json` | Configuración, incluye `web_server` settings |

## 🔗 ENDPOINTS DISPONIBLES

```
GET  /api/signals              → Lista de todas las señales
GET  /api/statistics           → Estadísticas (total, wins, losses, win_rate)
GET  /api/trades_history       → Historial de trades ejecutados
GET  /api/signals_by_asset     → Señales agrupadas por activo
GET  /api/model_history        → Historial de entrenamientos del modelo ML
POST /api/signal               → Crear nueva señal manualmente
POST /api/execute_trade        → Ejecutar trade manualmente
```

## 📝 CHECKLIST DE VERIFICACIÓN

- [ ] El bot está ejecutándose (`python main.py`)
- [ ] Puerto 5000 está abierto y escuchando
- [ ] Dashboard accesible en `http://localhost:5000`
- [ ] Base de datos `trading_signals.db` tiene señales
- [ ] Base de datos `timeseries.db` tiene trades
- [ ] Señales tienen valores en campo `result`
- [ ] Dashboard muestra ganancias/pérdidas correctamente
- [ ] Web interface responde a requests

## 🎯 PRÓXIMAS ACCIONES

1. **Ejecutar diagnóstico**: `python DIAGNOSE_HISTORY_DASHBOARD.py`
2. **Aplicar fixes**: `python FIX_DASHBOARD_AND_SIGNALS.py`
3. **Iniciar bot**: `python main.py`
4. **Esperar 10 minutos** a que se generen las primeras señales
5. **Abrir dashboard**: `http://localhost:5000`
6. **Verificar datos**: Signals → Results → Profits deben aparecer

---

**Última actualización**: 2025-01-29  
**Estado**: Ready for deployment
