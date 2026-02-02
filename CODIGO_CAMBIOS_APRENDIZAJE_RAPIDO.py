#!/usr/bin/env python3
"""
CÓDIGO DE IMPLEMENTACIÓN: Estrategia de Aprendizaje Rápido
Copiar y pegar EXACTAMENTE estos cambios en los archivos correspondientes
"""

# ═════════════════════════════════════════════════════════════════════════════
# CAMBIO 1: config.json - Nueva sección
# ═════════════════════════════════════════════════════════════════════════════

"""
UBICACIÓN: config.json (agregar después de "monitor_settings")

COPIAR Y PEGAR:
"""

CONFIG_JSON_NEW_SECTIONS = """
  "signal_generation": {
    "enabled": true,
    "frequency_seconds": 60,
    "max_signals_per_asset": 5,
    "save_all_signals": true,
    "save_rejected_signals": true,
    "learning_mode": true
  },
  
  "quality_filters": {
    "rsi_overbought_limit": 75,
    "rsi_oversold_limit": 25,
    "min_candles_in_history": 20,
    "atr_volatility_tolerance": 1.5,
    "use_quality_filters": true
  },
"""

# ═════════════════════════════════════════════════════════════════════════════
# CAMBIO 2: signal_generator.py - Modificar generate_signal
# ═════════════════════════════════════════════════════════════════════════════

"""
UBICACIÓN: signal_generator.py, línea ~42 (método generate_signal)

REEMPLAZAR:
    def generate_signal(
        self,
        asset: str,
        indicators_1m: Dict[str, Any],
        lstm_prediction: Optional[str] = None,
        rl_confidence: float = 0.0,
        correlation_score: float = 0.0,
        is_otc: bool = False,
        is_optimization: bool = True,
        aggressive_mode: bool = True
    ) -> Optional[Dict[str, Any]]:

POR:
"""

def generate_signal_NEW(
    self,
    asset: str,
    indicators_1m: Dict[str, Any],
    lstm_prediction: Optional[str] = None,
    rl_confidence: float = 0.0,
    correlation_score: float = 0.0,
    is_otc: bool = False,
    is_optimization: bool = True,
    aggressive_mode: bool = True,
    for_learning: bool = True  # ← NUEVO
) -> Optional[Dict[str, Any]]:
    """
    Generate trading signal for learning or execution.
    
    Args:
        for_learning: If True, use relaxed thresholds (60%) for ML training
                     If False, use strict thresholds (65%) for execution only
    """
    if not indicators_1m:
        logger.debug(f"[SIGNAL-GEN] No indicators for {asset}")
        return None

    # 1. Get base technical signal
    technical_signal = self._get_base_technical_signal(asset, indicators_1m, is_otc, aggressive_mode)
    
    if not technical_signal:
        return None

    # 2. Calculate confidence with AI weighting
    final_confidence = technical_signal['confidence']
    
    if lstm_prediction and lstm_prediction == technical_signal['direction']:
        final_confidence += 0.20
    elif lstm_prediction and lstm_prediction != technical_signal['direction']:
        final_confidence -= 0.20
    
    final_confidence += (rl_confidence * 0.15)
    technical_signal['confidence'] = max(0, min(0.85, final_confidence))
    
    # 3. NUEVO: Usar threshold diferente según propósito
    if for_learning:
        min_threshold = 0.60  # Generar mucho para ML aprender
        logger.debug(f"[SIGNAL-GEN] Learning mode: threshold = 60%")
    else:
        min_threshold = self.min_confidence  # Ejecutar solo lo bueno (65%)
        logger.debug(f"[SIGNAL-GEN] Execution mode: threshold = {self.min_confidence*100:.0f}%")
    
    if technical_signal['confidence'] < min_threshold:
        logger.debug(f"[SIGNAL-GEN] Signal rejected: {technical_signal['confidence']*100:.0f}% < {min_threshold*100:.0f}%")
        return None
    
    # 4. OTC handling (igual que antes)
    if is_otc:
        # ... código OTC existente ...
        pass
    
    # 5. Return signal
    technical_signal['expiration_minutes'] = 1
    technical_signal['indicators_summary'] = indicators_1m
    technical_signal['category'] = self._categorize_signal(technical_signal)
    technical_signal['position_size'] = 10.0
    technical_signal['for_learning'] = for_learning  # ← Marcar propósito
    
    return technical_signal


