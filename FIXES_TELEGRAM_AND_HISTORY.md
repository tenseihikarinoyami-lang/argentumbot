# FIX: Telegram Signals + Operation History + Web Dashboard

## Problemas Detectados:

1. **Señales NO se envían a Telegram**
   - `notifications.py` existe pero NO se llama desde signal generation
   - `send_signal_notification()` nunca se ejecuta
   - Falta integración en main.py

2. **Resultados de operaciones NO se envían a Telegram**
   - `signal_evaluator.py` actualiza DB pero no notifica
   - No hay método para enviar resultados de cierre

3. **Falta histórico en web**
   - Dashboard muestra stats pero no lista de operaciones
   - No hay endpoint `/api/trades_history` en web_interface.py
   - No hay UI para ver histórico de trades

4. **Pocas señales generadas**
   - min_confidence = 0.50 pero aún se filtra mucho
   - Signal_generator tiene lógica restrictiva
   - Falta balance entre OPTIMAL, RISK, FILTERED

5. **Sin histórico de modelos**
   - ML model training data no se visualiza
   - No hay histórico de modelos entrenados
   - Sin comparación de modelos

## Soluciones a implementar:

### 1. Notification Fix
- ✅ Mejorar `notifications.py` con método para resultados
- ✅ Integrar notificaciones en main.py  
- ✅ Enviar TODAS las señales (incluyendo RISK y FILTERED)
- ✅ Enviar resultados de trades cerrados

### 2. Web Dashboard History
- ✅ Crear tabla `trades_history_view` en web_interface.py
- ✅ Agregar endpoint `/api/trades_history` con filtros
- ✅ Crear HTML con tabla interactiva y sorting
- ✅ Agregar funcionalidad "Export/Print"

### 3. Aumentar Señales
- ✅ Ajustar thresholds en signal_generator.py
- ✅ Permitir más señales RISK (para entrenar)
- ✅ Agregar parámetro `max_signals_per_asset`

### 4. Model History
- ✅ Crear tabla `model_history` en database.py
- ✅ Registrar métricas de cada modelo entrenado
- ✅ Endpoint `/api/model_history` en web_interface.py
- ✅ Dashboard para comparar modelos

## Archivos a modificar:

1. `notifications.py` - Agregar método para resultados
2. `main.py` - Llamar notificaciones en signal generation
3. `signal_evaluator.py` - Notificar cuando se cierra operación
4. `database.py` - Agregar tabla model_history
5. `web_interface.py` - Agregar endpoints y HTML para histórico
6. `signal_generator.py` - Aumentar cantidad de señales generadas

