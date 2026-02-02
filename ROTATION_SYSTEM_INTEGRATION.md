# Sistema de Rotación de Activos con Límite de 3 Operaciones

## Descripción General

Este nuevo sistema controla:
- **Máximo 3 operaciones por activo** en cada ciclo de rotación
- **Bloqueo automático de cambio de activo** mientras hay operaciones activas
- **Validación ML obligatoria** antes de ejecutar operaciones (confidence > 65%)
- **Desbloqueó automático** cuando todas las operaciones de un activo se cierran

## Componentes

### 1. `AssetRotationManager` (asset_rotation_manager.py)

Clase principal que gestiona:
- Conteo de operaciones por rotación
- Bloqueo de activos durante operaciones activas
- Validación de confianza ML
- Reset automático de ciclos de rotación

## Instalación en main.py

### Paso 1: Importar el módulo

```python
# En la sección de imports de main.py (alrededor de línea 30)
from asset_rotation_manager import AssetRotationManager
```

### Paso 2: Inicializar en __init__

```python
# En TradingBot.__init__() (alrededor de línea 135)

# NEW: Asset rotation manager (max 3 trades per rotation cycle)
self.rotation_manager = AssetRotationManager(
    max_operations_per_rotation=3,
    ml_confidence_threshold=0.65  # 65% mínimo de confianza ML
)
logger.info("AssetRotationManager initialized with 3-operation limit per rotation")
```

### Paso 3: Integrar en lógica de ejecución

Cuando el bot va a ejecutar una operación:

```python
# ANTES de ejecutar una operación, validar:

def process_signal_candidate(self, asset_data, timeframe, df):
    """Procesar candidato de señal"""
    
    # ... código existente ...
    
    # 🎯 NEW: Validar rotación antes de ejecutar
    ml_confidence = signal.get('ml_probability', 0.5)
    
    can_execute, reason = self.rotation_manager.can_execute_signal(asset, ml_confidence)
    
    if not can_execute:
        print(f"   [ROTATION] ⛔ Señal rechazada para {asset}: {reason}")
        return False
    
    # 🎯 NEW: Registrar operación en rotation manager
    operation_id = f"{asset}_{timeframe}_{int(time.time())}"
    
    success = self.rotation_manager.register_operation(
        asset=asset,
        operation_id=operation_id,
        direction=signal['direction'],
        entry_price=signal['entry_price'],
        ml_confidence=ml_confidence,
        timeframe_minutes=timeframe
    )
    
    if not success:
        print(f"   [ROTATION] ⛔ No se pudo registrar operación para {asset}")
        return False
    
    # 🎯 Ejecutar la operación (código existente)
    try:
        # ... ejecutar operación ...
        
        # Registrar en evaluator para monitoring
        self.evaluator.add_signal_to_monitor(...)
        
    except Exception as e:
        # Si falla, marcar como cerrada
        self.rotation_manager.close_operation(asset, operation_id, 'error', 0.0)
        raise
    
    return True
```

### Paso 4: Cerrar operaciones cuando se evalúan

En `handle_signal_result()`:

```python
def handle_signal_result(self, asset: str, result: str) -> None:
    """Procesar resultado de señal"""
    
    # ... código existente ...
    
    # 🎯 NEW: Notificar al rotation manager
    # Buscar la operación y cerrarla
    active_ops = self.rotation_manager.active_operations.get(asset, [])
    for op in active_ops:
        if op['status'] == 'active':
            self.rotation_manager.close_operation(
                asset=asset,
                operation_id=op['id'],
                result=result,
                exit_price=self.broker.get_current_price(asset)
            )
            break  # Solo cerrar la más antigua
```

### Paso 5: Bloquear cambio de activos

En el loop que cambia de activos:

```python
def change_asset(self, new_asset: str):
    """Cambiar a nuevo activo"""
    
    current_asset = self.broker.get_current_chart_asset()
    
    # 🎯 NEW: Validar que pueda cambiar
    can_switch, reason = self.rotation_manager.can_switch_asset(current_asset, new_asset)
    
    if not can_switch:
        print(f"   [ROTATION] 🔒 No se puede cambiar a {new_asset}: {reason}")
        return False
    
    # Cambiar de activo (código existente)
    self.broker.change_asset_on_chart(new_asset)
    time.sleep(1)
    
    return True
```

## Flujo de Funcionamiento

### Scenario 1: Señal Válida