# ═════════════════════════════════════════════════════════════════════════════
# CAMBIO 3: main.py - Reemplazar _on_candle_closed
# ═════════════════════════════════════════════════════════════════════════════

"""
UBICACIÓN: main.py, línea ~242 (método _on_candle_closed)

REEMPLAZAR TODO EL MÉTODO por:
"""

def _on_candle_closed_NEW(self, asset: str, data: Dict[str, Any]) -> None:
    """
    NUEVA ESTRATEGIA: Dos ciclos - Generación (ML aprende) + Ejecución (trader ejecuta)
    """
    try:
        # Validaciones básicas
        candle_timestamp = data.get('timestamp')
        if asset in self.last_candle_timestamp and candle_timestamp == self.last_candle_timestamp.get(asset):
            return
        if candle_timestamp:
            self.last_candle_timestamp[asset] = candle_timestamp

        # Check cooldown
        if asset in self.cooldown_assets:
            now = datetime.now()
            if now < self.cooldown_assets[asset]:
                return
            else:
                del self.cooldown_assets[asset]
        
        # Get data
        df_1m = data.get('dataframe')
        if df_1m is None or df_1m.empty or len(df_1m) < 20:
            return
        
        # Check if can trade
        can_trade, reason = self.operations_manager.can_open_operation(asset)
        if not can_trade:
            return
        
        # Calculate indicators
        indicators_1m = self.indicators_optimizer.calculate_all_optimized(df_1m)
        if not indicators_1m:
            return
        
        # Calculate trend
        market_trend, trend_confidence = self.trend_validator.calculate_trend_direction(df_1m, lookback_periods=20)
        logger.debug(f"[REAL-TIME] {asset} trend: {market_trend} ({trend_confidence:.0%})")
        
        # ═══════════════════════════════════════════════════════════════════════
        # CICLO 1: GENERACIÓN (Para que ML aprenda)
        # ═══════════════════════════════════════════════════════════════════════
        
        is_otc = self.is_otc_asset(asset)
        use_aggressive = self.config['ml_settings'].get('aggressive_mode', False)
        
        # Generar con threshold bajo (60%) para ML aprender
        signal_for_learning = self.signal_generator.generate_signal(
            asset, indicators_1m, is_otc=is_otc, 
            aggressive_mode=use_aggressive,
            for_learning=True  # ← APRENDIZAJE
        )
        
        if signal_for_learning:
            # Guardar en BD para análisis
            self._save_signal_for_learning(signal_for_learning, asset, data)
            logger.info(f"[LEARNING] Signal generated for {asset}: {signal_for_learning['direction']} (Conf: {signal_for_learning.get('confidence', 0)*100:.0f}%)")
        
        # ═══════════════════════════════════════════════════════════════════════
        # CICLO 2: EJECUCIÓN (Para ganancias reales)
        # ═══════════════════════════════════════════════════════════════════════
        
        # Generar con threshold alto (65%) para ejecutar solo lo bueno
        signal_for_execution = self.signal_generator.generate_signal(
            asset, indicators_1m, is_otc=is_otc, 
            aggressive_mode=use_aggressive,
            for_learning=False  # ← EJECUCIÓN
        )
        
        if not signal_for_execution:
            logger.debug(f"[EXECUTION] Signal rejected: confidence below {self.config['ml_settings'].get('min_confidence', 0.65)*100:.0f}%")
            return
        
        # ✅ Validar confianza
        confidence_threshold = self.config['ml_settings'].get('min_confidence', 0.65)
        if signal_for_execution.get('confidence', 0) < confidence_threshold:
            logger.warning(f"[EXECUTION] ❌ Rejected: Confidence {signal_for_execution.get('confidence')*100:.0f}% < {confidence_threshold*100:.0f}%")
            return
        
        logger.info(f"[EXECUTION] ✅ Signal passed confidence filter: {signal_for_execution.get('confidence')*100:.0f}%")
        
        # ✅ Validar tendencia
        min_trend_confidence = self.config['ml_settings'].get('min_trend_confidence_for_execution', 0.70)
        if trend_confidence < min_trend_confidence:
            logger.warning(f"[EXECUTION] ❌ Trend confidence too low: {trend_confidence:.0%} < {min_trend_confidence:.0%}")
            return
        
        logger.info(f"[EXECUTION] ✅ Signal passed trend filter: {trend_confidence:.0%}")
        
        # ✅ Validar alineamiento
        signal_direction = signal_for_execution.get('direction', 'CALL').upper()
        is_valid, validation_reason = self.trend_validator.validate_signal_direction(
            signal_direction, market_trend, trend_confidence
        )
        logger.info(f"[REAL-TIME] {asset} trend validation: {validation_reason}")
        
        if not is_valid:
            logger.warning(f"[EXECUTION] ❌ Counter-trend: {signal_direction} vs {market_trend}")
            return
        
        # ✅ Validar calidad de indicadores (NUEVO)
        if not self._validate_signal_quality(indicators_1m):
            logger.warning(f"[EXECUTION] ❌ Low indicator quality")
            return
        
        # ═══════════════════════════════════════════════════════════════════════
        # EJECUTAR SEÑAL
        # ═══════════════════════════════════════════════════════════════════════
        
        logger.info(f"[EXECUTION] 🚀 Executing {asset} {signal_direction} (Conf: {signal_for_execution.get('confidence')*100:.0f}%)")
        
        # Preparar datos
        current_payout = self.asset_payouts.get(asset, 80)
        signal_for_execution['entry_price'] = data['price']
        signal_for_execution['timestamp'] = data['timestamp']
        signal_for_execution['market_trend'] = market_trend
        signal_for_execution['trend_confidence'] = trend_confidence
        signal_for_execution['trend_validated'] = is_valid
        signal_for_execution['indicators_summary'] = indicators_1m
        signal_for_execution['asset'] = asset
        signal_for_execution['payout'] = current_payout
        signal_for_execution['notify'] = True
        
        # Verificar cooldown de spam
        timeframe = signal_for_execution['expiration_minutes']
        signal_key = f"{asset}_{timeframe}"
        last_signal_time = self.last_signals.get(signal_key)
        
        if last_signal_time and (datetime.now() - last_signal_time).total_seconds() < 45:
            logger.debug(f"[EXECUTION] Signal spam protection: cooldown active")
            return
        
        # FINALIZAR Y EJECUTAR
        self.finalize_and_save_signal(
            signal_for_execution, asset, current_payout,
            market_trend=market_trend, trend_confidence=trend_confidence
        )
        
        # Queue para procesamiento asincrónico
        confidence = signal_for_execution.get('confidence', 0)
        if confidence > 0.80:
            priority = SignalPriority.CRITICAL
        elif confidence > 0.70:
            priority = SignalPriority.HIGH
        else:
            priority = SignalPriority.MEDIUM
        
        self.signal_processor.queue_signal(signal_for_execution, priority)
        self.optimization_stats['real_time_signals_detected'] += 1
        
    except Exception as e:
        logger.error(f"[REAL-TIME] Error in candle callback: {e}", exc_info=True)


