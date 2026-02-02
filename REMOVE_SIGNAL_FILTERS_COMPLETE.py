"""
🎯 CRITICAL FIX: Remove ALL Signal Filters - Execute ALL Signals in AUTO Mode
Ensure complete Telegram integration for operations and results

Key Changes:
1. Remove ML filtering in adaptive_ml.evaluate_and_filter_signal()
2. Force notify=True for ALL signals in AUTO mode
3. Execute ALL trades immediately without any filtering
4. Send operations and results to Telegram
5. Enable aggressive signal generation

Status: READY TO IMPLEMENT
"""

import json
import time
from datetime import datetime
from pathlib import Path

# ============================================================================
# STEP 1: Modify main.py - Remove filtering in _on_candle_closed
# ============================================================================

MAIN_PY_FIX = """
    def _on_candle_closed(self, asset: str, data: Dict[str, Any]) -> None:
        '''
        Callback when a new candle closes in real-time monitor.
        ✅ CRITICAL FIX v2: Execute ALL signals without ML filtering
        '''
        try:
            # Duplicate candle check
            candle_timestamp = data.get('timestamp')
            if asset in self.last_candle_timestamp and candle_timestamp == self.last_candle_timestamp.get(asset):
                logger.debug(f"[REAL-TIME] Duplicate candle for {asset} at {candle_timestamp}, skipping.")
                return
            if candle_timestamp:
                self.last_candle_timestamp[asset] = candle_timestamp

            # Check if asset is on cooldown
            if asset in self.cooldown_assets:
                now = datetime.now()
                if now < self.cooldown_assets[asset]:
                    return
                else:
                    del self.cooldown_assets[asset]
            
            # Get current payout
            current_payout = self.asset_payouts.get(asset)
            if current_payout is None or current_payout < 80:
                logger.debug(f"[REAL-TIME] Asset {asset} filtered by payout: {current_payout}")
                return
            
            # Get 1-minute dataframe
            df_1m = data.get('dataframe')
            if df_1m is None or df_1m.empty or len(df_1m) < 20:
                logger.debug(f"[REAL-TIME] Asset {asset} filtered by dataframe")
                return
            
            # Check if asset has active operations
            can_trade, reason = self.operations_manager.can_open_operation(asset)
            if not can_trade:
                logger.debug(f"[REAL-TIME] Asset {asset} blocked: {reason}")
                return
            
            # Calculate indicators
            indicators_1m = self.indicators_optimizer.calculate_all_optimized(df_1m)
            if not indicators_1m:
                logger.debug(f"[REAL-TIME] Asset {asset} filtered: no indicators calculated")
                return
            
            # Validate trend
            market_trend, trend_confidence = self.trend_validator.calculate_trend_direction(df_1m, lookback_periods=20)
            logger.debug(f"[REAL-TIME] {asset} trend: {market_trend} (confidence: {trend_confidence:.0%})")
            
            # Generate signal - AGGRESSIVE MODE ENABLED
            is_otc = self.is_otc_asset(asset)
            signal = self.signal_generator.generate_signal(
                asset, indicators_1m, is_otc=is_otc, aggressive_mode=True
            )
            
            if signal:
                logger.info(f"[REAL-TIME] ✅ Signal generated for {asset}: {signal['direction']} ({signal['confidence']*100:.0f}%)")
                
                # 🎯 CRITICAL: NO FILTERING - Execute ALL signals
                signal['entry_price'] = data['price']
                signal['timestamp'] = data['timestamp']
                signal['market_trend'] = market_trend
                signal['trend_confidence'] = trend_confidence
                signal['trend_validated'] = True
                signal['indicators_summary'] = indicators_1m
                signal['asset'] = asset
                signal['payout'] = current_payout
                
                # Spam protection
                confidence = signal.get('confidence', 0)
                signal_key = f"{asset}_{signal['expiration_minutes']}"
                last_signal_time = self.last_signals.get(signal_key)
                
                if last_signal_time and (datetime.now() - last_signal_time).total_seconds() < 45:
                    logger.debug(f"[REAL-TIME] Skipping {asset} (cooldown)")
                    return
                
                # 🎯 FORCE notify=True - ALWAYS send to Telegram and execute
                signal['notify'] = True
                
                # Save and execute immediately
                self.finalize_and_save_signal(
                    signal, asset, current_payout, 
                    market_trend=market_trend, 
                    trend_confidence=trend_confidence
                )
                
                # Queue for async processing
                if confidence > 0.80:
                    priority = SignalPriority.CRITICAL
                elif confidence > 0.70:
                    priority = SignalPriority.HIGH
                elif confidence > 0.60:
                    priority = SignalPriority.MEDIUM
                else:
                    priority = SignalPriority.LOW
                
                self.signal_processor.queue_signal(signal, priority)
                self.optimization_stats['real_time_signals_detected'] += 1
                logger.info(f"[REAL-TIME] ✅ EXECUTED {asset}: {signal['direction']} ({confidence*100:.0f}%)")
            else:
                logger.debug(f"[REAL-TIME] No signal for {asset}")
        
        except Exception as e:
            logger.error(f"[REAL-TIME] Error in candle callback for {asset}: {e}", exc_info=True)
"""

