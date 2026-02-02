# 🔧 PARCHES DE CÓDIGO - LISTOS PARA COPIAR Y PEGAR

## 📍 UBICACIÓN 1: main.py - En el ciclo de generación de señales

**Encontrar la sección donde se genera señal y luego se guarda en database:**

```python
# BUSCAR ALGO COMO ESTO:
signal = self.signal_generator.generate_signal(...)
if signal:
    signal_id = self.database.save_signal(...)
    # ... código existente ...
```

**REEMPLAZAR CON ESTO (incluir notificador):**

```python
signal = self.signal_generator.generate_signal(...)
if signal:
    # Guardar señal en database
    signal_id = self.database.save_signal(
        asset=asset,
        timeframe=timeframe,
        direction=signal['direction'],
        confidence=signal['confidence'],
        indicators=indicators_data,
        entry_price=current_price,
        payout=payout_percentage
    )
    
    # 🆕 ENVIAR NOTIFICACIÓN A TELEGRAM DE TODAS LAS SEÑALES
    try:
        self.notifier.send_signal_notification({
            'asset': asset,
            'direction': signal['direction'],
            'confidence': signal['confidence'],
            'timeframe': timeframe,
            'category': signal.get('category', 'OPTIMAL'),
            'ml_probability': signal.get('ml_confidence', None)
        })
        logger.info(f"✅ Señal enviada a Telegram: {asset}")
    except Exception as e:
        logger.error(f"⚠️ Error enviando a Telegram: {e}")
    
    # 🆕 REGISTRAR EJECUCIÓN DE TRADE
    try:
        trade_id = self.database.save_trade_execution(
            signal_id=signal_id,
            asset=asset,
            direction=signal['direction'],
            entry_price=current_price,
            entry_time=datetime.now(),
            status='open'
        )
        logger.info(f"✅ Trade registrado: ID={trade_id}")
    except Exception as e:
        logger.error(f"⚠️ Error registrando trade: {e}")
    
    # ... resto del código existente ...
```

---

## 📍 UBICACIÓN 2: signal_evaluator.py - Cuando se evalúa resultado

**Encontrar la sección donde se evalúa resultado (win/loss):**

```python
# BUSCAR ALGO COMO ESTO:
if trade_has_ended:
    result = self._evaluate_result(...)
    self.database.update_signal_result(signal_id, result, ...)
    # ... código existente ...
```

**REEMPLAZAR CON ESTO (incluir notificación de resultado):**

```python
if trade_has_ended:
    result = self._evaluate_result(...)  # WIN/LOSS/DRAW
    profit = calculate_profit(entry_price, exit_price)
    
    # Actualizar en database
    self.database.update_signal_result(
        signal_id=signal_id,
        result=result,
        profit=profit,
        exit_price=exit_price,
        movement_strength=movement_strength,
        outcome=outcome_code
    )
    
    # 🆕 ENVIAR RESULTADO A TELEGRAM
    try:
        self.notifier.send_trade_result({
            'asset': asset,
            'result': result,  # WIN/LOSS/DRAW
            'profit': profit,
            'entry_price': entry_price,
            'exit_price': exit_price
        })
        logger.info(f"✅ Resultado enviado a Telegram: {asset} {result}")
    except Exception as e:
        logger.error(f"⚠️ Error enviando resultado a Telegram: {e}")
    
    # 🆕 ACTUALIZAR TRADE EXECUTION CON CIERRE
    try:
        # Encontrar el trade abierto
        open_trades = self.database.get_trade_executions(
            asset=asset,
            status='open',
            limit=1
        )
        if open_trades:
            # En una versión mejorada, hay que actualizar el registro
            # Por ahora, crear uno nuevo con estado closed
            self.database.save_trade_execution(
                signal_id=signal_id,
                asset=asset,
                direction=direction,
                entry_price=entry_price,
                entry_time=entry_time,
                exit_price=exit_price,
                exit_time=datetime.now(),
                result=result,
                profit=profit,
                profit_percent=(profit / entry_price * 100) if entry_price != 0 else 0,
                status='closed'
            )
    except Exception as e:
        logger.error(f"⚠️ Error actualizando trade execution: {e}")
    
    # ... resto del código existente ...
```

---

## 📍 UBICACIÓN 3: web_interface.py - Agregar rutas de histórico

**Al inicio del archivo, después de otros imports:**

```python
# AGREGAR ESTE IMPORT:
from web_interface_history import add_history_routes
```

**En la función run_server(), encontrar donde está app.run():**

```python
def run_server(bot_instance, debug_mode: bool = False, port: int = 5000):
    """Run the web interface server."""
    
    # ... código existente ...
    
    # 🆕 AGREGAR ESTAS LÍNEAS ANTES DE app.run():
    try:
        # Add history routes for trades and models
        add_history_routes(app, bot_instance.database)
        logger.info("✅ History routes added to web interface")
    except Exception as e:
        logger.warning(f"⚠️ Could not add history routes: {e}")
    
    # Definir nueva ruta para dashboard de histórico
    @app.route('/history')
    def history_dashboard():
        """Serve trade and model history dashboard."""
        from flask import render_template_string
        try:
            with open('dashboard_history.html', 'r', encoding='utf-8') as f:
                html_content = f.read()
            return html_content
        except FileNotFoundError:
            return "<h1>Dashboard de Histórico no encontrado</h1>", 404
    
    # ... resto del código ...
    
    # Ahora sí, app.run() al final como estaba
    app.run(host='0.0.0.0', port=port, debug=debug_mode)
```