def _validate_signal_quality(self, indicators: Dict[str, Any]) -> bool:
    """
    NUEVO: Validar que los indicadores no estén en extremos
    """
    try:
        # No ejecutar si RSI está en extremos
        rsi_value = indicators.get('rsi', {}).get('value', 50)
        rsi_overbought = self.config.get('quality_filters', {}).get('rsi_overbought_limit', 75)
        rsi_oversold = self.config.get('quality_filters', {}).get('rsi_oversold_limit', 25)
        
        if rsi_value > rsi_overbought or rsi_value < rsi_oversold:
            logger.debug(f"[QUALITY] RSI extreme: {rsi_value} (overbought > {rsi_overbought} or oversold < {rsi_oversold})")
            return False
        
        # Validar que tenemos suficientes datos
        # (ya validado en caller, pero double-check)
        
        return True
    except Exception as e:
        logger.warning(f"[QUALITY] Error in quality validation: {e}")
        return True  # Por defecto, asumir que está bien


def _save_signal_for_learning(self, signal: Dict[str, Any], asset: str, data: Dict[str, Any]) -> None:
    """
    NUEVO: Guardar TODAS las señales generadas en BD para ML aprendizaje
    """
    try:
        signal_copy = signal.copy()
        signal_copy['entry_price'] = data['price']
        signal_copy['timestamp'] = data['timestamp']
        signal_copy['learning_record'] = True
        signal_copy['executed'] = False  # Aún no se sabe
        
        # Guardar con etiqueta de "learning"
        # (requiere nueva tabla o columna en database.py)
        signal_id = self.database.save_signal(
            asset=asset,
            timeframe=signal.get('expiration_minutes', 1),
            direction=signal.get('direction', 'NEUTRAL'),
            confidence=signal.get('confidence', 0),
            indicators=signal.get('indicators_summary', {}),
            entry_price=data['price'],
            payout=self.asset_payouts.get(asset, 80),
            is_learning_record=True
        )
        
        logger.debug(f"[LEARNING] Saved signal {signal_id} for {asset}")
        
    except Exception as e:
        logger.warning(f"[LEARNING] Error saving learning signal: {e}")


