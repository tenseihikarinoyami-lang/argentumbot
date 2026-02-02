"""
Phase 1 Integration System - Orchestrates Operation Modes, Trade Execution, and Web Interface.

This module acts as a central point for managing the bot's operational modes,
executing trades based on those modes, and updating the web interface.
"""

from typing import Dict, Any, Optional, Tuple
from logger_config import setup_logger
from operation_modes import OperationMode, OperationModeManager
from trade_executor import TradeExecutor
from account_risk_manager import AccountRiskManager

# Import web_interface module's global state
from web_interface import trading_state

logger = setup_logger(__name__)

class Phase1System:
    """
    Integrates and orchestrates the bot's operational modes, trade execution,
    and web interface updates.
    """

    def __init__(self, bot_instance: Any, config: Dict[str, Any]) -> None:
        """
        Initializes the Phase1System.

        Args:
            bot_instance: The main TradingBot instance.
            config: The bot's configuration dictionary.
        """
        self.bot = bot_instance
        self.config = config
        self.mode_manager = OperationModeManager(config)
        self.trade_executor = TradeExecutor(bot_instance.broker, config)
        self.risk_manager = bot_instance.risk_manager  # Use the bot's existing risk manager
        logger.info("[PHASE1] Phase1System initialized.")

    def start_web_interface(self) -> None:
        """Register bot instance with web interface."""
        trading_state['bot_instance'] = self.bot
        logger.info("[PHASE1] Web interface bot instance registered.")

    def set_operation_mode(self, mode_str: str, **kwargs: Any) -> bool:
         """
         Sets the operational mode of the bot.

         Args:
             mode_str: The mode as a string ('MONITOR', 'SEMI_AUTO', 'AUTO', 'HYBRID').
             **kwargs: Additional arguments for mode configuration.

         Returns:
             True if the mode was set successfully, False otherwise.
         """
         try:
             logger.info(f"[PHASE1] Setting operation mode: {mode_str} with kwargs: {kwargs}")
             
             # Validate mode string
             try:
                 mode = OperationMode[mode_str.upper()]
             except KeyError:
                 valid_modes = [m.name for m in OperationMode]
                 logger.error(f"[PHASE1] Invalid operation mode string: {mode_str}. Valid modes: {valid_modes}")
                 return False
             
             logger.info(f"[PHASE1] Calling mode_manager.set_mode with mode={mode} and kwargs={kwargs}")
             success = self.mode_manager.set_mode(mode, **kwargs)
             
             if success:
                 # Update trading_state
                 trading_state['current_mode'] = mode.value
                 trading_state['mode_info'] = self.mode_manager.get_mode_info()
                 logger.info(f"[PHASE1] Successfully set mode to {mode.value}")
                 
                 # If switching to SEMI_AUTO, lock the real-time monitor
                 if mode == OperationMode.SEMI_AUTO:
                     asset_to_lock = kwargs.get('asset')
                     if self.bot.real_time_monitor:
                         self.bot.real_time_monitor.set_locked_asset(asset_to_lock, duration_minutes=60)
                         logger.info(f"[PHASE1] Real-time monitor locked to asset: {asset_to_lock}")
                 else:
                     if self.bot.real_time_monitor:
                         self.bot.real_time_monitor.set_locked_asset(None)
             else:
                 logger.error(f"[PHASE1] mode_manager.set_mode returned False for mode {mode_str}")
             
             return success
         except Exception as e:
             logger.error(f"[PHASE1] Error setting mode: {type(e).__name__}: {e}", exc_info=True)
             return False

    def process_signal_with_mode(self, signal: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        """
        Processes a signal based on the current operational mode.

        Args:
            signal: The generated signal dictionary.

        Returns:
            The signal with execution status, or None if not processed.
        """
        current_mode = self.mode_manager.get_current_mode()
        asset = signal.get('asset')

        # Add signal to trading state for web interface
        if 'current_signals' not in trading_state:
            trading_state['current_signals'] = []
        trading_state['current_signals'].append(signal)

        if current_mode == OperationMode.MONITOR:
            logger.info(f"[PHASE1] MONITOR mode: Signal for {asset} detected, not executing.")
            signal['execution_status'] = 'monitored'
            return signal

        elif current_mode == OperationMode.SEMI_AUTO:
            semi_auto_asset = self.mode_manager.get_semi_auto_asset()
            if semi_auto_asset and asset == semi_auto_asset:
                logger.info(f"[PHASE1] SEMI_AUTO mode: Signal for {asset} detected. User must confirm via UI.")
                signal['execution_status'] = 'pending_user_confirmation'
            else:
                logger.info(f"[PHASE1] SEMI_AUTO mode: Signal for {asset} detected, but not the requested asset ({semi_auto_asset}). Not executing.")
                signal['execution_status'] = 'ignored_by_semi_auto_filter'
            return signal

        elif current_mode == OperationMode.HYBRID:
            signal_confidence = signal.get('confidence', 0)
            should_execute = self.mode_manager.should_execute_in_hybrid_mode(signal_confidence)
            
            logger.info(f"[PHASE1] HYBRID mode: Signal for {asset} confidence={signal_confidence:.2f}")
            
            if not self.risk_manager.can_trade():
                logger.warning(f"[PHASE1] HYBRID mode: Trading paused by risk manager. Signal blocked.")
                signal['execution_status'] = 'blocked_by_risk_manager'
                return signal
            
            if should_execute:
                logger.info(f"[PHASE1] HYBRID mode: Auto-executing (confidence {signal_confidence:.2f} >= {self.mode_manager._hybrid_confidence_threshold:.2f})")
                success, trade_id = self.trade_executor.execute_trade(signal)
                if success:
                    logger.info(f"[PHASE1] HYBRID mode: Trade for {asset} executed. Trade ID: {trade_id}")
                    signal['execution_status'] = 'executed'
                    signal['trade_id'] = trade_id
                else:
                    logger.error(f"[PHASE1] HYBRID mode: Failed to execute trade for {asset}.")
                    signal['execution_status'] = 'execution_failed'
            else:
                logger.info(f"[PHASE1] HYBRID mode: Awaiting user confirmation (confidence {signal_confidence:.2f} < {self.mode_manager._hybrid_confidence_threshold:.2f})")
                signal['execution_status'] = 'pending_user_confirmation'
            
            return signal

        elif current_mode == OperationMode.AUTO:
            # 🤖 AUTO mode: Execute all signals regardless of daily loss limit
            # Only block on critical failures (consecutive losses)
            can_trade = self.risk_manager.can_trade()
            
            if not can_trade:
                # Check if it's just a daily loss pause (which we ignore in AUTO mode)
                if "Daily loss exceeded" in str(self.risk_manager.pause_reason):
                    logger.info(f"[PHASE1] 🤖 AUTO mode: Ignoring daily loss pause. Executing signal for {asset} anyway.")
                else:
                    # Other critical issues - block execution
                    logger.warning(f"[PHASE1] AUTO mode: Trading blocked by critical issue ({self.risk_manager.pause_reason}). Signal for {asset} not executed.")
                    signal['execution_status'] = 'blocked_by_risk_manager'
                    return signal

            # Execute trade
            success, trade_id = self.trade_executor.execute_trade(signal)
            if success:
                logger.info(f"[PHASE1] 🤖 AUTO mode: Trade for {asset} executed. Trade ID: {trade_id}")
                signal['execution_status'] = 'executed'
                signal['trade_id'] = trade_id
            else:
                logger.error(f"[PHASE1] AUTO mode: Failed to execute trade for {asset}.")
                signal['execution_status'] = 'execution_failed'
            return signal
        
        return signal

    def analyze_current_chart_on_demand(self, asset: str) -> Dict[str, Any]:
        """Triggers an on-demand analysis for a specific asset."""
        if self.mode_manager.get_current_mode() != OperationMode.SEMI_AUTO:
            return {'status': 'error', 'message': 'Not in SEMI_AUTO mode.'}

        self.mode_manager.set_semi_auto_asset(asset)
        self.bot.analyze_on_demand(asset)
        return {'status': 'success', 'message': f'Analysis requested for {asset}.'}

    def get_execution_stats(self) -> Dict[str, Any]:
        """Returns statistics from the trade executor."""
        return self.trade_executor.get_stats()

    def get_mode_manager_info(self) -> Dict[str, Any]:
        """Returns information about the current mode."""
        return self.mode_manager.get_mode_info()
