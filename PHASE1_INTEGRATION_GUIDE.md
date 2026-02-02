# FASE 1 - Guía de Integración con main.py

## 📌 Introducción

Esta guía explica cómo integrar los nuevos componentes de FASE 1 (TradeExecutor, OperationModeManager, WebInterfaceV2) con el bot principal.

---

## 🔧 Paso 1: Importar módulos de FASE 1

Añade estas líneas al principio de `main.py` (después de los imports existentes):

```python
# FASE 1: Autonomous Trading System
from trade_executor import TradeExecutor
from operation_modes import OperationModeManager, OperationMode
from web_interface_v2 import WebInterfaceV2
from phase1_integration import Phase1System, inject_phase1_into_bot
```

---

## 🔧 Paso 2: Inicializar FASE 1 en TradingBot.__init__()

En el método `__init__` de la clase `TradingBot`, después de inicializar los otros componentes (alrededor de la línea 100), añade:

```python
# FASE 1: Autonomous Trading System
logger.info("[PHASE1] Inicializando FASE 1 components...")
self.phase1_system = Phase1System(self, self.config)
logger.info("[PHASE1] ✅ FASE 1 inicializado")

# Set default mode to MONITOR (safe by default)
self.phase1_system.set_operation_mode('monitor')
```

**Ubicación exacta:**
```python
def __init__(self, config_path: str = 'config.json') -> None:
    # ... código existente ...
    
    try:
        self.database = TradingDatabase(db_path=resource_path('trading_signals.db'))
        self.broker = BrokerCapture(broker=self.config['broker'])
        # ... más inicializaciones ...
        
        # ⬇️ AÑADIR AQUÍ
        # FASE 1: Autonomous Trading System
        logger.info("[PHASE1] Inicializando FASE 1 components...")
        self.phase1_system = Phase1System(self, self.config)
        logger.info("[PHASE1] ✅ FASE 1 inicializado")
```

---

## 🔧 Paso 3: Iniciar Web Interface V2

En el método `start()` de TradingBot, reemplaza la sección del servidor web (alrededor de línea 160):

**ANTES:**
```python
logger.info("[5/5] Starting web server...")
web_thread = threading.Thread(target=run_server, args=(self,), daemon=True)
web_thread.start()
time.sleep(2)
```

**DESPUÉS:**
```python
logger.info("[5/5] Starting web server...")
# Usa Phase1 WebInterfaceV2 si está disponible
if hasattr(self, 'phase1_system') and self.phase1_system.web_interface:
    self.phase1_system.start_web_interface()
    logger.info("[5/5] Web interface v2 started via PHASE1")
else:
    # Fallback a interfaz original
    web_thread = threading.Thread(target=run_server, args=(self,), daemon=True)
    web_thread.start()
    logger.info("[5/5] Using legacy web interface")
time.sleep(2)
```

---

## 🔧 Paso 4: Procesar señales con FASE 1

En el método `finalize_and_save_signal()` de TradingBot, modifica el procesamiento:

**Localiza esta sección (alrededor de línea 520):**
```python
def finalize_and_save_signal(self, signal_data, asset, current_payout):
    # ... código existente ...
```

**Añade al inicio del método:**
```python
def finalize_and_save_signal(self, signal_data, asset, current_payout):
    # 🔴 FASE 1: Process through Phase1System
    if hasattr(self, 'phase1_system'):
        try:
            logger.info(f"[PHASE1-SIGNAL] Procesando señal: {asset} ({signal_data.get('direction')})")
            # Procesar con Phase1
            self.phase1_system.process_signal_with_mode(signal_data)
            
            # Si está en modo AUTO y se ejecutó, no procesar como notificación
            if self.phase1_system.mode_manager.current_mode == OperationMode.AUTO:
                if signal_data.get('phase1_executed', False):
                    logger.info(f"[PHASE1] Operación ejecutada por TradeExecutor. Skipping notification.")
                    return
        except Exception as e:
            logger.error(f"[PHASE1] Error procesando con Phase1: {e}")
    
    # ... resto del código original ...
```

---

## 🔧 Paso 5: Exponer API para cambiar de modo

