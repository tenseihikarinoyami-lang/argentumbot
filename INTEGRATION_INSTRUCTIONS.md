# Integración de Telegram Notifications + History Dashboard

## Paso 1: Agregar imports en main.py

Después de la línea `from phase1_integration import Phase1System`, agregar:

```python
from web_interface_history import add_history_routes
from notifications import Notifier
```

## Paso 2: Integrar rutas de histórico en web_interface.py

En el archivo `web_interface.py`, después de las rutas existentes, agregar:

```python
from web_interface_history import add_history_routes

# Llamar esto en la función run_server() antes de app.run():
def run_server(bot_instance, debug_mode: bool = False, port: int = 5000):
    """Run the web interface server."""
    try:
        app = Flask(__name__)
        
        # ... código existente ...
        
        # NEW: Add history routes
        add_history_routes(app, bot_instance.database)
        
        # ... resto del código ...
```

## Paso 3: Llamar notificaciones en signal_generator

En `main.py`, en el método donde se generan señales, agregar:

```python
# Después de generar una señal
if signal:
    # Save to database
    signal_id = self.database.save_signal(...)
    
    # NEW: Send to Telegram
    self.notifier.send_signal_notification({
        'asset': asset,
        'direction': signal['direction'],
        'confidence': signal['confidence'],
        'timeframe': timeframe,
        'category': signal.get('category', 'OPTIMAL'),
        'ml_probability': signal.get('ml_confidence', None)
    })
    
    # Save trade execution
    self.database.save_trade_execution(
        signal_id=signal_id,
        asset=asset,
        direction=signal['direction'],
        entry_price=entry_price,
        entry_time=datetime.now()
    )
```

## Paso 4: Llamar notificaciones al cerrar operaciones

En `signal_evaluator.py`, en el método donde se evalúan resultados:

```python
# Después de evaluar resultado
if result and signal_id:
    # Update signal
    self.database.update_signal_result(signal_id, result, profit, exit_price, movement_strength, outcome)
    
    # NEW: Send result to Telegram
    self.notifier.send_trade_result({
        'asset': asset,
        'result': result,
        'profit': profit,
        'entry_price': entry_price,
        'exit_price': exit_price
    })
    
    # Update trade execution
    trades = self.database.get_trade_executions(limit=1)
    if trades:
        trade = trades[0]
        # Update the trade record with closure info
```

## Paso 5: Registrar histórico de modelos

Después de entrenar un modelo, agregar:

```python
# En ml_model.py o donde se entrena
self.database.save_model_history(
    model_name='LSTM-v1',
    model_type='LSTM',
    version='1.0',
    training_samples=len(training_data),
    accuracy=accuracy,
    precision=precision,
    recall=recall,
    f1_score=f1_score,
    win_rate=win_rate,
    avg_confidence=avg_confidence,
    metadata={
        'parameters': params,
        'training_time': time_taken,
        'test_accuracy': test_acc
    }
)
```

## Paso 6: Aumentar señales generadas

En `signal_generator.py`, ajustar:

```python
# Línea ~33
self.min_confidence = 0.40  # Reducir aún más (era 0.50)
self.optimal_confidence = config['ml_settings'].get('min_confidence', 0.65)
```

Y en `_get_base_technical_signal()`, aumentar los indicadores que generen señales.

## Paso 7: Integrar dashboard en web_interface.py

Agregar ruta:

```python
@app.route('/history')
def history():
    """Show trade and model history dashboard."""
    return render_template('dashboard_history.html')
```

## Testing

1. Ejecutar el bot
2. Verificar en Telegram que lleguen las señales
3. Acceder a `http://localhost:5000/history` para ver el dashboard
4. Verificar que las operaciones se registren en el histórico
5. Descargar CSV de operaciones

## Archivos modificados/creados:

- ✅ `notifications.py` - Agregado método `send_trade_result()`
- ✅ `database.py` - Agregadas tablas y métodos para histórico
- ✅ `web_interface_history.py` - NUEVO - Rutas para histórico
- ✅ `dashboard_history.html` - NUEVO - UI para histórico
- ⏳ `main.py` - REQUIERE integración de notificaciones
- ⏳ `signal_evaluator.py` - REQUIERE llamadas a notificador
- ⏳ `web_interface.py` - REQUIERE agregar rutas de histórico

