# FIX: Async Signal Processing + Web Interface Control Buttons

## Problema Identificado

El bot está generando señales correctamente pero hay dos errores:

### Error 1: `'WebInterface' object has no attribute 'add_signal'`
```
ERROR - [ASYNC] Error processing queued signal: 'WebInterface' object has no attribute 'add_signal'
```

**Causa:** El procesador asincrónico intenta llamar a `add_signal()` en la interfaz web, pero el método no estaba definido en la clase `WebInterface`.

### Error 2: Botones de control faltantes
Los botones para iniciar/detener/pausar/reanudar el bot no aparecían en la interfaz web.

---

## Soluciones Implementadas

### 1. ✅ Método `add_signal()` en WebInterface

**Archivo:** `web_interface.py` (líneas 937-956)

Añadido el método `add_signal()` a la clase `WebInterface`:

```python
def add_signal(self, signal_data: Dict[str, Any]) -> None:
    """
    Add a signal to the web interface signals list.
    
    Args:
        signal_data: Dictionary with signal information
    """
    try:
        if 'current_signals' not in trading_state:
            trading_state['current_signals'] = []
        
        # Limit to last 100 signals
        trading_state['current_signals'].append(signal_data)
        if len(trading_state['current_signals']) > 100:
            trading_state['current_signals'] = trading_state['current_signals'][-100:]
        
        logger.debug(f"[INTERFACE] Signal added to interface: {signal_data.get('asset')}")
    except Exception as e:
        logger.error(f"[INTERFACE] Error adding signal: {e}")
```

### 2. ✅ Registro de WebInterface con Async Processor

**Archivo:** `web_interface.py` (líneas 857-881 en `run_server()`)

Ahora cuando se inicia el servidor web:
- Se crea una instancia de `WebInterface`
- Se registra con el procesador asincrónico
- Todos los signals procesados se añaden automáticamente a la interfaz web

```python
# NEW: Register WebInterface with async signal processor
try:
    web_interface = WebInterface(bot_instance, bot_instance.config)
    trading_state['web_interface'] = web_interface
    
    # Register web interface as callback for async signal processing
    if hasattr(bot_instance, 'signal_processor'):
        # Create a wrapper to add signals to web interface
        original_callback = bot_instance.signal_processor.on_signal_process
        def web_callback(signal_data: Dict[str, Any]) -> None:
            # Add to web interface
            if web_interface:
                web_interface.add_signal(signal_data)
            # Call original callback
            if original_callback:
                original_callback(signal_data)
        
        bot_instance.signal_processor.on_signal_process = web_callback
        logger.info("[INTERFACE] WebInterface registered with async signal processor")
except Exception as e:
    logger.warning(f"[INTERFACE] Could not register WebInterface: {e}")
```

### 3. ✅ Endpoint para Control del Bot

**Archivo:** `web_interface.py` (líneas 507-570)

Nuevo endpoint `/api/bot/control` que permite:
- **start**: Inicia el bot
- **stop**: Detiene el bot
- **pause**: Pausa la ejecución
- **resume**: Reanuda después de pausa
- **status**: Obtiene estado actual

```python
@app.route('/api/bot/control', methods=['POST'])
def bot_control() -> Tuple[Response, int]:
    """Bot automation control endpoint for start/stop/pause operations."""
    # Implementación con soporte para todas las acciones
```

### 4. ✅ Botones de Control en Interfaz Web

**Archivo:** `web_interface.py` (líneas 139-151, 192-238)

Añadidos:
- Estilos CSS para botones modernos (`.control-btn-start`, `.control-btn-stop`, etc.)
- Sección "Control de Automatización" en el dashboard
- Botones: Iniciar, Pausar, Reanudar, Detener
- Estado visual del bot (🟢 EJECUTÁNDOSE / ⚫ DETENIDO)
- Función JavaScript `botControl()` para comunicar con el servidor

```html
<div class="mode-control">
    <div class="section-title"><div class="icon-circle icon-circle-blue"><i class="bi bi-cpu"></i></div>Control de Automatización</div>
    <p class="text-muted mb-3">Estado del bot: <span id="bot-status" class="status-badge status-stopped">⚫ DETENIDO</span></p>
    <div class="row g-2 mb-4">
        <div class="col-auto"><button class="control-btn control-btn-start" onclick="botControl('start')"><i class="bi bi-play-fill"></i> Iniciar</button></div>
        <div class="col-auto"><button class="control-btn control-btn-pause" onclick="botControl('pause')"><i class="bi bi-pause-fill"></i> Pausar</button></div>
        <div class="col-auto"><button class="control-btn control-btn-resume" onclick="botControl('resume')"><i class="bi bi-play-fill"></i> Reanudar</button></div>
        <div class="col-auto"><button class="control-btn control-btn-stop" onclick="botControl('stop')"><i class="bi bi-stop-fill"></i> Detener</button></div>
    </div>
</div>
```

---

## Flujo Completo

1. **Signal Generator** crea una señal
2. **Real-Time Monitor** detecta el signal
3. **Async Processor** encola el signal con prioridad
4. **WebInterface callback** se ejecuta:
   - ✅ Añade signal a `current_signals`
   - ✅ Llama al callback original del TradingBot
5. **Web Dashboard** muestra el signal en la tabla
6. **Control Buttons** permiten gestionar el bot

---

## Validación

### Errores Resueltos
- ❌ `'WebInterface' object has no attribute 'add_signal'` → ✅ RESUELTO
- ❌ Botones de control no aparecen → ✅ RESUELTO

### Nuevas Capacidades
- ✅ Interfaz web ahora recibe todas las señales
- ✅ Botones para iniciar/detener bot
- ✅ Estado visual del bot (on/off)
- ✅ Monitoreo de estado cada 5 segundos
- ✅ Señales se muestran en tabla en tiempo real

---

## Cambios de Archivos

| Archivo | Líneas | Cambios |
|---------|--------|---------|
| `web_interface.py` | 111-123 | CSS para botones de control |
| `web_interface.py` | 139-151 | Nueva sección de automatización |
| `web_interface.py` | 192-238 | JavaScript para control del bot |
| `web_interface.py` | 507-570 | Nuevo endpoint `/api/bot/control` |
| `web_interface.py` | 857-881 | Registro de WebInterface |
| `web_interface.py` | 937-956 | Método `add_signal()` en WebInterface |

---

## Prueba Rápida

1. **Iniciar el bot**
   ```
   python run_argentum.py
   ```

2. **Abrir dashboard**
   ```
   http://localhost:5000
   ```

3. **Verificar:**
   - ✅ Botones de control visibles
   - ✅ Estado del bot mostrado
   - ✅ No hay errores de `add_signal`
   - ✅ Señales aparecen en tabla en tiempo real
