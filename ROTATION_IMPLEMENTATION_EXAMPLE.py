"""
Ejemplo Completo de Integración del Sistema de Rotación de Activos

Este archivo muestra exactamente cómo integrar AssetRotationManager en main.py
Copiar y pegar los fragmentos en los lugares indicados
"""

# ============================================================================
# PASO 1: IMPORTAR EN MAIN.PY (alrededor de línea 30)
# ============================================================================

from asset_rotation_manager import AssetRotationManager


# ============================================================================
# PASO 2: INICIALIZAR EN __init__ (alrededor de línea 135-170)
# ============================================================================

class TradingBot:
    def __init__(self, config_path: str = 'config.json') -> None:
        # ... código existente ...
        
        # Nueva línea: Asset rotation manager
        self.rotation_manager = AssetRotationManager(
            max_operations_per_rotation=3,
            ml_confidence_threshold=0.65  # 65% mínimo de confianza ML
        )
        logger.info("🔄 AssetRotationManager initialized - 3 operations max per asset rotation")


# ============================================================================
# PASO 3: MODIFICAR process_signal_candidate()
# ============================================================================

def process_signal_candidate(self, asset_data, timeframe, df):
    """
    Procesa un candidato de señal con validación de rotación
    Integra el nuevo sistema de límite de operaciones
    """
    
    asset = asset_data['asset']
    payout = asset_data['payout']
    
    # ... código existente para generar señal ...
    signal = {
        'asset': asset,
        'direction': 'CALL',  # o PUT
        'entry_price': 1.0850,
        'timeframe': timeframe,
        'confidence': 0.75,
        'ml_probability': 0.75,
        'indicators': {...}
    }
    
    # ✅ NUEVO: Validar que la señal cumpla con requisitos de rotación
    # ============================================================
    
    ml_confidence = signal.get('ml_probability', signal.get('confidence', 0.5))
    
    # 1. Validar confianza ML y disponibilidad del activo
    can_execute, reason = self.rotation_manager.can_execute_signal(asset, ml_confidence)
    
    if not can_execute:
        print(f"   [ROTATION] ⛔ Señal rechazada para {asset}: {reason}")
        # Log detallado
        logger.info(f"[SIGNAL] Signal rejected for {asset} | Reason: {reason}")
        return None  # No procesar señal
    
    # 2. Crear ID único para la operación
    import time
    operation_id = f"{asset}_{timeframe}_{int(time.time() * 1000)}"
    
    # 3. Registrar operación en rotation manager
    success = self.rotation_manager.register_operation(
        asset=asset,
        operation_id=operation_id,
        direction=signal['direction'],
        entry_price=signal['entry_price'],
        ml_confidence=ml_confidence,
        timeframe_minutes=timeframe
    )
    
    if not success:
        print(f"   [ROTATION] ⛔ Could not register operation for {asset}")
        logger.error(f"[ROTATION] Failed to register operation {operation_id} for {asset}")
        return None
    
    # 4. Actualizar señal con ID de operación (para tracking)
    signal['operation_id'] = operation_id
    
    # ============================================================
    # Resto del código existente para ejecutar la señal
    # ============================================================
    
    print(f"   ✅ Señal aprobada y registrada:")
    print(f"      Asset: {asset}")
    print(f"      Direction: {signal['direction']}")
    print(f"      ML Confidence: {ml_confidence*100:.1f}%")
    print(f"      Entry Price: {signal['entry_price']:.5f}")
    
    # Enviar a evaluator para monitoreo
    self.evaluator.add_signal_to_monitor(
        signal_id=operation_id,
        asset=asset,
        timeframe=timeframe,
        direction=signal['direction'],
        entry_price=signal['entry_price'],
        payout=payout,
        notified=True
    )
    
    # Enviar notificación a Telegram
    try:
        self.notifier.send_telegram_message(
            f"🎯 Nueva Operación Registrada\n"
            f"Asset: {asset}\n"
            f"Direction: {signal['direction']}\n"
            f"ML Confidence: {ml_confidence*100:.1f}%\n"
            f"Rotation: {self.rotation_manager.get_rotation_progress(asset)['operations_count']}/3"
        )
    except:
        pass
    
    # Enviar a interfaz web
    try:
        requests.post(
            f"http://{self.config['web_server']['host']}:{self.config['web_server']['port']}/api/signal",
            json={
                'signal_id': operation_id,
                'asset': asset,
                'direction': signal['direction'],
                'timeframe': timeframe,
                'entry_price': signal['entry_price'],
                'ml_probability': ml_confidence,
                'status': 'active'
            },
            timeout=1
        )
    except:
        pass
    
    return signal


