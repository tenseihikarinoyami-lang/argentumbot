"""
Position Sizer Module - Kelly Criterion & Risk Management

Calcula el tamaño óptimo de posición basado en:
- Kelly Criterion para maximizar crecimiento
- Win rate histórico
- Payout ratio del broker
- Límite de seguridad (máximo 2.5%)

Tipo: Crítico para Risk Management
Estado: Phase 5 Implementation
"""

from typing import Dict, Any, Optional
import logging
from logger_config import setup_logger

logger = setup_logger(__name__)


class PositionSizer:
    """
    Calcula el tamaño óptimo de posición usando Kelly Criterion y reglas de seguridad.
    
    Kelly Criterion Formula:
    f* = (b * p - q) / b
    
    Donde:
    - f* = fracción óptima del capital a invertir
    - b = payout ratio (1.8 para 85% payout)
    - p = probabilidad de ganar (win rate)
    - q = probabilidad de perder (1 - p)
    
    Ejemplo:
    - Win rate: 65% (0.65)
    - Payout: 85% (1.85 b value)
    - f* = (1.85 * 0.65 - 0.35) / 1.85 = 0.536 = 5.36%
    - → Pero limitamos a máximo 2.5% por seguridad
    """
    
    def __init__(
        self,
        account_balance: float = 1000.0,
        max_kelly_fraction: float = 0.025,  # Máximo 2.5% por trade
        min_kelly_fraction: float = 0.01,   # Mínimo 1% por trade
        conservative_multiplier: float = 0.25  # 25% del Kelly óptimo (más seguro)
    ):
        """
        Inicializa el PositionSizer.
        
        Args:
            account_balance: Balance actual de la cuenta
            max_kelly_fraction: Fracción máxima permitida (safety limit)
            min_kelly_fraction: Fracción mínima permitida
            conservative_multiplier: Multiplicador para usar fracción de Kelly (0.25 = 25% de Kelly)
        """
        self.account_balance = account_balance
        self.max_kelly_fraction = max_kelly_fraction
        self.min_kelly_fraction = min_kelly_fraction
        self.conservative_multiplier = conservative_multiplier
        
        logger.info(
            f"PositionSizer initialized: balance=${account_balance:.2f}, "
            f"max_fraction={max_kelly_fraction*100:.1f}%, "
            f"conservative_multiplier={conservative_multiplier:.2f}"
        )
    
    def update_balance(self, new_balance: float) -> None:
        """
        Actualiza el balance de la cuenta.
        
        Args:
            new_balance: Nuevo balance
        """
        self.account_balance = new_balance
        logger.debug(f"Account balance updated to ${new_balance:.2f}")
    
    def calculate_kelly_fraction(
        self,
        win_rate: float,
        payout_ratio: float
    ) -> float:
        """
        Calcula la fracción óptima de Kelly.
        
        Args:
            win_rate: Tasa de ganancias (0-1, ej: 0.65 = 65%)
            payout_ratio: Ratio de payout (ej: 1.85 para 85% payout)
        
        Returns:
            Fracción óptima (sin límites aún)
        
        Ejemplo:
            >>> ps = PositionSizer(1000)
            >>> kelly = ps.calculate_kelly_fraction(0.65, 1.85)
            >>> kelly
            0.054  # 5.4% óptimo
        """
        if win_rate <= 0 or win_rate >= 1:
            logger.warning(f"Invalid win_rate: {win_rate}, must be between 0 and 1")
            return 0.0
        
        if payout_ratio <= 1:
            logger.warning(f"Invalid payout_ratio: {payout_ratio}, must be > 1")
            return 0.0
        
        try:
            # f* = (b * p - q) / b
            # donde b = payout_ratio, p = win_rate, q = 1 - win_rate
            kelly = (payout_ratio * win_rate - (1 - win_rate)) / payout_ratio
            
            # Asegurar que no sea negativo
            kelly = max(0, kelly)
            
            logger.debug(f"Kelly fraction calculated: {kelly*100:.2f}% (win_rate={win_rate*100:.1f}%, payout={payout_ratio:.2f})")
            return kelly
        except Exception as e:
            logger.error(f"Error calculating Kelly fraction: {e}")
            return 0.0
    
    def calculate_position_size(
        self,
        win_rate: float,
        payout_ratio: float,
        risk_level: str = 'moderate'  # 'conservative', 'moderate', 'aggressive'
    ) -> Dict[str, Any]:
        """
        Calcula el tamaño de posición recomendado.
        
        Args:
            win_rate: Tasa de ganancias histórica (0-1)
            payout_ratio: Payout del broker (1.85 para 85%)
            risk_level: Nivel de riesgo ('conservative', 'moderate', 'aggressive')
        
        Returns:
            Dict con:
                - position_size: Cantidad en dinero
                - position_size_pct: Porcentaje del capital
                - kelly_fraction: Kelly óptimo
                - applied_fraction: Kelly aplicado (con multiplicadores)
                - risk_level: Nivel usado
                - recommendation: Texto de recomendación
        """
        try:
            # 1. Calcular Kelly óptimo
            kelly = self.calculate_kelly_fraction(win_rate, payout_ratio)
            
            # 2. Aplicar multiplicadores según risk level
            # CRÍTICO: Cambio a 1/4 Kelly como default (fix para evitar arruina)
            # Antes: 'moderate' = 50% Kelly (DEMASIADO AGRESIVO)
            # Ahora: 'moderate' = 25% Kelly (seguro y comprobado)
            risk_multipliers = {
                'conservative': 0.125,   # 12.5% del Kelly (ultra-seguro)
                'moderate': 0.25,        # 25% del Kelly (balanced - recomendado)
                'aggressive': 0.5        # 50% del Kelly (aún cauteloso)
            }
            
            multiplier = risk_multipliers.get(risk_level, 0.5)
            
            # 3. Aplicar fracción
            applied_fraction = kelly * multiplier
            
            # 4. Aplicar límites de seguridad
            applied_fraction = max(self.min_kelly_fraction, min(self.max_kelly_fraction, applied_fraction))
            
            # 5. Calcular cantidad en dinero
            position_size = self.account_balance * applied_fraction
            
            # 6. Crear recomendación
            recommendation = self._get_recommendation(win_rate, payout_ratio, risk_level, kelly, applied_fraction)
            
            result = {
                'position_size': position_size,
                'position_size_pct': applied_fraction * 100,
                'kelly_fraction': kelly,
                'applied_fraction': applied_fraction,
                'risk_level': risk_level,
                'recommendation': recommendation,
                'account_balance': self.account_balance,
                'win_rate': win_rate,
                'payout_ratio': payout_ratio
            }
            
            logger.info(
                f"Position size calculated: ${position_size:.2f} ({applied_fraction*100:.2f}%) "
                f"| Win rate: {win_rate*100:.1f}% | Kelly: {kelly*100:.2f}% | Risk: {risk_level}"
            )
            
            return result
            
        except Exception as e:
            logger.error(f"Error calculating position size: {e}")
            return {
                'position_size': 0,
                'position_size_pct': 0,
                'kelly_fraction': 0,
                'applied_fraction': 0,
                'risk_level': risk_level,
                'recommendation': 'ERROR: Could not calculate position size',
                'error': str(e)
            }
    
    def _get_recommendation(
        self,
        win_rate: float,
        payout_ratio: float,
        risk_level: str,
        kelly: float,
        applied_fraction: float
    ) -> str:
        """
        Genera recomendación textual basada en métricas.
        
        Args:
            win_rate: Tasa de ganancias
            payout_ratio: Payout ratio
            risk_level: Nivel de riesgo
            kelly: Kelly óptimo
            applied_fraction: Fracción aplicada
        
        Returns:
            Texto de recomendación
        """
        parts = []
        
        # Análisis de win rate
        if win_rate < 0.50:
            parts.append("⚠️ Win rate < 50% - No es matemáticamente viable")
        elif win_rate < 0.55:
            parts.append("⚠️ Win rate bajo (50-55%) - Riesgo elevado")
        elif win_rate < 0.65:
            parts.append("✓ Win rate aceptable (55-65%)")
        else:
            parts.append("✓ Win rate bueno (65%+)")
        
        # Análisis de payout
        if payout_ratio < 1.5:
            parts.append("⚠️ Payout bajo - Margen pequeño")
        elif payout_ratio >= 1.85:
            parts.append("✓ Payout excelente (85%+)")
        else:
            parts.append("✓ Payout aceptable")
        
        # Kelly vs Applied
        kelly_reduction = ((kelly - applied_fraction) / kelly * 100) if kelly > 0 else 0
        parts.append(f"Kelly óptimo: {kelly*100:.2f}% → Aplicado: {applied_fraction*100:.2f}% ({kelly_reduction:.0f}% más conservador)")
        
        # Recomendación final
        if applied_fraction >= self.max_kelly_fraction:
            parts.append("⚠️ En límite máximo de seguridad - Considerar reducir")
        elif applied_fraction < 0.005:  # < 0.5%
            parts.append("⚠️ Tamaño muy pequeño - Considerar mejorar métodos")
        else:
            parts.append(f"✓ Tamaño de posición óptimo para riesgo '{risk_level}'")
        
        return " | ".join(parts)
    
    def validate_trade_size(
        self,
        trade_size: float,
        win_rate: float,
        payout_ratio: float
    ) -> Dict[str, Any]:
        """
        Valida si un tamaño de trade es apropiado.
        
        Args:
            trade_size: Tamaño del trade propuesto (en dinero)
            win_rate: Win rate actual
            payout_ratio: Payout ratio
        
        Returns:
            Dict con validación y recomendaciones
        """
        recommended = self.calculate_position_size(win_rate, payout_ratio)
        recommended_size = recommended['position_size']
        
        ratio = trade_size / recommended_size if recommended_size > 0 else 0
        
        is_valid = 0.8 <= ratio <= 1.2  # ±20% es aceptable
        
        return {
            'is_valid': is_valid,
            'proposed_size': trade_size,
            'recommended_size': recommended_size,
            'ratio': ratio,
            'message': self._get_validation_message(ratio)
        }
    
    def _get_validation_message(self, ratio: float) -> str:
        """
        Genera mensaje de validación basado en ratio.
        
        Args:
            ratio: Ratio entre tamaño propuesto y recomendado
        
        Returns:
            Mensaje descriptivo
        """
        if ratio < 0.5:
            return "❌ Tamaño propuesto muy pequeño (< 50% recomendado)"
        elif ratio < 0.8:
            return "⚠️ Tamaño propuesto pequeño (80-50% recomendado)"
        elif ratio <= 1.2:
            return "✓ Tamaño propuesto correcto (±20% recomendado)"
        elif ratio <= 1.5:
            return "⚠️ Tamaño propuesto grande (120-150% recomendado)"
        else:
            return "❌ Tamaño propuesto excesivo (> 150% recomendado)"
    
    def suggest_risk_level(self, win_rate: float) -> str:
        """
        Sugiere un nivel de riesgo basado en win rate.
        
        Args:
            win_rate: Win rate histórico (0-1)
        
        Returns:
            Risk level recomendado: 'conservative', 'moderate', 'aggressive'
        """
        if win_rate < 0.55:
            return 'conservative'  # Muy conservador con win rate bajo
        elif win_rate < 0.65:
            return 'moderate'
        else:
            return 'aggressive'  # Más agresivo con win rate alto
    
    def validate_win_rate_credibility(self, win_rate: float, num_trades: int = 0) -> Dict[str, Any]:
        """
        Valida si un win rate es creíble estadísticamente.
        *** CRÍTICO: Previene uso de win rates inflados ***
        
        Args:
            win_rate: Win rate reportado (0-1)
            num_trades: Número de trades en el histórico (0 = usa default 30)
        
        Returns:
            Dict con validación y advertencias
        """
        # Mínimo de trades para considerar "validado"
        min_trades = 30
        
        # Umbrales de credibilidad
        SUSPICIOUS_THRESHOLD = 0.70  # >70% es sospechoso sin +100 trades
        UNREALISTIC_THRESHOLD = 0.75  # >75% es prácticamente imposible
        
        warnings = []
        is_credible = True
        suggested_adjustment = None
        
        # Validación 1: Win rate imposible
        if win_rate >= UNREALISTIC_THRESHOLD:
            warnings.append(f"⚠️ CRÍTICO: Win rate {win_rate*100:.1f}% es estadísticamente imposible")
            warnings.append("   → En trading real, máximo 70-75% es alcanzable")
            warnings.append("   → Sugiero AUDITAR metodología de backtesting")
            is_credible = False
            suggested_adjustment = 0.65  # Ajustar a 65% realista
        
        # Validación 2: Win rate alto sin suficientes datos
        elif win_rate >= SUSPICIOUS_THRESHOLD and num_trades < 100:
            warnings.append(f"⚠️ Win rate {win_rate*100:.1f}% sin suficientes datos ({num_trades} trades)")
            warnings.append("   → Necesita mínimo 100+ trades para ser confiable")
            warnings.append("   → Probablemente está inflado por: overfitting, comisiones omitidas, slippage no aplicado")
            is_credible = False
            suggested_adjustment = 0.60  # Ajustar a 60% más conservador
        
        # Validación 3: Win rate moderadamente alto
        elif win_rate >= 0.65 and num_trades < 50:
            warnings.append(f"⚠️ Win rate {win_rate*100:.1f}% con pocos datos ({num_trades} trades)")
            warnings.append("   → Posible que esté sobreestimado")
            warnings.append("   → Recomiendo usar 'conservative' risk_level hasta validar con +50 trades")
        
        # Validación 4: Win rate muy bajo
        elif win_rate < 0.50:
            warnings.append(f"❌ Win rate {win_rate*100:.1f}% < 50% - NO ES VIABLE MATEMÁTICAMENTE")
            warnings.append("   → Mejorar sistema antes de operar")
            is_credible = False
            suggested_adjustment = None
        
        return {
            'is_credible': is_credible,
            'win_rate': win_rate,
            'num_trades': num_trades,
            'suggested_adjustment': suggested_adjustment,
            'warnings': warnings,
            'confidence_score': self._calculate_confidence(win_rate, num_trades)
        }
    
    def _calculate_confidence(self, win_rate: float, num_trades: int) -> float:
        """
        Calcula score de confianza (0-1) en el win_rate.
        
        Args:
            win_rate: Win rate (0-1)
            num_trades: Número de trades
        
        Returns:
            Score de 0-1 (1 = muy confiable)
        """
        # Base: credibilidad estadística
        if num_trades < 30:
            base_confidence = 0.2  # Muy poco data
        elif num_trades < 100:
            base_confidence = 0.5  # Datos mediocres
        elif num_trades < 300:
            base_confidence = 0.7  # Datos buenos
        else:
            base_confidence = 0.9  # Datos excelentes
        
        # Ajuste por win_rate
        if win_rate > 0.70:
            base_confidence *= 0.7  # Penalizar si es muy alto
        elif win_rate < 0.50:
            base_confidence = 0.0  # No confiable
        
        return min(1.0, max(0.0, base_confidence))


