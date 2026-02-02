"""
Signal Generator Module
Generates trading signals from technical indicators and market conditions.

Type Hints: Phase 3 Implementation
- All methods have complete type annotations
- Dict returns properly typed
- Proper handling of optional values
"""

from typing import Dict, Optional, Tuple, Any, Literal
import numpy as np
from datetime import datetime

class SignalGenerator:
    """Generates trading signals from technical indicators."""

    def __init__(self, config: Dict[str, Any]) -> None:
        """
        Initialize signal generator with configuration.
        
        Args:
            config: Configuration dictionary containing ML settings
        """
        self.config = config
        self.min_confidence = config['ml_settings']['min_confidence']
    
    def generate_signal(
        self,
        asset: str,
        indicators_1m: Dict[str, Any],
        is_otc: bool = False,
        is_optimization: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Generate a trading signal from indicators.
        
        Args:
            asset: Asset symbol (e.g., 'EUR/USD')
            indicators_1m: Dictionary of 1-minute indicators
            is_otc: Whether trading OTC markets
            is_optimization: Optimization mode (relaxed criteria)
        
        Returns:
            Signal dictionary with asset, direction, confidence, or None if no signal
        """
        if not indicators_1m:
            return None
    
        # ✅ ENFOQUE ÚNICO PARA OTC: SOLO REVERSIÓN EN RANGO
        if is_otc:
            adx_value = indicators_1m.get('adx', {}).get('value', 99)
            # 🎯 CORRECCIÓN CLAVE: Estrategia dual para OTC.
            # Si el ADX es bajo, buscamos reversión. Si es alto, buscamos tendencia.
            if adx_value < 25:
                print(f"     [OTC] Mercado en rango (ADX: {adx_value:.1f}). Buscando REVERSIÓN...")
                signal = self.get_ranging_reversal_signal(asset, indicators_1m, is_optimization)
            else:
                print(f"     [OTC] Mercado en tendencia (ADX: {adx_value:.1f}). Buscando SEGUIMIENTO DE TENDENCIA...")
                signal = self.get_strong_trend_signal(asset, indicators_1m, is_optimization)

            if signal:
                signal['expiration_minutes'] = 1 # Forzar expiración de 1 min para OTC
                signal['indicators_summary'] = indicators_1m
                return signal
    
        # Para Forex real (no OTC), usar la lógica anterior
        print(f"     [FOREX] Buscando señal de TENDENCIA...")
        signal = self.get_strong_trend_signal(asset, indicators_1m, is_optimization)
        if not signal:
            print(f"     [FOREX] No hubo señal de tendencia. Buscando señal de RANGO...")
            signal = self.get_ranging_reversal_signal(asset, indicators_1m, is_optimization)
        
        # Si se encontró una señal (de tendencia o rango), la empaquetamos para devolverla
        if signal:
            # La lógica de expiración dinámica se mantiene para los mercados reales
            normalized_atr = indicators_1m.get('atr', {}).get('normalized_value', 0)
            volatility_threshold = self.config['indicators'].get('dynamic_expiration_atr_threshold', 1.5)
            signal['expiration_minutes'] = 2 if normalized_atr > volatility_threshold else 1
            signal['indicators_summary'] = indicators_1m
            return signal
        return None

    def generate_signal_for_human(
        self,
        asset: str,
        indicators_1m: Dict[str, Any],
        is_otc: bool = False
    ) -> Dict[str, Any]:
        """
        Generate signal optimized for on-demand human analysis (more aggressive).
        
        Args:
            asset: Asset symbol
            indicators_1m: Dictionary of 1-minute indicators
            is_otc: Whether trading OTC markets
        
        Returns:
            Signal dictionary with direction, confidence, and reason
        """
        # 🎯 CORRECCIÓN: Eliminamos la dependencia de indicators_15s
        if is_otc:
            # Estrategia de reversión con umbrales más amplios
            rsi = indicators_1m['rsi']['value']
            stoch = indicators_1m['stochastic']['k']
            bb_signal = indicators_1m['bollinger']['signal']

            if rsi < 40 and stoch < 35 and bb_signal in ['buy', 'neutral']:
                return {'direction': 'CALL', 'confidence': 0.82, 'reason': 'Sobreventa + Banda Inferior'}
            if rsi > 60 and stoch > 65 and bb_signal in ['sell', 'neutral']:
                return {'direction': 'PUT', 'confidence': 0.82, 'reason': 'Sobrecompra + Banda Superior'}

        else:
            # Para Forex real: tendencia + entrada confirmada
            # Usamos is_optimization=True para ser un poco más flexibles
            trend_signal = self.get_strong_trend_signal(asset, indicators_1m, is_optimization=True)
            if trend_signal:
                return {**trend_signal, 'reason': 'Tendencia fuerte + pullback confirmado'}

        return {'direction': 'NEUTRAL', 'confidence': 0.0, 'reason': 'No hay ventaja clara'}
    
    def get_strong_trend_signal(
        self,
        asset: str,
        indicators_1m: Dict[str, Any],
        is_optimization: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Generate TREND FOLLOWING signal for normal markets.
        
        Args:
            asset: Asset symbol
            indicators_1m: Dictionary of 1-minute indicators
            is_optimization: Optimization mode (relaxed criteria)
        
        Returns:
            Signal dictionary with asset, direction, confidence, or None if no signal
        """
        # 1. Determinar la dirección de la tendencia principal (1M) con múltiples confirmaciones
        trend_direction, trend_confirmations = self.get_strong_trend_direction(indicators_1m, is_optimization)

        if trend_direction == 'NEUTRAL':
            return None # Si no hay una tendencia fuerte y clara, no operamos.

        # 2a. PROFILAXIS: Filtro de "Vela Elefante" (Elephant Candle)
        # Si la vela actual es > 3 veces el ATR promedio, es agotamiento o noticia. PELIGRO.
        current_candle_size = abs(indicators_1m.get('high_price', 0) - indicators_1m.get('low_price', 0))
        atr_value = indicators_1m.get('atr', {}).get('value', 0)
        
        if atr_value > 0 and current_candle_size > (atr_value * 3.0):
            print(f"     ⚠️ [FILTRO] Vela Elefante detectada ({current_candle_size:.5f} > 3xATR). Operación cancelada por riesgo de agotamiento.")
            return None

        # 2b. Filtro de Volatilidad (ATR en 1M)
        # ADJUSTED: Lowered thresholds to allow signals through when market has strong movement
        adx_strength = indicators_1m.get('adx', {}).get('value', 20)
        normalized_atr = indicators_1m.get('atr', {}).get('normalized_value', 0) # Volatilidad
        min_atr_for_trend = self.config['indicators'].get('atr_min_threshold_for_trend', 0.02)  # LOWERED from 0.5 to 0.02

        # CRITICAL FIX: Accept ADX > 15 (was 18) and ATR > 0.01 (was 0.5) OR accept high ADX regardless
        # When ADX is very high (>30), it indicates strong directional movement, so allow it
        adx_high_threshold = 30  # Strong trend indicator
        allows_high_adx_trend = adx_strength > adx_high_threshold and normalized_atr > 0.01
        
        if not (allows_high_adx_trend or (adx_strength > 15 and normalized_atr > min_atr_for_trend)):
            print(f"     [Tendencia] Volatilidad o fuerza insuficiente (ADX: {adx_strength:.1f}, ATR Norm: {normalized_atr:.2f}).")
            return None

        # 3. 🎯 CORRECCIÓN: Buscar un punto de entrada de alta probabilidad usando solo los indicadores de 1M.
        # La lógica de confirmación ahora se basa en la vela actual de 1M.
        is_entry_valid = self.get_confirmed_entry_signal(indicators_1m, trend_direction)
        if is_entry_valid:
            # La confianza se basa en el número de confirmaciones y la fuerza del ADX
            base_conf = 0.6 + (trend_confirmations / 4) * 0.25 # Escala de 0.6 a 0.85 por confirmaciones
            adx_bonus = min(adx_strength - 23, 20) / 20 * 0.1 # Bonus de hasta 0.1 por ADX fuerte (entre 23 y 43)
            confidence = min(base_conf + adx_bonus, 0.95) # Confianza total con tope de 95%
            if confidence != confidence:
                confidence = 0.65
            confidence = max(0.50, min(0.95, confidence))
            print(f"     ✅ [Tendencia] ENCONTRADA señal de {trend_direction} con confianza {confidence:.2f}")
            reason = f"Tendencia fuerte {trend_direction}: ADX={adx_strength:.1f}, ATR={normalized_atr:.2f}, {trend_confirmations} confirmaciones"
            return {'asset': asset, 'direction': trend_direction, 'confidence': confidence, 'reason': reason}
        
        print(f"     [Tendencia] Tendencia '{trend_direction}' detectada, pero sin punto de entrada claro en 1M.")
        return None

    def get_ranging_reversal_signal(
        self,
        asset: str,
        indicators: Dict[str, Any],
        is_optimization: bool = False
    ) -> Optional[Dict[str, Any]]:
        """
        Generate MEAN REVERSION signal for ranging markets (low ADX).
        
        Args:
            asset: Asset symbol
            indicators: Dictionary of indicators
            is_optimization: Optimization mode (relaxed criteria)
        
        Returns:
            Signal dictionary or None if no signal
        """
        bb_signal = indicators.get('bollinger', {}).get('signal', 'neutral')
        rsi_signal = indicators.get('rsi', {}).get('signal', 'neutral')
        stoch_signal = indicators.get('stochastic', {}).get('signal', 'neutral')
        bb_position = indicators.get('bollinger', {}).get('price_position', 0.5)
        adx_value = indicators.get('adx', {}).get('value', 99)

        # CRITICAL FIX: Allow range signals even with high ADX
        # High ADX can indicate strong volatility within a range, not just trends
        # En modo optimización, permitimos un ADX un poco más alto para probar más escenarios
        max_adx_for_range = 50 if is_optimization else 40  # RAISED from 28/25 to 50/40
        if adx_value > max_adx_for_range:
            print(f"     [Rango] Reversión bloqueada. Tendencia muy fuerte (ADX: {adx_value:.1f}).")
            return None

        is_at_top_band = bb_position > 0.80 # Relajado de 0.85
        is_at_bottom_band = bb_position < 0.20 # Relajado de 0.15

        # Ahora requerimos 2 de 3 confirmaciones, pero una de ellas DEBE ser la de las bandas
        if is_at_bottom_band and (rsi_signal == 'buy' or stoch_signal == 'buy'):
            print(f"     ✅ [Rango] ENCONTRADA señal de REVERSIÓN (CALL)")
            reason = f"Reversión en rango: BB posición={bb_position:.2f}, RSI={rsi_signal}, Stochastic={stoch_signal}"
            return {'asset': asset, 'direction': 'CALL', 'confidence': 0.8, 'reason': reason}

        if is_at_top_band and (rsi_signal == 'sell' or stoch_signal == 'sell'):
            print(f"     ✅ [Rango] ENCONTRADA señal de REVERSIÓN (PUT)")
            reason = f"Reversión en rango: BB posición={bb_position:.2f}, RSI={rsi_signal}, Stochastic={stoch_signal}"
            return {'asset': asset, 'direction': 'PUT', 'confidence': 0.8, 'reason': reason}

        return None

    def get_otc_reversal_signal(self, indicators: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Generate simple reversal signal for OTC markets (overbought/oversold).
        
        Args:
            indicators: Dictionary of indicators
        
        Returns:
            Signal dictionary or None if no signal
        """
        rsi_val = indicators.get('rsi', {}).get('value', 50)
        stoch_k_val = indicators.get('stochastic', {}).get('k', 50)
        bb_signal = indicators.get('bollinger', {}).get('signal', 'neutral')
        
        # Señal de COMPRA (CALL): sobreventa
        # Umbrales relajados para aumentar la probabilidad de señal
        if rsi_val < 38 and stoch_k_val < 30 and bb_signal == 'buy':
            return {'direction': 'CALL', 'confidence': 0.85}
        
        # Señal de VENTA (PUT): sobrecompra
        if rsi_val > 62 and stoch_k_val > 70 and bb_signal == 'sell':
            return {'direction': 'PUT', 'confidence': 0.85}
        
        return None

    def get_strong_trend_direction(
        self,
        indicators: Dict[str, Any],
        is_optimization: bool = False
    ) -> Tuple[str, int]:
        """
        Determine main trend (1M) using indicator confluence.
        
        Args:
            indicators: Dictionary of indicators
            is_optimization: Optimization mode (relaxed criteria)
        
        Returns:
            Tuple of (trend_direction, confirmation_count) where direction is 'CALL', 'PUT', or 'NEUTRAL'
        """
        # En modo optimización, somos más flexibles para encontrar más candidatos a señal
        min_confirmations = 2 if is_optimization else 3

        ichimoku_trend = indicators.get('ichimoku', {}).get('trend', 'neutral')
        price = indicators.get('close_price', 0)
        ema9 = indicators.get('ema', {}).get('values', {}).get('ema_9', 0)
        ema50 = indicators.get('ema', {}).get('values', {}).get('ema_50', 0)
        macd_hist = indicators.get('macd', {}).get('histogram', 0)
        obv_trend = indicators.get('obv', {}).get('trend', 'neutral')
        rsi_value = indicators.get('rsi', {}).get('value', 50)

        # Condiciones para una tendencia alcista fuerte (Simplificado: Solo EMAs + MACD)
        bullish_confirmations = sum([
            ema9 > ema50,                # 1. EMAs alineadas
            macd_hist > 0,               # 2. MACD positivo
            price > ema50,               # 3. Precio sobre media lenta
            price > ema9                 # 4. Precio sobre media rápida (momentum fuerte)
        ])
        
        # Condiciones para una tendencia bajista fuerte (Simplificado)
        bearish_confirmations = sum([
            ema9 < ema50,                # 1. EMAs alineadas bajistas
            macd_hist < 0,               # 2. MACD negativo
            price < ema50,               # 3. Precio bajo media lenta
            price < ema9                 # 4. Precio bajo media rápida
        ])
        
        # Requerimientos para una tendencia ALCISTA (CALL)
        if bullish_confirmations >= min_confirmations and rsi_value > 45:
            return 'CALL', bullish_confirmations

        # Requerimientos para una tendencia BAJISTA (PUT)
        if bearish_confirmations >= min_confirmations and rsi_value < 55:
            return 'PUT', bearish_confirmations

        return 'NEUTRAL', 0

    def get_confirmed_entry_signal(
        self,
        indicators: Dict[str, Any],
        trend_direction: str
    ) -> bool:
        """
        Determine realistic entry based on price and structure, not noisy oscillators.
        
        Args:
            indicators: Dictionary of indicators
            trend_direction: 'CALL' or 'PUT'
        
        Returns:
            True if entry signal is confirmed, False otherwise
        """
        price = indicators.get('close_price', 0)
        low_price = indicators.get('low_price', 0)
        high_price = indicators.get('high_price', 0)
        
        # EMA como soporte/resistencia dinámico
        ema9 = indicators.get('ema', {}).get('values', {}).get('ema_9', 0)
        ema50 = indicators.get('ema', {}).get('values', {}).get('ema_50', 0)
        
        # En tendencia alcista: buscamos que el precio se acerque a EMA9/20 desde arriba
        if trend_direction == 'CALL':
            # Lógica de pullback: la mecha inferior de la vela de 1M toca la EMA9 o la EMA50.
            pullback_to_ema = low_price <= ema9 or low_price <= ema50
            # Confirmación de impulso: la vela de 1M cierra en su mitad superior, mostrando rechazo.
            body_top = price > (high_price + low_price) / 2

            return pullback_to_ema and body_top
    
        # En tendencia bajista: precio se acerca a EMA9/20 desde abajo
        elif trend_direction == 'PUT':
            # Lógica de pullback: la mecha superior de la vela de 1M toca la EMA9 o la EMA50.
            pullback_to_ema = high_price >= ema9 or high_price >= ema50
            # Confirmación de impulso: la vela de 1M cierra en su mitad inferior.
            body_bottom = price < (high_price + low_price) / 2

            return pullback_to_ema and body_bottom
    
        return False
