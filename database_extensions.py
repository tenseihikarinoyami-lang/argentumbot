"""
Database Extensions - Additional methods for continuous learning.

These methods extend the TradingDatabase class with new capabilities
for asset-specific metrics and retraining data collection.
"""

import sqlite3
from typing import Optional, Dict, List, Any
from logger_config import setup_logger

logger = setup_logger(__name__)


def add_extensions_to_database(database_instance):
    """
    Add extension methods to an existing TradingDatabase instance.
    
    Args:
        database_instance: TradingDatabase instance to extend
    """
    
    def get_asset_win_rate(self, asset: str, last_n: int = 50) -> Optional[float]:
        """
        Get win rate for a specific asset (last N trades).
        
        Args:
            asset: Asset symbol
            last_n: Number of recent trades to consider
            
        Returns:
            Win rate (0-1) or None if insufficient data
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT result FROM signals
                WHERE asset = ? AND result IS NOT NULL AND result != 'pending'
                ORDER BY timestamp DESC LIMIT ?
            ''', (asset, last_n))
            
            results = [row[0] for row in cursor.fetchall()]
            
            if not results:
                return None
            
            wins = results.count('win')
            return wins / len(results) if len(results) > 0 else 0.0
        except Exception as e:
            logger.error(f"Error calculating asset win rate for {asset}: {e}")
            return None
        finally:
            conn.close()
    
    def get_recent_trades(self, limit: int = 500) -> List[Dict[str, Any]]:
        """
        Get recent completed trades for retraining data.
        
        Args:
            limit: Maximum number of trades to retrieve
            
        Returns:
            List of trade dictionaries with results
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT 
                    id, timestamp, asset, timeframe, direction, confidence,
                    indicators, entry_price, exit_price, result, profit, payout
                FROM signals
                WHERE result IS NOT NULL AND result != 'pending'
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (limit,))
            
            trades = [dict(row) for row in cursor.fetchall()]
            return trades
        except Exception as e:
            logger.error(f"Error getting recent trades: {e}")
            return []
        finally:
            conn.close()
    
    def record_trade(self, signal: Dict[str, Any], trade_result: Dict[str, Any]) -> None:
        """
        Record a completed trade for retraining feedback.
        
        Args:
            signal: Signal dictionary
            trade_result: Trade result dictionary with 'result' ('win'/'loss') and 'profit'
        """
        try:
            signal_id = signal.get('signal_id')
            result = trade_result.get('result', 'loss')
            profit = trade_result.get('profit', 0)
            
            if not signal_id:
                return
            
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE signals 
                SET result = ?, profit = ?
                WHERE id = ?
            ''', (result, profit, signal_id))
            
            conn.commit()
            logger.debug(f"[DB] Trade recorded for signal {signal_id}: {result}")
        except Exception as e:
            logger.error(f"Error recording trade: {e}")
        finally:
            conn.close()
    
    # Bind methods to instance
    database_instance.get_asset_win_rate = get_asset_win_rate.__get__(database_instance)
    database_instance.get_recent_trades = get_recent_trades.__get__(database_instance)
    database_instance.record_trade = record_trade.__get__(database_instance)
    
    logger.info("[DB-EXT] Database extensions loaded successfully")
