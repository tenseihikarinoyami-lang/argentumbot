# ML Learning Signals - Sistema de Aprendizaje Continuo

## Problema Resuelto
El bot estaba bloqueando todas las señales cuando se excedía la pérdida diaria (-10%), lo que impedía que los modelos de ML aprendieran con nuevos datos.

## Solución Implementada

### 1. **Nueva Metodología de Generación de Señales**
Ahora el sistema genera señales en DOS modos:

| Modo | Cuando | Qué Pasa | Para Qué |
|------|--------|----------|---------|
| **Normal** | Trading permitido | Se ejecuta la orden en el bot | Operar y ganar |
| **Learning** | Trading pausado por pérdida diaria | Se GENERA pero NO se ejecuta | Entrenar modelos ML |

### 2. **Cambios en el Código**

#### A. `account_risk_manager.py` (Línea ~417)
**Método nuevo:** `can_generate_learning_signals()`
```python
def can_generate_learning_signals(self) -> bool:
    """
    Permite generar señales para aprendizaje incluso si trading está pausado.
    Solo bloquea si hay límite de pérdidas consecutivas (problema grave).
    """
    if self.consecutive_losses_count >= self.max_consecutive_losses:
        return False
    return True
```

#### B. `main.py` - Callback (Línea ~335)
**Antes:** Bloqueaba todo
```python
if not self.risk_manager.can_trade():
    return  # ❌ Rechazaba la señal completamente
```

**Después:** Permite generar pero marca como aprendizaje
```python
can_execute = self.risk_manager.can_trade()
can_learn = self.risk_manager.can_generate_learning_signals()

if not can_execute and can_learn:
    signal['learning_mode'] = True  # ✅ Marca para aprendizaje
    logger.warning("...Signal marked for ML learning...")
```

#### C. `main.py` - Procesamiento Async (Línea ~391)
**Similar:** Solo ejecuta si `learning_mode=False`
```python
if signal_data.get('learning_mode', False):
    # Guarda señal pero NO ejecuta orden
    signal_data['execution_status'] = 'learning_only'
    self.finalize_and_save_signal(signal_data, asset, current_payout)
else:
    # Ejecuta orden normalmente
    processed_signal = self.phase1_system.process_signal_with_mode(signal_data)
```

### 3. **Flujo de Trabajo**

```
┌─────────────────────────────────────────────────────────────┐
│ BOT GENERA SEÑAL CADA 60 SEGUNDOS POR ACTIVO                │
└────────────────────┬────────────────────────────────────────┘
                     │
          ┌──────────┴──────────┐
          │                     │
    ¿Trading OK?            ¿Trading OK?
    SÍ (Normal)             NO (Pausado)
          │                     │
          ▼                     ▼
    ┌──────────────┐      ┌──────────────────┐
    │Ejecuta orden │      │Genera para ML    │
    │ + Registra   │      │ SIN ejecutar     │
    │              │      │ + Registra       │
    └──────────────┘      └──────────────────┘
          │                     │
          └──────────┬──────────┘
                     │
                     ▼
           ┌──────────────────┐
           │Base de datos     │
           │(histórico para   │
           │entrenar modelos) │
           └──────────────────┘
```

### 4. **Flujo de Entrenamiento de ML**

```
SEÑALES GENERADAS
(Ejecutadas + Learning)
     │
     ▼
DATABASE (Guardar todas)
     │
     ├─ Ejecutadas: Resultado real (WIN/LOSS)
     │
     └─ Learning: Marca como "learning"
                  (se usan para entrenar, no afectan estadísticas reales)
     │
     ▼
ML MODELS ENTRENAN CON TODOS LOS DATOS
- RandomForest
- XGBoost  
- LightGBM
- Neural Network

     ▼
PRÓXIMA EJECUCIÓN DEL BOT
Modelos mejorados → Mejor accuracy → Menos pérdidas
```

## Campos en la Base de Datos

### Señales Normales
```python
{
    'asset': 'EUR/USD',
    'direction': 'CALL',
    'confidence': 0.78,
    'execution_status': 'executed',
    'trade_result': 'win'  # o 'loss'
}
```

### Señales de Aprendizaje
```python
{
    'asset': 'EUR/USD',
    'direction': 'CALL',
    'confidence': 0.78,
    'learning_mode': True,           # ✅ NUEVO
    'execution_status': 'learning_only',  # ✅ NUEVO
    'trade_result': 'learning'       # ✅ NUEVO
}
```

## Comportamiento Esperado

### Antes (Versión Vieja)
```
23:55:44 - Signal generated: True
23:55:44 - ⚠️ Trading paused: Daily loss exceeded: -10.0%
23:55:44 - Signal ignored for USD/CAD  ❌
23:55:45 - Signal generated: False   ❌ (no aprende)
```

### Después (Versión Nueva)
```
23:55:44 - Signal generated: True
23:55:44 - ⚠️ Trading paused: Daily loss exceeded: -10.0%
23:55:44 - Signal marked for ML learning only ✅
23:55:44 - 📚 Learning mode: Saving signal... ✅
23:55:45 - Signal generated: True   ✅ (sigue generando)
23:55:45 - 📚 Learning mode: Saving signal... ✅
```

## Ventajas

1. **Aprendizaje Continuo**: Los modelos ML aprenden incluso cuando el bot no opera
2. **Menos Varianza**: Más datos de entrenamiento = modelos más robustos
3. **Recuperación Más Rápida**: Modelos mejoran mientras se recupera de pérdidas
4. **Sin Riesgo**: Las señales de aprendizaje NO se ejecutan (sin gastar dinero)
5. **Estadísticas Limpias**: Las señales de aprendizaje no contaminan el historial de trading real

## Configuración

No requiere cambios en `config.json`. El sistema funciona automáticamente.

Si quieres deshabilitar las señales de aprendizaje, modifica `can_generate_learning_signals()` para retornar `False`.

## Monitoreo

Busca en los logs:
- `📚 Learning mode:` - Señal guardada para aprendizaje
- `Signal marked for ML learning` - Señal detectada como aprendizaje
- `learning_only` - Ejecución marcada como aprendizaje

## Próximos Pasos

1. El bot continuará generando **1-2 señales por activo cada 60 segundos**
2. Durante trading normal: **se ejecutan todas**
3. Durante pausa por pérdida: **se guardan 1-2 por aprendizaje**
4. Modelos ML entrenan con todos los datos
5. En la próxima sesión, los modelos serán **más inteligentes**

---
**Implementado:** 2025-12-11
**Versión:** Phase 5 + ML Learning Enhancement
