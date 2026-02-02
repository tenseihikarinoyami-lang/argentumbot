"""
Trade Executor Module - Executes and manages trades with the broker.

This module is responsible for placing trades, monitoring their status,
and retrieving results. It integrates with the broker capture system.
"""

import time
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
from logger_config import setup_logger

logger = setup_logger(__name__)

class TradeExecutor:
    """
    Executes and manages trading operations through the broker.
    """

    def __init__(self, broker_capture: Any, config: Dict[str, Any]) -> None:
        """
        Initializes the TradeExecutor.

        Args:
            broker_capture: An instance of BrokerCapture for broker interaction.
            config: The bot's configuration dictionary.
        """
        self.broker = broker_capture
        self.config = config
        self.active_trades: Dict[str, Dict[str, Any]] = {}
        self.trade_history: Dict[str, Dict[str, Any]] = {}
        self.total_profit: float = 0.0
        self.total_trades: int = 0
        self.wins: int = 0
        self.losses: int = 0
        
        # 💰 CAPITAL MANAGEMENT: Get capital from config or use default
        self.trading_capital = config.get('risk_management', {}).get('total_capital', 1000.0)
        self.capital_percent_per_trade = 0.10  # 10% of capital per trade
        
        logger.info("[TRADE_EXEC] TradeExecutor initialized.")
        logger.info(f"[TRADE_EXEC] Trading Capital: ${self.trading_capital:.2f} (Using 10% = ${self.trading_capital * self.capital_percent_per_trade:.2f} per trade)")

    def execute_trade(self, signal: Dict[str, Any]) -> Tuple[bool, Optional[str]]:
        """
        Executes a trade based on a given signal.
        Uses 10% of trading capital automatically for position sizing.

        Args:
            signal: The signal dictionary containing trade details.

        Returns:
            A tuple (success, trade_id) indicating if the trade was placed and its ID.
        """
        asset = signal.get('asset')
        direction = signal.get('direction')
        timeframe = signal.get('expiration_minutes')
        confidence = signal.get('confidence', 0)
        
        # 💰 Calculate position size as 10% of trading capital
        # Override any position_size from signal - always use 10% rule
        amount = self.trading_capital * self.capital_percent_per_trade

        if not all([asset, direction, timeframe]):
            logger.error(f"[TRADE_EXEC] Missing trade parameters for signal: {signal}")
            return False, None
        if amount <= 0:
            logger.warning(f"[TRADE_EXEC] Trade amount is zero or negative for {asset}. Not executing.")
            return False, None

        logger.info(f"[TRADE_EXEC] Attempting to place trade: {asset} {direction} ${amount:.2f} for {timeframe} min (Conf: {confidence*100:.1f}%)")
        logger.info(f"[TRADE_EXEC] 💰 Position Size: 10% of ${self.trading_capital:.2f} = ${amount:.2f}")

        try:
            # Simulate human-like delay before placing trade
            time.sleep(self.config.get('trade_execution_delay_seconds', 0.5))
            
            trade_id = self.broker.place_trade(asset, direction, amount, timeframe)
            if trade_id:
                self.active_trades[trade_id] = {
                    'asset': asset,
                    'direction': direction,
                    'amount': amount,
                    'timeframe': timeframe,
                    'entry_price': signal.get('entry_price'),
                    'start_time': datetime.now(),
                    'status': 'pending',
                    'signal_confidence': confidence,
                    'capital_used_percent': self.capital_percent_per_trade * 100
                }
                self.total_trades += 1
                logger.info(f"[TRADE_EXEC] ✅ Trade placed successfully. ID: {trade_id}")
                logger.info(f"[TRADE_EXEC] Total trades executed: {self.total_trades}")
                return True, trade_id
            else:
                logger.error(f"[TRADE_EXEC] ❌ Failed to place trade for {asset}.")
                return False, None
        except Exception as e:
            logger.error(f"[TRADE_EXEC] Error placing trade for {asset}: {e}")
            return False, None
    
    def set_trading_capital(self, capital: float) -> None:
        """
        Set the trading capital for this executor.
        
        Args:
            capital: Trading capital amount in USD
        """
        self.trading_capital = max(capital, 10.0)  # Minimum $10
        logger.info(f"[TRADE_EXEC] 💰 Trading capital updated to: ${self.trading_capital:.2f}")
        logger.info(f"[TRADE_EXEC] 💰 New position size per trade (10%): ${self.trading_capital * self.capital_percent_per_trade:.2f}")

    def get_trade_result(self, trade_id: str) -> Optional[Dict[str, Any]]:
        """
        Retrieves the result of a specific trade.

        Args:
            trade_id: The ID of the trade to check.

        Returns:
            A dictionary with trade result details, or None if not found/evaluated.
        """
        # This method would typically be called by the SignalEvaluator
        # For now, it's a placeholder. The actual result handling is in SignalEvaluator.
        return self.trade_history.get(trade_id)

    def get_stats(self) -> Dict[str, Any]:
        """Returns current trading statistics."""
        return {
            'total_trades': self.total_trades,
            'active_trades': len(self.active_trades),
            'total_profit': self.total_profit,
            'wins': self.wins,
            'losses': self.losses
        }