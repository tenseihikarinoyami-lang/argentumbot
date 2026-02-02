"""
Operation Modes Module - Manages the bot's operational state.

Defines three modes:
1. MONITOR: Generates signals, displays them, but does not execute trades.
2. SEMI_AUTO: Generates signals, allows user to request analysis of specific assets,
              but does not execute trades automatically.
3. AUTO: Generates signals and executes trades automatically based on confidence
         and risk management.
"""

from enum import Enum
from typing import Dict, Any, Optional, Tuple
from logger_config import setup_logger

logger = setup_logger(__name__)

class OperationMode(Enum):
    """Enum for the different operational modes of the bot."""
    MONITOR = "MONITOR"
    SEMI_AUTO = "SEMI_AUTO"
    AUTO = "AUTO"
    HYBRID = "HYBRID"

class OperationModeManager:
    """
    Manages the current operational mode of the trading bot.
    """

    def __init__(self, config: Dict[str, Any]) -> None:
        """
        Initializes the OperationModeManager.

        Args:
            config: The bot's configuration dictionary.
        """
        self.config = config
        self._current_mode: OperationMode = OperationMode.MONITOR
        self._auto_mode_config: Dict[str, Any] = {}
        self._semi_auto_asset: Optional[str] = None
        self._hybrid_confidence_threshold: float = 0.70
        self._hybrid_auto_on_high_confidence: bool = True
        logger.info(f"[MODE] Initialized in {self._current_mode.value} mode.")

    def get_current_mode(self) -> OperationMode:
        """Returns the current operational mode."""
        return self._current_mode

    def set_mode(self, mode: OperationMode, **kwargs: Any) -> bool:
        """
        Sets the operational mode of the bot.

        Args:
            mode: The new OperationMode to set.
            **kwargs: Additional configuration for specific modes (e.g., capital, risk_per_trade for AUTO).

        Returns:
            True if the mode was set successfully, False otherwise.
        """
        if not isinstance(mode, OperationMode):
            logger.error(f"[MODE] Invalid mode type: {mode}")
            return False

        if mode == OperationMode.AUTO:
            capital = kwargs.get('capital')
            risk_per_trade = kwargs.get('risk_per_trade')
            if capital is None or risk_per_trade is None:
                logger.error("[MODE] AUTO mode requires 'capital' and 'risk_per_trade' arguments.")
                return False
            self._auto_mode_config = {'capital': capital, 'risk_per_trade': risk_per_trade}
            logger.warning(f"[MODE] Switching to AUTO mode with Capital: ${capital}, Risk/Trade: {risk_per_trade*100:.2f}%")
        elif mode == OperationMode.SEMI_AUTO:
            self._semi_auto_asset = kwargs.get('asset')
            logger.info(f"[MODE] Switching to SEMI_AUTO mode. Asset locked: {self._semi_auto_asset or 'None'}")
        elif mode == OperationMode.HYBRID:
            capital = kwargs.get('capital')
            risk_per_trade = kwargs.get('risk_per_trade')
            confidence_threshold = kwargs.get('confidence_threshold', 0.70)
            
            if capital is None or risk_per_trade is None:
                logger.error("[MODE] HYBRID mode requires 'capital' and 'risk_per_trade' arguments.")
                return False
            
            self._auto_mode_config = {'capital': capital, 'risk_per_trade': risk_per_trade}
            self._hybrid_confidence_threshold = confidence_threshold
            logger.warning(
                f"[MODE] Switching to HYBRID mode: Capital=${capital}, Risk={risk_per_trade*100:.2f}%, "
                f"Confidence threshold={confidence_threshold*100:.1f}%"
            )
        else: # MONITOR mode
            self._auto_mode_config = {}
            self._semi_auto_asset = None
            logger.info(f"[MODE] Switching to MONITOR mode.")

        self._current_mode = mode
        return True

    def get_mode_info(self) -> Dict[str, Any]:
        """Returns detailed information about the current mode."""
        info = {
            'current_mode': self._current_mode.value,
            'auto_mode_config': self._auto_mode_config,
            'semi_auto_asset': self._semi_auto_asset
        }
        return info

    def validate_auto_mode_config(self) -> Tuple[bool, str]:
        """Validates if AUTO mode has sufficient configuration."""
        if self._current_mode != OperationMode.AUTO:
            return False, "Not in AUTO mode."
        if not self._auto_mode_config.get('capital') or not self._auto_mode_config.get('risk_per_trade'):
            return False, "AUTO mode requires 'capital' and 'risk_per_trade' to be set."
        return True, "AUTO mode configuration is valid."

    def set_semi_auto_asset(self, asset: Optional[str]) -> None:
        """Sets the asset to be monitored in SEMI_AUTO mode."""
        self._semi_auto_asset = asset
        logger.info(f"[MODE] SEMI_AUTO asset set to: {asset}")

    def get_semi_auto_asset(self) -> Optional[str]:
        """Returns the asset currently set for SEMI_AUTO mode."""
        return self._semi_auto_asset
    
    def should_execute_in_hybrid_mode(self, signal_confidence: float) -> bool:
        """
        *** CRÍTICO: Determina si ejecutar un trade en HYBRID mode ***
        En HYBRID mode, ejecuta automáticamente si confianza > threshold.
        
        Args:
            signal_confidence: Confianza de la señal (0-1)
            
        Returns:
            True si debe ejecutarse automáticamente
        """
        if self._current_mode != OperationMode.HYBRID:
            return False
        
        return signal_confidence >= self._hybrid_confidence_threshold
    
    def get_hybrid_info(self) -> Dict[str, Any]:
        """Returns detailed information about HYBRID mode configuration."""
        return {
            'current_mode': self._current_mode.value,
            'confidence_threshold': self._hybrid_confidence_threshold,
            'auto_on_high_confidence': self._hybrid_auto_on_high_confidence,
            'auto_mode_config': self._auto_mode_config
        }