# ============================================================================
# PASO 4: MODIFICAR handle_signal_result()
# ============================================================================

def handle_signal_result(self, asset: str, result: str) -> None:
    """
    Callback que se ejecuta cuando una señal se evalúa (WIN/LOSS/DRAW)
    Ahora también notifica al rotation manager
    """
    
    # ... código existente de gestión de pérdidas ...
    
    current_level = self.risk_levels.get(asset, 1)
    max_risk_level = self.config.get('risk_management', {}).get('max_risk_level', 3)
    
    if result == 'loss':
        self.loss_streaks[asset] = self.loss_streaks.get(asset, 0) + 1
        self.risk_levels[asset] = 1
        print(f"   🔻 Loss recorded for {asset}")
    elif result == 'win':
        self.risk_levels[asset] = min(current_level + 1, max_risk_level)
        print(f"   🔺 Win recorded for {asset}")
        self.loss_streaks[asset] = 0
    
    # ✅ NUEVO: Notificar al rotation manager sobre cierre de operación
    # ================================================================
    
    active_ops = self.rotation_manager.active_operations.get(asset, [])
    
    if active_ops:
        # Encontrar la operación más reciente en estado activo
        for op in sorted(active_ops, key=lambda x: x['entry_time']):
            if op['status'] == 'active':
                # Obtener precio actual (o último precio conocido)
                exit_price = self.broker.get_current_price(asset)
                if exit_price is None:
                    exit_price = op['entry_price']  # Fallback
                
                # Cerrar operación en rotation manager
                self.rotation_manager.close_operation(
                    asset=asset,
                    operation_id=op['id'],
                    result=result,
                    exit_price=exit_price
                )
                
                # Log progress
                progress = self.rotation_manager.get_rotation_progress(asset)
                print(f"   [ROTATION] {asset} Progress: {progress['operations_count']}/{progress['max_operations']}")
                
                # Si rotación está completa, informar
                if progress['rotation_complete']:
                    print(f"   [ROTATION] ⚠️ ROTATION COMPLETE for {asset} - {progress['operations_count']}/{progress['max_operations']}")
                    logger.warning(f"[ROTATION] Asset {asset} has completed rotation cycle")
                
                break  # Solo cerrar una operación
    
    # ================================================================
    # Resto de código existente
    # ================================================================
    
    if self.loss_streaks.get(asset, 0) >= 3:
        cooldown_minutes = self.config.get('risk_management', {}).get('cooldown_minutes', 30)
        self.cooldown_assets[asset] = datetime.now() + timedelta(minutes=cooldown_minutes)
        print(f"   🛑 STOP-LOSS: {asset} paused for {cooldown_minutes} minutes")
        self.loss_streaks[asset] = 0


# ============================================================================
# PASO 5: CONTROLAR CAMBIO DE ACTIVOS
# ============================================================================

def change_asset(self, new_asset: str) -> bool:
    """
    Cambia el activo actual en el gráfico
    Valida que no haya operaciones activas en ambos activos
    """
    
    try:
        current_asset = self.broker.get_current_chart_asset()
        
        # ✅ NUEVO: Validar rotación antes de cambiar
        # =============================================
        
        can_switch, reason = self.rotation_manager.can_switch_asset(current_asset, new_asset)
        
        if not can_switch:
            print(f"   [ROTATION] 🔒 Cannot switch to {new_asset}: {reason}")
            logger.warning(f"[ROTATION] Asset switch blocked: {reason}")
            return False
        
        print(f"   [ROTATION] ✅ Switching from {current_asset} to {new_asset}")
        
        # =============================================
        # Cambiar de activo (código existente)
        # =============================================
        
        if current_asset != new_asset:
            self.broker.change_asset_on_chart(new_asset)
            time.sleep(1.5)  # Esperar a que carguen datos
            
            print(f"   ✅ Chart switched to {new_asset}")
            return True
        
        return True
        
    except Exception as e:
        logger.error(f"[ROTATION] Error changing asset: {e}")
        return False