Añade estas rutas al servidor web (en `web_interface.py` o crea un nuevo blueprint):

```python
from flask import request

@app.route('/api/mode', methods=['GET'])
def get_operation_mode():
    """Obtiene el modo de operación actual."""
    if not hasattr(bot, 'phase1_system'):
        return jsonify({'error': 'FASE1 not initialized'}), 500
    
    info = bot.phase1_system.get_mode_info()
    return jsonify(info)


@app.route('/api/mode', methods=['POST'])
def set_operation_mode():
    """Cambia el modo de operación."""
    if not hasattr(bot, 'phase1_system'):
        return jsonify({'error': 'FASE1 not initialized'}), 500
    
    data = request.json
    mode = data.get('mode')
    
    try:
        success = bot.phase1_system.set_operation_mode(mode)
        if success:
            return jsonify({'success': True, 'mode': mode})
        else:
            return jsonify({'success': False, 'error': 'Invalid mode'}), 400
    except Exception as e:
        logger.error(f"Error changing mode: {e}")
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/phase1/stats', methods=['GET'])
def get_phase1_stats():
    """Obtiene estadísticas de ejecución de FASE1."""
    if not hasattr(bot, 'phase1_system'):
        return jsonify({'error': 'FASE1 not initialized'}), 500
    
    stats = bot.phase1_system.get_execution_stats()
    return jsonify(stats)
```

---

## 🔧 Paso 6: Configurar capital para AUTO mode

Actualiza `config.json` con la sección de riesgo:

```json
{
  "risk_management": {
    "total_capital": 1000.0,
    "risk_per_trade": 0.01,
    "max_risk_level": 3,
    "cooldown_minutes": 30
  }
}
```

**Parámetros:**
- `total_capital`: Cantidad total para operar en AUTO (USD o equivalente)
- `risk_per_trade`: Fracción del capital por operación (0.01 = 1%)
- `max_risk_level`: Nivel de riesgo máximo (1-3)
- `cooldown_minutes`: Minutos de pausa después de 3 pérdidas seguidas

---

## ✅ Verificación de integración

Ejecuta este script para verificar que todo está correcto:

```python
# test_phase1_integration_with_bot.py
from main import TradingBot

def test_phase1_integration():
    print("Testing PHASE1 integration with TradingBot...")
    
    try:
        # Inicializar bot
        bot = TradingBot()
        
        # Verificar Phase1System
        assert hasattr(bot, 'phase1_system'), "phase1_system not found"
        print("✅ Phase1System initialized")
        
        # Verificar componentes
        assert bot.phase1_system.executor is not None, "TradeExecutor not found"
        print("✅ TradeExecutor initialized")
        
        assert bot.phase1_system.mode_manager is not None, "ModeManager not found"
        print("✅ OperationModeManager initialized")
        
        assert bot.phase1_system.web_interface is not None, "WebInterface not found"
        print("✅ WebInterfaceV2 initialized")
        
        # Verificar modo por defecto
        mode = bot.phase1_system.get_current_mode()
        assert mode.value == 'monitor', f"Default mode should be MONITOR, got {mode.value}"
        print("✅ Default mode is MONITOR (safe)")
        
        # Prueba de cambio de modo
        success = bot.phase1_system.set_operation_mode('semi_auto')
        assert success, "Failed to change mode"
        print("✅ Mode change works")
        
        print("\n🎉 FASE 1 integration successful!")
        return True
        
    except AssertionError as e:
        print(f"❌ Assertion failed: {e}")
        return False
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == '__main__':
    success = test_phase1_integration()
    exit(0 if success else 1)
```

---

## 📋 Checklist de Integración

- [ ] Imports añadidos a main.py
- [ ] Phase1System inicializado en __init__()
- [ ] WebInterfaceV2 iniciado en start()
- [ ] Rutas API añadidas
- [ ] Signal processing actualizado
- [ ] config.json actualizado con risk_management
- [ ] Test de integración ejecutado
- [ ] Documentación actualizada
- [ ] Logs verificados

---

## 🚀 Activación

### 1. Iniciar en MONITOR (Seguro)

```bash
python main.py
```