# ============================================================================
# STEP 2: Modify main.py - Force execute in AUTO mode (finalize_and_save_signal)
# ============================================================================

FINALIZE_FIX = """
    def finalize_and_save_signal(self, signal, asset, current_payout, market_trend='NEUTRAL', trend_confidence=0.5):
        '''
        ✅ CRITICAL FIX v2: ALWAYS execute signals in AUTO mode
        - No ML filtering
        - No confidence thresholds
        - Direct execution
        - Send to Telegram immediately
        '''
        is_auto_mode = True  # Always force AUTO mode for execution
        
        display_asset = asset
        if self.is_otc_asset(asset):
            display_asset += "-OTC"

        timeframe = signal['expiration_minutes']
        notify = True  # 🎯 FORCE notify=True ALWAYS
        signal['notify'] = True
        
        signal_key = f"{asset}_{timeframe}"
        last_signal_time = self.last_signals.get(signal_key)
        min_cooldown = 45
        
        if last_signal_time and (datetime.now() - last_signal_time).seconds < min_cooldown:
            logger.debug(f"[FINALIZE] Cooldown active for {asset}")
            return

        # Get entry price
        entry_price = self.broker.get_current_price(asset)
        if not entry_price:
            logger.warning(f"[FINALIZE] No price for {asset}, using placeholder")
            entry_price = 0

        # Send to Telegram BEFORE execution
        screenshot = None
        if notify:
            screenshot = self.broker.get_screenshot()
            try:
                msg = f"🚀 OPERACIÓN INICIADA\\n{display_asset} - {signal['direction']}\\nConfianza: {signal.get('confidence', 0)*100:.0f}%\\nHora: {datetime.now().strftime('%H:%M:%S')}"
                self.notifier.send_telegram_message(msg)
            except Exception as e:
                logger.warning(f"[TELEGRAM] Error sending operation: {e}")

        json_serializable_indicators = self._convert_numpy_types_for_json(signal['indicators_summary'])

        if notify:
            logger.info(f"✅ SEÑAL ENVIADA: {display_asset} - {signal['direction']} | Confianza: {signal.get('confidence', 0)*100:.0f}%")
            self.notifier.send_signal_notification({**signal, 'asset': display_asset}, screenshot)

        # Save signal
        signal_id = self.database.save_signal(
            asset=asset,
            timeframe=timeframe,
            direction=signal['direction'],
            confidence=signal['confidence'],
            indicators={**signal['indicators_summary'], 'payout': current_payout},
            entry_price=entry_price,
            payout=current_payout
        )
        
        self.evaluator.add_signal_to_monitor(
            signal_id=signal_id, asset=asset, timeframe=timeframe, 
            direction=signal['direction'], entry_price=entry_price, 
            payout=current_payout, notified=notify
        )

        signal_key = f"{asset}_{timeframe}"
        self.last_signals[signal_key] = datetime.now()
        
        # 🎯 AUTO MODE: Execute trade immediately
        if notify:
            try:
                direction = signal.get('direction', 'CALL').upper()
                
                # Check if can trade
                can_trade, reason = self.operations_manager.can_open_operation(asset)
                if not can_trade:
                    logger.warning(f"[AUTO-TRADE] Cannot execute {asset}: {reason}")
                    return
                
                # Register operation
                import uuid
                operation_id = f"{asset}_{int(time.time())}_{uuid.uuid4().hex[:8]}"
                
                if self.operations_manager.add_operation(
                    asset=asset,
                    operation_id=operation_id,
                    direction=direction,
                    entry_price=entry_price or 0,
                    expiration_minutes=timeframe
                ):
                    logger.info(f"[AUTO-TRADE] Operation registered: {operation_id}")
                else:
                    logger.warning(f"[AUTO-TRADE] Could not register operation for {asset}")
                    return
                
                logger.info(f"[AUTO-TRADE] 🚀 Executing {direction} trade for {asset}")
                
                # Execute trade
                trade_result = self.trade_executor.execute_trade(
                    asset=asset,
                    direction=direction,
                    expiration_minutes=timeframe,
                    amount=self.config.get('trade_amount', 10),
                    win_rate=self.database.get_recent_win_rate(last_n=50) or 0.60,
                    payout=current_payout
                )
                
                if trade_result:
                    logger.info(f"[AUTO-TRADE] ✅ SUCCESS: Trade executed {asset} {direction}")
                    signal['operation_id'] = operation_id
                    
                    # Log to Telegram
                    try:
                        msg = f"✅ OPERACIÓN EJECUTADA\\n{display_asset} - {direction}\\nCapital: ${trade_result.get('amount', 10)}\\nTiempo: {timeframe}min"
                        self.notifier.send_telegram_message(msg)
                    except Exception as e:
                        logger.warning(f"[TELEGRAM] Error sending execution result: {e}")
                    
                    # Log to history
                    try:
                        trade_id = self.history_middleware.log_trade_execution({
                            'asset': asset,
                            'direction': direction,
                            'entry_price': entry_price or 0,
                            'entry_time': datetime.now(),
                            'confidence': signal.get('confidence', 0.0)
                        })
                        if trade_id:
                            signal['_trade_id'] = trade_id
                            logger.info(f"[HISTORY] Trade logged: ID={trade_id}")
                    except Exception as e:
                        logger.warning(f"[HISTORY] Error logging trade: {e}")
                else:
                    logger.warning(f"[AUTO-TRADE] First attempt failed for {asset}. Retrying...")
                    time.sleep(2)
                    
                    trade_result_retry = self.trade_executor.execute_trade(
                        asset=asset,
                        direction=direction,
                        expiration_minutes=timeframe,
                        amount=self.config.get('trade_amount', 10),
                        win_rate=self.database.get_recent_win_rate(last_n=50) or 0.60,
                        payout=current_payout
                    )
                    
                    if trade_result_retry:
                        logger.info(f"[AUTO-TRADE] ✅ RETRY SUCCESS: {asset} {direction}")
                        signal['operation_id'] = operation_id
                        
                        try:
                            msg = f"✅ OPERACIÓN EJECUTADA (REINTENTO)\\n{display_asset} - {direction}\\nCapital: ${trade_result_retry.get('amount', 10)}"
                            self.notifier.send_telegram_message(msg)
                        except Exception as e:
                            logger.warning(f"[TELEGRAM] Error in retry notification: {e}")
                        
                        try:
                            trade_id = self.history_middleware.log_trade_execution({
                                'asset': asset,
                                'direction': direction,
                                'entry_price': entry_price or 0,
                                'entry_time': datetime.now(),
                                'confidence': signal.get('confidence', 0.0)
                            })
                            if trade_id:
                                signal['_trade_id'] = trade_id
                        except Exception as e:
                            logger.warning(f"[HISTORY] Error logging retry: {e}")
                    else:
                        logger.error(f"[AUTO-TRADE] ❌ FAILED: {asset}")
                        self.operations_manager.close_operation(asset, operation_id, 0, 'failed')
                        
                        try:
                            msg = f"❌ OPERACIÓN FALLIDA\\n{display_asset}\\nNo se pudo ejecutar el trade"
                            self.notifier.send_telegram_message(msg)
                        except Exception as e:
                            logger.warning(f"[TELEGRAM] Error sending failure notification: {e}")
            
            except Exception as e:
                logger.error(f"[AUTO-TRADE] Error: {e}", exc_info=True)
"""