# ============================================================================
# PASO 6: MONITORING Y REPORTING (OPCIONAL)
# ============================================================================

def log_rotation_status(self) -> None:
    """
    Función helper para loguear estado actual del rotation manager
    Llamar periódicamente (ej. cada 30 segundos en el trading loop)
    """
    
    report = self.rotation_manager.get_status_report()
    logger.info(report)
    print(report)
    
    locked_assets = self.rotation_manager.get_locked_assets()
    if locked_assets:
        print(f"   🔒 Currently Locked Assets: {', '.join(locked_assets)}")


def reset_asset_cycle(self, asset: str) -> None:
    """
    Reset manual del ciclo de rotación de un activo
    Usar después de completar un ciclo de 3 operaciones
    """
    
    progress = self.rotation_manager.get_rotation_progress(asset)
    
    if progress['rotation_complete']:
        print(f"   [ROTATION] Resetting {asset} rotation cycle")
        self.rotation_manager.reset_asset_rotation(asset)
        print(f"   [ROTATION] ✅ {asset} rotation reset - ready for new cycle")
        
        # Notificar
        logger.info(f"[ROTATION] Asset {asset} rotation cycle reset")
    else:
        print(f"   [ROTATION] Cannot reset {asset} - cycle not complete ({progress['operations_count']}/{progress['max_operations']})")


# ============================================================================
# PASO 7: INTEGRAR EN run_trading_loop_parallel() (OPCIONAL)
# ============================================================================

def run_trading_loop_parallel(self) -> None:
    """
    Loop principal de trading
    Agrega logging de rotación cada 30 segundos
    """
    
    last_rotation_log = datetime.now()
    
    while self.running:
        try:
            # ... código existente del loop ...
            
            # Loguear estado de rotación cada 30 segundos
            now = datetime.now()
            if (now - last_rotation_log).total_seconds() > 30:
                self.log_rotation_status()
                last_rotation_log = now
            
            # ... resto del loop ...
            
            time.sleep(1)
            
        except Exception as e:
            logger.error(f"[LOOP] Error in trading loop: {e}")
            time.sleep(5)


# ============================================================================
# EJEMPLO DE FLUJO COMPLETO
# ============================================================================

"""
ESCENARIO: Bot tradea EURUSD, GBPUSD, USDJPY en rotación

1. EURUSD - Señal con ML 78%
   ✅ can_execute_signal(EURUSD, 0.78) = True
   ✅ register_operation() - Bloquea EURUSD
   EURUSD Status: 🔒 LOCKED | 1/3 ops
   
2. Esperar 5 minutos
   Operación expira → WIN
   ✅ handle_signal_result(EURUSD, 'win')
   ✅ close_operation() - Si no hay más ops activas, desbloquea
   EURUSD Status: 🔓 UNLOCKED | 1/3 ops (ciclo continúa)
   
3. Siguiente señal EURUSD con ML 82%
   ✅ can_execute_signal(EURUSD, 0.82) = True (aún quedan 2/3)
   ✅ register_operation()
   EURUSD Status: 🔒 LOCKED | 2/3 ops
   
4. Siguiente señal EURUSD con ML 71%
   ✅ can_execute_signal(EURUSD, 0.71) = True (última de 3)
   ✅ register_operation()
   EURUSD Status: 🔒 LOCKED | 3/3 ops [ROTATION LIMIT REACHED]
   
5. Nueva señal EURUSD con ML 85%
   ❌ can_execute_signal(EURUSD, 0.85) = False
   ❌ "Rotation limit reached (3/3)"
   
6. Bot intenta cambiar a GBPUSD
   ✅ can_switch_asset(EURUSD, GBPUSD) = True
   Cambio exitoso
   
7. Todas las operaciones de EURUSD se cierran
   ✅ EURUSD queda en 🔓 UNLOCKED | 3/3 ops (ciclo completado)
   
8. Para reiniciar EURUSD:
   reset_asset_rotation(EURUSD)
   EURUSD Estado: 🔓 UNLOCKED | 0/3 ops (nuevo ciclo)
"""