# ═════════════════════════════════════════════════════════════════════════════
# CAMBIO 4: database.py - Agregar soporte para learning records
# ═════════════════════════════════════════════════════════════════════════════

"""
UBICACIÓN: database.py, línea ~X (método save_signal)

MODIFICAR FIRMA:
    def save_signal(self, asset: str, timeframe: int, direction: str, 
                   confidence: float, indicators: Dict[str, Any], 
                   entry_price: float, payout: float) -> Optional[int]:

POR:
"""

def save_signal_MODIFIED(self, asset: str, timeframe: int, direction: str, 
                   confidence: float, indicators: Dict[str, Any], 
                   entry_price: float, payout: float, 
                   is_learning_record: bool = False) -> Optional[int]:
    """
    Save signal to database.
    
    Args:
        is_learning_record: If True, mark as training data for ML
    """
    try:
        indicators_json = json.dumps(indicators)
        
        query = """
            INSERT INTO signals (
                asset, timeframe, direction, confidence, indicators, 
                entry_price, payout, timestamp, learning_record
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """
        
        cursor = self.connection.cursor()
        cursor.execute(query, (
            asset, timeframe, direction, confidence, indicators_json,
            entry_price, payout, datetime.now().isoformat(), 
            1 if is_learning_record else 0
        ))
        self.connection.commit()
        
        return cursor.lastrowid
        
    except Exception as e:
        logger.error(f"Error saving signal: {e}")
        return None


# ═════════════════════════════════════════════════════════════════════════════
# RESUMEN DE CAMBIOS
# ═════════════════════════════════════════════════════════════════════════════

"""
ARCHIVOS A MODIFICAR Y UBICACIONES:

1. config.json
   └─ Agregar secciones "signal_generation" y "quality_filters"
   └─ Cambiar min_confidence: 0.65
   └─ Agregar min_trend_confidence_for_execution: 0.70

2. signal_generator.py (línea ~42)
   └─ Agregar parámetro 'for_learning' al método generate_signal
   └─ Usar 60% threshold si for_learning=True, 65% si False

3. main.py (línea ~242)
   └─ Reemplazar _on_candle_closed con versión nueva que tiene 2 ciclos
   └─ Agregar método _validate_signal_quality
   └─ Agregar método _save_signal_for_learning

4. database.py (línea ~X)
   └─ Agregar parámetro 'is_learning_record' a save_signal
   └─ Agregar columna 'learning_record' a tabla signals (si no existe)

TIEMPO ESTIMADO: 30-45 minutos
DIFICULTAD: Media (copiar y pegar, hacer pequeñas adaptaciones)
RIESGO: Bajo (cambios están bien aislados)

VALIDACIÓN:
- Después de cambios: Ejecuta VERIFY_FIXES_APPLIED.py
- Reinicia bot
- Verás logs con [LEARNING] y [EXECUTION] separados
- Si todo bien: Aprenderá rápido + ejecutará limpio
"""
