"""
Enhanced Signal Notification Module - Sends detailed Telegram notifications with indicators
Includes indicator analysis, reasoning, and ML/AI performance metrics
"""

from typing import Dict, Any, Optional, List
from datetime import datetime
from logger_config import setup_logger

logger = setup_logger(__name__)


class EnhancedSignalNotifier:
    """
    Sends enhanced Telegram notifications with:
    - Indicators used for signal generation
    - Reasoning behind the signal
    - ML confidence scores
    - Technical analysis breakdown
    """
    
    def __init__(self, notifier):
        """
        Initialize enhanced notifier.
        
        Args:
            notifier: Notifier instance (from notifications.py)
        """
        self.notifier = notifier
    
    def send_signal_with_indicators(self, signal_data: Dict[str, Any], 
                                   indicators: Dict[str, Any]) -> None:
        """
        Send signal notification with detailed indicator analysis.
        
        Args:
            signal_data: Signal data including direction, confidence, etc.
            indicators: Technical indicators dictionary
        """
        try:
            asset = signal_data.get('asset', 'Unknown')
            direction = signal_data.get('direction', 'Unknown')
            confidence = signal_data.get('confidence', 0)
            ml_probability = signal_data.get('ml_probability', signal_data.get('confidence', 0))
            entry_price = signal_data.get('entry_price', 0)
            timeframe = signal_data.get('expiration_minutes', 5)
            
            # Build indicator summary
            indicator_reasons = self._analyze_indicators(indicators, direction)
            
            # Build message
            message = self._format_signal_message(
                asset=asset,
                direction=direction,
                confidence=confidence,
                ml_probability=ml_probability,
                entry_price=entry_price,
                timeframe=timeframe,
                indicator_reasons=indicator_reasons
            )
            
            # Send message
            self.notifier.send_telegram_message(message)
            logger.info(f"[NOTIFY-ENHANCED] Signal notification sent for {asset} {direction}")
            
        except Exception as e:
            logger.error(f"[NOTIFY-ENHANCED] Error sending enhanced signal notification: {e}")
    
    def _analyze_indicators(self, indicators: Dict[str, Any], direction: str) -> List[str]:
        """
        Analyze technical indicators and provide reasoning.
        
        Args:
            indicators: Technical indicators dictionary
            direction: 'CALL' or 'PUT'
            
        Returns:
            List of indicator reasons
        """
        reasons = []
        
        try:
            # RSI Analysis
            rsi = indicators.get('rsi', {}).get('value', 50)
            if direction == 'CALL':
                if rsi < 30:
                    reasons.append(f"📊 RSI oversold ({rsi:.0f}) - potential bounce (CALL)")
                elif rsi < 50:
                    reasons.append(f"📊 RSI in uptrend zone ({rsi:.0f}) - bullish momentum")
            else:  # PUT
                if rsi > 70:
                    reasons.append(f"📊 RSI overbought ({rsi:.0f}) - potential reversal (PUT)")
                elif rsi > 50:
                    reasons.append(f"📊 RSI in downtrend zone ({rsi:.0f}) - bearish momentum")
            
            # MACD Analysis
            macd = indicators.get('macd', {})
            if macd:
                macd_value = macd.get('value', 0)
                signal_line = macd.get('signal_line', 0)
                histogram = macd_value - signal_line if signal_line else 0
                
                if direction == 'CALL' and histogram > 0:
                    reasons.append(f"🔺 MACD bullish crossover - positive momentum")
                elif direction == 'PUT' and histogram < 0:
                    reasons.append(f"🔻 MACD bearish crossover - negative momentum")
            
            # Bollinger Bands Analysis
            bb = indicators.get('bollinger_bands', {})
            if bb:
                position = bb.get('position', 0.5)  # 0 = lower, 1 = upper
                if direction == 'CALL' and position < 0.3:
                    reasons.append(f"📈 Price near lower BB ({position*100:.0f}%) - reversal potential")
                elif direction == 'PUT' and position > 0.7:
                    reasons.append(f"📉 Price near upper BB ({position*100:.0f}%) - reversal potential")
            
            # ADX Analysis (Trend Strength)
            adx = indicators.get('adx', {})
            if adx:
                adx_value = adx.get('value', 0)
                if adx_value > 25:
                    reasons.append(f"💪 Strong trend detected (ADX {adx_value:.1f}) - high quality setup")
                elif adx_value > 20:
                    reasons.append(f"📊 Moderate trend (ADX {adx_value:.1f})")
            
            # ATR Analysis (Volatility)
            atr = indicators.get('atr', {})
            if atr:
                atr_normalized = atr.get('normalized_value', 0)
                if atr_normalized > 2.0:
                    reasons.append(f"⚡ High volatility (ATR {atr_normalized:.1f}) - optimal for options")
            
            # Moving Average Analysis
            sma = indicators.get('sma_20', {}).get('value', 0)
            ema = indicators.get('ema_12', {}).get('value', 0)
            current_price = indicators.get('close', 0)
            
            if sma and current_price:
                if direction == 'CALL' and current_price > sma:
                    reasons.append(f"📈 Price above MA20 ({current_price:.5f} > {sma:.5f}) - uptrend")
                elif direction == 'PUT' and current_price < sma:
                    reasons.append(f"📉 Price below MA20 ({current_price:.5f} < {sma:.5f}) - downtrend")
            
            # Stochastic Analysis
            stoch = indicators.get('stochastic', {})
            if stoch:
                k = stoch.get('k', 50)
                d = stoch.get('d', 50)
                if direction == 'CALL' and k < 30:
                    reasons.append(f"📊 Stochastic oversold (K:{k:.0f}) - oversold bounce")
                elif direction == 'PUT' and k > 70:
                    reasons.append(f"📊 Stochastic overbought (K:{k:.0f}) - overbought reversal")
        
        except Exception as e:
            logger.warning(f"[NOTIFY-ENHANCED] Error analyzing indicators: {e}")
        
        return reasons if reasons else ["📊 Technical setup identified"]
    
    def _format_signal_message(self, asset: str, direction: str, confidence: float,
                              ml_probability: float, entry_price: float, 
                              timeframe: int, indicator_reasons: List[str]) -> str:
        """
        Format enhanced signal notification message.
        
        Args:
            asset: Asset symbol
            direction: 'CALL' or 'PUT'
            confidence: Strategy confidence (0-1)
            ml_probability: ML model probability (0-1)
            entry_price: Entry price
            timeframe: Expiration timeframe in minutes
            indicator_reasons: List of indicator reasons
            
        Returns:
            Formatted message
        """
        # Direction emoji and name
        direction_emoji = "📈" if direction == "CALL" else "📉"
        direction_name = "CALL (UP)" if direction == "CALL" else "PUT (DOWN)"
        
        # Build message
        message = (
            f"{direction_emoji} *NUEVA SEÑAL* {direction_emoji}\n"
            f"━━━━━━━━━━━━━━━━━━━━━━━━━━━━\n"
            f"*Activo:* {asset}\n"
            f"*Dirección:* {direction_name}\n"
            f"*Precio Entrada:* {entry_price:.5f}\n"
            f"*Vencimiento:* {timeframe} minutos\n\n"
            f"*🧠 Confianza IA/ML:*\n"
            f"  • Estrategia: {confidence*100:.0f}%\n"
            f"  • ML Model: {ml_probability*100:.0f}%\n\n"
            f"*📊 Indicadores Usados:*\n"
        )
        
        # Add indicator reasons
        for reason in indicator_reasons:
            message += f"  {reason}\n"
        
        message += (
            f"\n*💡 Análisis:*\n"
            f"  El bot ha identificado una configuración técnica\n"
            f"  sólida basada en múltiples indicadores.\n"
            f"  Prepararse para la entrada.\n\n"
            f"*⏰ Hora:* {datetime.now().strftime('%H:%M:%S')}\n"
        )
        
        return message