El bot iniciará por defecto en **MONITOR mode**:
- Genera señales
- No ejecuta operaciones
- Actualiza dashboard en tiempo real
- Perfecto para validar el sistema

### 2. Cambiar a SEMI_AUTO

Desde el dashboard:
1. Ir a "Modo de Operación"
2. Clic en "SEMIAUTOMÁTICO"
3. El bot esperará confirmación antes de ejecutar

O vía API:
```bash
curl -X POST http://localhost:5000/api/mode \
  -H "Content-Type: application/json" \
  -d '{"mode": "semi_auto"}'
```

### 3. Cambiar a AUTO

Desde el dashboard:
1. Ir a "Modo de Operación"
2. Clic en "AUTOMÁTICO"
3. Ingresar capital inicial
4. Confirmar riesgo por operación

O vía API:
```bash
curl -X POST http://localhost:5000/api/mode \
  -H "Content-Type: application/json" \
  -d '{
    "mode": "auto",
    "capital": 1000.0,
    "risk_per_trade": 0.01
  }'
```

---

## 🎯 Flujo de Operación

### MONITOR Mode (Actual)
```
1. Bot genera señal
2. Notificación Telegram
3. Usuario ve en dashboard
4. Usuario ejecuta manualmente (si quiere)
```

### SEMI_AUTO Mode (Nuevo)
```
1. Bot genera señal
2. Dashboard muestra "Confirmación pendiente"
3. Usuario hace clic en "Ejecutar"
4. Bot ejecuta con TradeExecutor
5. Resultado se registra
```

### AUTO Mode (Nuevo)
```
1. Bot genera señal con alta confianza (>65%)
2. TradeExecutor valida
3. TradeExecutor simula comportamiento humano
4. TradeExecutor ejecuta en broker
5. Resultado se registra automáticamente
6. Dashboard actualiza en tiempo real
```

---

## ⚠️ Consideraciones Importantes

1. **Empezar siempre en MONITOR**
   - Valida la estrategia
   - Sin riesgo de dinero
   - Genera historial de prueba

2. **Testear bien antes de AUTO**
   - Validar en SEMI_AUTO primero
   - Revisar delays humanoides
   - Confirmar validaciones

3. **Capital mínimo para AUTO**
   - Recomendado: $500+ para diversificación
   - Riesgo por operación: 1-2%
   - Máximo: 10% (muy agresivo)

4. **Monitoreo continuo**
   - Revisar logs regularmente
   - Ver estadísticas en dashboard
   - Ajustar parámetros según desempeño

5. **Failsafes**
   - MONITOR siempre disponible
   - Cooldown automático (3 pérdidas = pausa)
   - Máximo nivel de riesgo: 3

---

## 🔧 Troubleshooting

### Problem: Phase1System not initializing
```python
# Verificar
if hasattr(bot, 'phase1_system'):
    print("Phase1System initialized")
else:
    print("ERROR: Phase1System not found")
    
# Verificar logs para detalles
```

### Problem: WebInterfaceV2 no muestra
```python
# Verificar puerto
curl http://localhost:5000/

# Verificar logs en consola
# Buscar: "[WEB-V2]" o "WebInterfaceV2"
```

### Problem: Signals no se ejecutan en AUTO
```python
# Verificar modo
curl http://localhost:5000/api/mode

# Verificar logs
# Buscar: "[EXECUTOR]" para detalles de ejecución

# Verificar capital
curl http://localhost:5000/api/phase1/stats
```

---

## 📚 Documentación relacionada

- `PHASE1_TEST_REPORT.md` - Detalles técnicos
- `trade_executor.py` - Código fuente TradeExecutor
- `operation_modes.py` - Código fuente OperationModeManager
- `web_interface_v2.py` - Código fuente WebInterfaceV2
- `phase1_integration.py` - Sistema de integración

---

## ✅ Status

**FASE 1: IMPLEMENTACIÓN COMPLETADA**

Todos los componentes están listos para integración. Sigue los pasos de esta guía para una integración segura y probada.

**Proximos hitos:**
- FASE 2: Optimización ML y Backtesting
- FASE 3: Escalabilidad cloud (Docker, VPS)
- FASE 4: IA de siguiente nivel (LSTM, RL)