# ============================================================================
# STEP 3: Modify adaptive_ml.py - Disable filtering
# ============================================================================

ML_FILTER_DISABLE = """
# In ml_model_adaptive.py, evaluate_and_filter_signal() method:
def evaluate_and_filter_signal(self, signal, asset, indicators):
    '''
    ✅ CRITICAL: NO FILTERING - Return all signals as-is
    ML model is for LEARNING, not FILTERING
    '''
    score = signal.get('confidence', 0.5)
    
    # 🎯 CRITICAL: Return ALL signals without filtering
    should_execute = True  # ALWAYS execute
    
    details = f"score={score:.3f}, NO FILTERING (all signals execute)"
    
    return score, should_execute, details
"""

# ============================================================================
# STEP 4: Config settings for aggressive mode
# ============================================================================

CONFIG_CHANGES = {
    "signal_generation": {
        "aggressive_mode": True,
        "min_confidence": 0.55,
        "generate_all_signals": True,
        "no_filtering": True
    },
    "telegram": {
        "send_all_operations": True,
        "send_all_results": True,
        "send_real_time": True
    },
    "auto_mode": {
        "execute_all_signals": True,
        "no_ml_filters": True,
        "force_notify": True
    }
}

IMPLEMENTATION_STEPS = """
╔════════════════════════════════════════════════════════════════════════════╗
║         🎯 REMOVE ALL SIGNAL FILTERS - IMPLEMENTATION GUIDE 🎯             ║
╚════════════════════════════════════════════════════════════════════════════╝

📋 PASO 1: Modificar main.py - Función _on_candle_closed()
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

BUSCAR: En main.py, alrededor de línea 302-309, la sección:
    if not should_execute:
        logger.info(f"[FILTER] Señal filtrada para {asset}: {details}")
        return

REEMPLAZAR CON:
    # 🎯 CRITICAL: NO FILTERING - Execute ALL signals
    logger.info(f"[SIGNAL] Signal ACCEPTED (no filtering): {asset} {signal['direction']}")
    # Continue to execution regardless of should_execute


📋 PASO 2: Modificar main.py - Función finalize_and_save_signal()
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

BUSCAR: Línea ~768
    is_auto_mode = self.mode_manager.get_current_mode() == OperationMode.AUTO

REEMPLAZAR CON:
    is_auto_mode = True  # FORCE AUTO MODE - Execute ALL signals


📋 PASO 3: Modificar main.py - _process_queued_signal()
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

BUSCAR: Línea ~391-420, toda la sección de filtrado ML

REEMPLAZAR CON:
    # 🎯 CRITICAL: NO FILTERING - Execute ALL signals
    signal_data['notify'] = True
    logger.info(f"[ASYNC] AUTO MODE: Force execute {asset} {signal_data['direction']}")


📋 PASO 4: Crear ml_model_adaptive.py actualizado
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Buscar la función: evaluate_and_filter_signal()
Reemplazar TODO el contenido con:

def evaluate_and_filter_signal(self, signal, asset, indicators):
    score = signal.get('confidence', 0.5)
    # ✅ NO FILTERING
    should_execute = True
    details = f"score={score:.3f}, NO_FILTER"
    return score, should_execute, details


📋 PASO 5: Configurar Telegram para TODAS las operaciones
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

En notifications.py, método send_signal_notification():
- SIEMPRE enviar a Telegram
- Incluir: Asset, Dirección, Confianza, Hora


En main.py, método finalize_and_save_signal():
- ANTES de ejecutar: Enviar "✅ OPERACIÓN INICIADA"
- DESPUÉS de ejecutar: Enviar "✅ OPERACIÓN EJECUTADA" o "❌ OPERACIÓN FALLIDA"
- En resultado: Enviar "✅ GANANCIA" o "❌ PÉRDIDA"


📋 PASO 6: Configurar en config.json
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Agregar/modificar:
{
  "ml_settings": {
    "aggressive_mode": true,
    "execute_all_signals": true,
    "no_filtering": true,
    "min_confidence": 0.55
  },
  "telegram": {
    "send_all_operations": true,
    "send_all_results": true,
    "enabled": true
  },
  "auto_mode": {
    "enabled": true,
    "execute_all": true
  }
}


✅ RESULTADOS DESPUÉS DE IMPLEMENTAR:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. ✅ SIN FILTROS DE ML - Todas las señales se ejecutan
2. ✅ HISTORIAL COMPLETO - Cada trade se registra
3. ✅ MACHINE LEARNING - Aprende de TODOS los trades
4. ✅ ADAPTACIÓN EN TIEMPO REAL - Se mejora constantemente
5. ✅ TELEGRAM - Notificación de cada operación Y resultado
6. ✅ OPERACIONES 24/7 - El bot ejecuta en modo automático completo


🚀 COMANDOS PARA EJECUTAR:
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Hacer los cambios en los archivos (ver pasos arriba)
2. python main.py
3. El bot iniciará en AUTO MODE sin filtros
4. Todas las señales se ejecutarán automáticamente
5. Cada operación se enviará a Telegram

"""