# Ejemplo de uso
if __name__ == '__main__':
    # Crear sizer
    sizer = PositionSizer(account_balance=10000)
    
    # Escenario 1: Win rate 65%, Payout 85%
    result1 = sizer.calculate_position_size(0.65, 1.85, 'moderate')
    print("\n=== Escenario 1: 65% Win Rate, 85% Payout ===")
    print(f"Position Size: ${result1['position_size']:.2f} ({result1['position_size_pct']:.2f}%)")
    print(f"Kelly Óptimo: {result1['kelly_fraction']*100:.2f}%")
    print(f"Recomendación: {result1['recommendation']}")
    
    # Escenario 2: Win rate 55%, Payout 80%
    result2 = sizer.calculate_position_size(0.55, 1.80, 'conservative')
    print("\n=== Escenario 2: 55% Win Rate, 80% Payout (Conservative) ===")
    print(f"Position Size: ${result2['position_size']:.2f} ({result2['position_size_pct']:.2f}%)")
    print(f"Kelly Óptimo: {result2['kelly_fraction']*100:.2f}%")
    print(f"Recomendación: {result2['recommendation']}")
    
    # Validar trade size
    validation = sizer.validate_trade_size(75, 0.65, 1.85)
    print("\n=== Validación de Trade Size $75 ===")
    print(f"Es válido: {validation['is_valid']}")
    print(f"Recomendado: ${validation['recommended_size']:.2f}")
    print(f"Mensaje: {validation['message']}")