```
1. Señal generada para EURUSD con ML confidence 78%
   ✅ ML confidence (78%) > threshold (65%) ✓
   ✅ EURUSD no está bloqueado ✓
   ✅ Operaciones en EURUSD (0/3) ✓
   
2. register_operation() es llamado
   - Crear registro de operación
   - Bloquear EURUSD
   - Incrementar contador a 1/3
   
3. Ejecutar operación
   
4. Cuando vence (5 minutos después)
   - Evaluar resultado (WIN/LOSS/DRAW)
   - close_operation() es llamado
   - Si es última operación activa, desbloquear EURUSD
   - Contador sigue en 1/3 (para contabilidad del ciclo)
```

### Scenario 2: Señal Rechazada por ML Bajo

```
1. Señal generada para GBPUSD con ML confidence 55%
   ❌ ML confidence (55%) < threshold (65%) ✗
   
2. can_execute_signal() retorna False
   Señal se rechaza sin registrar
   No se bloquea GBPUSD
   Contador permanece igual
```

### Scenario 3: Límite de Rotación Alcanzado

```
1. EURUSD ya tiene 3 operaciones completadas en este ciclo (3/3)
   
2. Nueva señal para EURUSD con ML confidence 80%
   ❌ can_execute_signal() retorna False
   ❌ "Rotation limit reached (3/3)"
   
3. Hay que esperar reset_asset_rotation() o cambiar a otro activo
```

### Scenario 4: Intento de Cambiar Activo con Operaciones Activas

```
1. EURUSD tiene 1 operación activa (bloqueado 🔒)
   
2. Bot intenta cambiar a GBPUSD
   
3. can_switch_asset() retorna False
   ❌ "Cannot switch: EURUSD has 1 active operations"
   
4. El cambio se cancela
   El bot espera a que venza la operación
```

## Variables de Configuración

En `config.json`:

```json
{
  "rotation_settings": {
    "max_operations_per_asset": 3,
    "ml_confidence_threshold": 0.65
  }
}
```

## Métodos Principales

### `can_execute_signal(asset, ml_confidence)`
Retorna: `(bool, str)` - Si se puede ejecutar y razón

### `register_operation(asset, operation_id, direction, entry_price, ml_confidence, timeframe_minutes)`
Registra nueva operación en el ciclo

### `close_operation(asset, operation_id, result, exit_price)`
Cierra operación y desbloquea si es la última

### `can_switch_asset(current_asset, target_asset)`
Valida si se puede cambiar de activo

### `get_rotation_progress(asset)`
Retorna: `Dict` con progreso actual de rotación

### `reset_asset_rotation(asset)`
Reset manual del contador (después de completar ciclo)

### `get_locked_assets()`
Retorna: `List[str]` de activos bloqueados

### `get_status_report()`
Retorna: Reporte formateado de estado actual

## Logs de Ejemplo

```
[ROTATION-MGR] ✅ Operation EURUSD_5_1704067200 registered for EURUSD
[ROTATION-MGR] 📊 EURUSD: 1/3 ops in rotation
[ROTATION-MGR] 🔒 EURUSD LOCKED until all operations complete
[ROTATION-MGR] 🤖 ML Confidence: 78.0%

[ROTATION-MGR] ✅ Operation EURUSD_5_1704067300 closed: WIN (4.8min)
[ROTATION-MGR] 🔓 Asset EURUSD UNLOCKED - ready for next rotation

[ROTATION-MGR] ⚠️ ROTATION LIMIT REACHED for EURUSD (3/3)
[ROTATION-MGR] Asset EURUSD is LOCKED (3 active operations)
```

## Notas Importantes

1. **ML Confidence es OBLIGATORIO**: Sin confianza ML > 65%, la operación se rechaza automáticamente
2. **Bloqueo durante operaciones**: No se puede cambiar de activo hasta que todas las operaciones terminen
3. **Reset automático**: Se puede hacer manual con `reset_asset_rotation()` o automático tras X minutos
4. **Thread-safe**: Usa RLock para garantizar sincronización en entorno multihilo

## Troubleshooting

### "Asset locked (X active operations)"
El activo tiene operaciones en curso. Espera a que terminen.

### "Rotation limit reached (3/3)"
Ya hizo 3 operaciones en este ciclo. Espera a reset o cambia de activo.

### "ML confidence X% below threshold 65%"
La confianza ML es demasiado baja. El modelo no es suficientemente seguro.

### "Cannot switch: asset has X active operations"
Ambos activos (origen/destino) están bloqueados. Espera a que terminen operaciones.