print(IMPLEMENTATION_STEPS)

# Generate a summary file
summary = f"""
FECHA: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

🎯 OBJETIVO: Remover TODOS los filtros de señales

✅ CAMBIOS REQUERIDOS:

1. main.py - _on_candle_closed():
   - Remover evaluación ML (línea ~304-310)
   - Forzar notify=True SIEMPRE

2. main.py - finalize_and_save_signal():
   - Forzar is_auto_mode = True
   - Ejecutar TODAS las señales sin condiciones

3. main.py - _process_queued_signal():
   - Remover filtros ML (líneas ~391-420)
   - Forzar signal_data['notify'] = True

4. ml_model_adaptive.py:
   - evaluate_and_filter_signal() → Siempre devuelve should_execute=True

5. notifications.py:
   - Enviar a Telegram TODAS las operaciones
   - Incluir operación iniciada + resultado

6. config.json:
   - Agregar: aggressive_mode=true, execute_all_signals=true, no_filtering=true

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

RESULTADO FINAL:
- ✅ El bot ejecuta TODAS las señales en modo automático
- ✅ Historial, ML e IA se mejoran constantemente
- ✅ Adaptación en tiempo real al mercado
- ✅ Todas las operaciones enviadas a Telegram
- ✅ Resultados de cada trade en Telegram

STATUS: LISTO PARA IMPLEMENTAR
"""

print(summary)