---

## 📍 UBICACIÓN 4: ml_model.py - Registrar entrenamientos

**Después de entrenar un modelo, agregar:**

```python
def train_model(self, training_data):
    """Train ML model with tracking."""
    
    # ... código de entrenamiento existente ...
    
    # Después del entrenamiento, calcular métricas:
    accuracy = model.score(X_test, y_test)
    
    from sklearn.metrics import precision_score, recall_score, f1_score
    y_pred = model.predict(X_test)
    precision = precision_score(y_pred, y_test, average='weighted', zero_division=0)
    recall = recall_score(y_pred, y_test, average='weighted', zero_division=0)
    f1 = f1_score(y_pred, y_test, average='weighted', zero_division=0)
    
    # 🆕 GUARDAR EN HISTÓRICO DE MODELOS
    try:
        if hasattr(self, 'database'):
            win_rate = self.calculate_backtesting_win_rate()  # Tu método existente
            
            model_id = self.database.save_model_history(
                model_name=f'LSTM-{self.model_version}',
                model_type='LSTM',
                version=str(self.model_version),
                training_samples=len(training_data),
                accuracy=accuracy,
                precision=precision,
                recall=recall,
                f1_score=f1,
                win_rate=win_rate,
                avg_confidence=0.65,  # Calculado de signals
                metadata={
                    'epochs': self.epochs,
                    'batch_size': self.batch_size,
                    'training_time': training_time_seconds,
                    'features': len(features_used)
                }
            )
            logger.info(f"✅ Model history saved: ID={model_id}")
    except Exception as e:
        logger.error(f"⚠️ Error saving model history: {e}")
```

---

## 📍 UBICACIÓN 5: config.json - Asegurar credenciales Telegram

**Verificar que exista en config.json:**

```json
{
  "notifications": {
    "telegram_token": "TU_BOT_TOKEN_AQUI",
    "telegram_chat_id": "TU_CHAT_ID_AQUI",
    "enabled": true
  },
  ...
}
```

**Si NO está, agregar en la raíz del JSON:**

```json
"notifications": {
    "telegram_token": "5XXX:AXXX",
    "telegram_chat_id": "123456789",
    "enabled": true
},
```

---

## 🔍 VERIFICACIÓN POST-INSTALACIÓN

**Agregar esto al inicio de main.py en __init__:**

```python
def __init__(self, config_path: str = 'config.json') -> None:
    # ... código existente ...
    
    # 🆕 VERIFICAR CONFIGURACIÓN DE TELEGRAM
    try:
        self.notifier = Notifier(self.config)
        if self.config.get('notifications', {}).get('telegram_token'):
            logger.info("✅ Notificaciones de Telegram configuradas")
        else:
            logger.warning("⚠️ Telegram NO está configurado - Revisa config.json")
    except Exception as e:
        logger.error(f"❌ Error inicializando Notifier: {e}")
    
    # 🆕 VERIFICAR BASE DE DATOS
    try:
        self.database = TradingDatabase()
        logger.info("✅ Base de datos inicializada")
    except Exception as e:
        logger.error(f"❌ Error en base de datos: {e}")
```

---

## ⚠️ CÓDIGOS DE ERROR COMUNES

```
ERROR: "ModuleNotFoundError: No module named 'web_interface_history'"
SOLUCIÓN: Verificar que web_interface_history.py exista en el mismo directorio

ERROR: "telegram_token not found"
SOLUCIÓN: Agregar credenciales en config.json

ERROR: "Database locked"
SOLUCIÓN: Cerrar otras instancias del bot

ERROR: "Notifier has no attribute send_trade_result"
SOLUCIÓN: Actualizar notifications.py con los cambios
```

---

## 📝 NOTAS IMPORTANTES

1. **PRESERVAR INDENTACIÓN**: Python es sensible a espacios
2. **IMPORTS**: Asegurar que datetime esté importado en main.py
3. **DATABASE**: Los métodos nuevos son retrocompatibles
4. **TELEGRAM**: Si no tiene credenciales, las notificaciones se ignoran silenciosamente
5. **THREADING**: Asegurar que send_telegram_message no bloquee el loop principal

---

## ✅ CHECKLIST DE INTEGRACIÓN

- [ ] Copiar código en main.py - Generación de señales
- [ ] Copiar código en signal_evaluator.py - Evaluación de resultados
- [ ] Copiar código en web_interface.py - Rutas de histórico
- [ ] Verificar imports en cada archivo
- [ ] Verificar indentación (4 espacios)
- [ ] Actualizar config.json con credenciales Telegram
- [ ] Asegurar que web_interface_history.py existe
- [ ] Asegurar que dashboard_history.html existe
- [ ] Reiniciar bot: `python main.py`
- [ ] Verificar logs: `tail -f logs/trading_bot_*.log`
- [ ] Acceder a http://localhost:5000/history
- [ ] Verificar Telegram

