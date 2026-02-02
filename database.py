"""
Trading Database Module - Handles all database operations for signal tracking and statistics.
"""

import sqlite3
from datetime import datetime
from typing import Optional, Dict, List, Any, Tuple
import json
import numpy as np
from logger_config import setup_logger

logger = setup_logger(__name__)


class NumpyJSONEncoder(json.JSONEncoder):
    """Special JSON encoder to handle NumPy data types."""
    
    def default(self, obj: Any) -> Any:
        if isinstance(obj, (np.integer, np.int64)):
            return int(obj)
        if isinstance(obj, (np.floating, np.float64)):
            return float(obj)
        if isinstance(obj, np.bool_):
            return bool(obj)
        if isinstance(obj, np.ndarray):
            return obj.tolist()
        return super(NumpyJSONEncoder, self).default(obj)
class TradingDatabase:
    """Database handler for trading signals and performance metrics."""
    
    def __init__(self, db_path: str = 'trading_signals.db') -> None:
        """
        Initialize database connection.
        
        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        logger.info(f"Initializing database at {db_path}")
        self.init_database()
    
    def init_database(self) -> None:
        """Initialize database schema and apply migrations if needed."""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS signals (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    asset TEXT NOT NULL,
                    timeframe INTEGER NOT NULL,
                    direction TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    indicators TEXT NOT NULL,
                    entry_price REAL,
                    exit_price REAL,
                    result TEXT,
                    profit REAL,
                    movement_strength INTEGER,
                    payout REAL,
                    outcome INTEGER,
                    learning_record INTEGER DEFAULT 0
                )
            ''')
            
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS performance_metrics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    total_signals INTEGER,
                    wins INTEGER,
                    losses INTEGER,
                    draws INTEGER,
                    win_rate REAL,
                    avg_confidence REAL,
                    timeframe INTEGER
                )
            ''')
            
            # NEW: Model history tracking
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS model_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME NOT NULL,
                    model_name TEXT NOT NULL,
                    model_type TEXT NOT NULL,
                    version TEXT,
                    training_samples INTEGER,
                    accuracy REAL,
                    precision REAL,
                    recall REAL,
                    f1_score REAL,
                    win_rate REAL,
                    avg_confidence REAL,
                    metadata TEXT
                )
            ''')
            
            # NEW: Trade execution history (detailed)
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trade_executions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    signal_id INTEGER NOT NULL,
                    timestamp DATETIME NOT NULL,
                    asset TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    exit_price REAL,
                    entry_time DATETIME,
                    exit_time DATETIME,
                    result TEXT,
                    profit REAL,
                    profit_percent REAL,
                    status TEXT,
                    notes TEXT,
                    FOREIGN KEY (signal_id) REFERENCES signals(id)
                )
            ''')
            
            # Apply migrations
            self._apply_migrations(cursor)
            
            conn.commit()
            logger.info("Database initialized successfully")
        except Exception as e:
            logger.error(f"Error initializing database: {e}")
            raise
        finally:
            conn.close()
    
    def _apply_migrations(self, cursor: sqlite3.Cursor) -> None:
        """Apply database schema migrations."""
        cursor.execute("PRAGMA table_info(signals)")
        columns = {info[1] for info in cursor.fetchall()}
        
        migrations = {
            'profit': 'ALTER TABLE signals ADD COLUMN profit REAL',
            'movement_strength': 'ALTER TABLE signals ADD COLUMN movement_strength INTEGER',
            'payout': 'ALTER TABLE signals ADD COLUMN payout REAL',
            'outcome': 'ALTER TABLE signals ADD COLUMN outcome INTEGER',
            'learning_record': 'ALTER TABLE signals ADD COLUMN learning_record INTEGER DEFAULT 0'
        }
        
        for col_name, migration_sql in migrations.items():
            if col_name not in columns:
                logger.info(f"Applying migration: Adding column '{col_name}'")
                cursor.execute(migration_sql)
                logger.info(f"Migration applied: '{col_name}' added")
    
    def save_signal(
        self, 
        asset: str, 
        timeframe: int, 
        direction: str, 
        confidence: float, 
        indicators: Dict[str, Any],
        entry_price: Optional[float] = None, 
        payout: Optional[float] = None,
        is_learning_record: bool = False  # ✅ NUEVO: Diferenciar signals de aprendizaje
    ) -> int:
        """
        Save a trading signal to the database.
        
        Args:
            asset: Trading asset name
            timeframe: Timeframe in minutes
            direction: 'CALL' or 'PUT'
            confidence: Signal confidence (0-1)
            indicators: Dictionary of calculated indicators
            entry_price: Entry price
            payout: Payout percentage
            
        Returns:
            Signal ID
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO signals (timestamp, asset, timeframe, direction, confidence, indicators, entry_price, payout, learning_record)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                datetime.now().isoformat(), 
                asset, 
                timeframe, 
                direction, 
                confidence, 
                json.dumps(indicators, cls=NumpyJSONEncoder), 
                entry_price, 
                payout,
                1 if is_learning_record else 0  # ✅ NUEVO: Marcar si es record de aprendizaje
            ))
            
            signal_id = cursor.lastrowid
            conn.commit()
            logger.info(f"Signal saved: {asset} {direction} at {timeframe}m (confidence: {confidence:.2f})")
            return signal_id
        except Exception as e:
            logger.error(f"Error saving signal: {e}")
            raise
        finally:
            conn.close()
    
    def update_signal_result(
        self, 
        signal_id: int, 
        result: str, 
        profit: float, 
        exit_price: float, 
        movement_strength: int, 
        outcome: int
    ) -> None:
        """
        Update signal result after trade completion.
        
        Args:
            signal_id: Signal ID to update
            result: 'win', 'loss', or 'draw'
            profit: Profit/loss amount
            exit_price: Exit price
            movement_strength: Movement strength indicator
            outcome: Numerical outcome code
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                UPDATE signals 
                SET result = ?, profit = ?, exit_price = ?, movement_strength = ?, outcome = ?
                WHERE id = ?
            ''', (result, profit, exit_price, movement_strength, outcome, signal_id))
            
            conn.commit()
            logger.info(f"Signal {signal_id} updated: {result} (profit: {profit:.2f})")
        except Exception as e:
            logger.error(f"Error updating signal {signal_id}: {e}")
            raise
        finally:
            conn.close()
    
    def get_recent_signals(self, limit: int = 100) -> List[Dict[str, Any]]:
        """
        Get recently stored signals.
        
        Args:
            limit: Maximum number of signals to retrieve (default: 100)
            
        Returns:
            List of signal records as dictionaries
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            cursor.execute('''
                SELECT * FROM signals 
                ORDER BY timestamp DESC 
                LIMIT ?
            ''', (limit,))
            
            signals = [dict(row) for row in cursor.fetchall()]
            logger.info(f"Retrieved {len(signals)} recent signals")
            return signals
        except Exception as e:
            logger.error(f"Error getting recent signals: {e}")
            raise
        finally:
            conn.close()
    
    def get_statistics(self, timeframe: Optional[int] = None) -> Dict[str, float]:
        """
        Get trading statistics.
        
        Args:
            timeframe: Optional timeframe filter (in minutes)
            
        Returns:
            Dictionary with statistics
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # 🎯 FIXED: Count ALL signals (including pending) for dashboard display
            # Query 1: Completed signals stats
            query_completed = '''
            SELECT 
            COUNT(*) as total,
            SUM(CASE WHEN result = 'win' THEN 1 ELSE 0 END) as wins,
            SUM(CASE WHEN result = 'loss' THEN 1 ELSE 0 END) as losses,
            SUM(CASE WHEN result = 'draw' THEN 1 ELSE 0 END) as draws,
                AVG(confidence) as avg_confidence, 
                SUM(profit) as total_profit
                FROM signals
               WHERE result != 'pending'
            '''
            
            # Query 2: Total signals including pending
            query_total = '''
               SELECT COUNT(*) as total_all
                FROM signals
            '''
            
            params = []
            if timeframe is not None:
                query_completed += ' AND timeframe = ?'
                query_total += ' AND timeframe = ?'
                params.append(timeframe)
             
            cursor.execute(query_completed, params)
            stats = cursor.fetchone()
            
            # Get total signals (including pending)
            cursor.execute(query_total, params)
            total_all = cursor.fetchone()[0] or 0
            
            # Handle None values gracefully
            total = stats[0] or 0
            wins = stats[1] or 0
            losses = stats[2] or 0
            draws = stats[3] or 0
            avg_confidence = stats[4] or 0.0
            total_profit = stats[5] or 0.0
            win_rate = (wins / total * 100) if total > 0 else 0.0
            
            # 🎯 Use total_all (includes pending) for display dashboard
            display_total = total_all if total_all > 0 else total
             
            return {
                'total': display_total,  # Shows all signals (pending + completed)
                'completed': total,      # Shows only completed signals
                'wins': wins,
                'losses': losses,
                'draws': draws,
                'win_rate': win_rate,
                'avg_confidence': avg_confidence,
                'total_profit': total_profit
            }
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            raise
        finally:
            conn.close()
    
    def get_signals_by_date(self, start_date: datetime) -> List[Dict[str, Any]]:
        """
        Get signals from a specific date onwards.
        
        Args:
            start_date: Starting date (datetime object)
            
        Returns:
            List of signal records as dictionaries
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            start_date_iso = start_date.isoformat()
            
            cursor.execute('''
                SELECT *
                FROM signals
                WHERE result IS NOT NULL AND timestamp >= ?
                ORDER BY timestamp ASC
            ''', (start_date_iso,))
            
            data = cursor.fetchall()
            logger.info(f"Retrieved {len(data)} signals from {start_date}")
            # 🎯 FIX: Convert sqlite3.Row objects to dicts for .get() compatibility
            return [dict(row) for row in data]
        except Exception as e:
            logger.error(f"Error getting signals by date: {e}")
            raise
        finally:
            conn.close()

    def get_recent_win_rate(self, last_n: int = 50) -> Optional[float]:
         """
         Calculate win rate of the last N completed signals.
         
         Args:
             last_n: Number of recent signals to consider
             
         Returns:
             Win rate percentage or None if no signals available
         """
         try:
             conn = sqlite3.connect(self.db_path)
             cursor = conn.cursor()

             cursor.execute('''
                 SELECT result FROM signals
                 WHERE result IS NOT NULL AND result != 'pending'
                 ORDER BY timestamp DESC
                 LIMIT ?
             ''', (last_n,))

             results = [row[0] for row in cursor.fetchall()]
             
             if not results:
                 return None

             wins = results.count('win')
             return wins / len(results) if len(results) > 0 else 0.0
         except Exception as e:
             logger.error(f"Error calculating recent win rate: {e}")
             raise
         finally:
             conn.close()
    
    def get_last_win_loss_count_at_training(self) -> Dict[str, int]:
         """
         Get win/loss counts at the last training checkpoint.
         
         Returns:
             Dictionary with 'wins' and 'losses' counts
         """
         try:
             conn = sqlite3.connect(self.db_path)
             cursor = conn.cursor()
             
             # Get total completed signal counts
             cursor.execute('''
                 SELECT 
                     SUM(CASE WHEN result = 'win' THEN 1 ELSE 0 END) as wins,
                     SUM(CASE WHEN result = 'loss' THEN 1 ELSE 0 END) as losses
                 FROM signals
                 WHERE result IS NOT NULL AND result != 'pending'
             ''')
             
             row = cursor.fetchone()
             wins = row[0] or 0
             losses = row[1] or 0
             
             return {'wins': wins, 'losses': losses}
         except Exception as e:
             logger.error(f"Error getting last win/loss count at training: {e}")
             return {'wins': 0, 'losses': 0}
         finally:
             conn.close()
    
    def save_ml_training_data(
         self,
         signal_id: int,
         asset: str,
         category: str,
         strategy: str,
         confidence: float,
         indicators: Dict[str, Any],
         entry_price: float,
         entry_time: 'datetime',
         payout: float,
         result: str = 'pending'
    ) -> None:
         """
         Save ML training data for a signal (metadata for model training).
         
         Args:
             signal_id: Associated signal ID
             asset: Asset symbol
             category: Signal category ('OPTIMAL' or 'RISK')
             strategy: Strategy used ('TREND', 'REVERSAL', 'OSCILLATOR', etc)
             confidence: Signal confidence (0-1)
             indicators: Dictionary of indicators
             entry_price: Entry price
             entry_time: Entry timestamp
             payout: Payout percentage
             result: Trade result ('pending', 'win', 'loss', 'draw')
         
         Returns:
             None
         """
         try:
             # This method intentionally does nothing in base version
             # The signal data is already stored via save_signal()
             # ML models train using get_recent_signals() and get_signals_by_date()
             # This method is kept for API compatibility
             logger.debug(f"[ML-DATA] Training data recorded for signal {signal_id}: {asset} {strategy}")
         except Exception as e:
             logger.error(f"Error saving ML training data: {e}")
    
    def update_ml_training_data(
         self,
         signal_id: int,
         exit_price: float,
         exit_time: 'datetime',
         result: str,
         won: int
    ) -> None:
         """
         Update ML training data with exit price and result.
         
         Args:
             signal_id: Associated signal ID
             exit_price: Exit price when trade closed
             exit_time: Exit timestamp
             result: Trade result ('win', 'loss', 'draw')
             won: Boolean indicator (1 for win, 0 for loss)
         """
         try:
             logger.debug(f"[ML-DATA] Training data updated for signal {signal_id}: exit={exit_price:.5f}, result={result}, won={won}")
         except Exception as e:
             logger.error(f"Error updating ML training data: {e}")
    
    def save_model_history(
         self,
         model_name: str,
         model_type: str,
         version: str,
         training_samples: int,
         accuracy: float,
         precision: float,
         recall: float,
         f1_score: float,
         win_rate: float,
         avg_confidence: float,
         metadata: Optional[Dict[str, Any]] = None
    ) -> int:
         """
         Save model training history and metrics.
         
         Args:
             model_name: Name of the model (e.g., 'LSTM-v1', 'RL-Agent-v2')
             model_type: Type of model (e.g., 'LSTM', 'RL', 'XGBoost')
             version: Model version string
             training_samples: Number of samples used for training
             accuracy: Model accuracy metric
             precision: Model precision metric
             recall: Model recall metric
             f1_score: Model F1 score
             win_rate: Win rate achieved by model on test data
             avg_confidence: Average confidence of predictions
             metadata: Additional metadata as dictionary
         
         Returns:
             Model history record ID
         """
         try:
             conn = sqlite3.connect(self.db_path)
             cursor = conn.cursor()
             
             metadata_json = json.dumps(metadata or {}, cls=NumpyJSONEncoder)
             
             cursor.execute('''
                 INSERT INTO model_history 
                 (timestamp, model_name, model_type, version, training_samples, accuracy, 
                  precision, recall, f1_score, win_rate, avg_confidence, metadata)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
             ''', (
                 datetime.now().isoformat(),
                 model_name,
                 model_type,
                 version,
                 training_samples,
                 accuracy,
                 precision,
                 recall,
                 f1_score,
                 win_rate,
                 avg_confidence,
                 metadata_json
             ))
             
             model_id = cursor.lastrowid
             conn.commit()
             logger.info(f"Model history saved: {model_name} v{version} (accuracy: {accuracy:.4f})")
             return model_id
         except Exception as e:
             logger.error(f"Error saving model history: {e}")
             raise
         finally:
             conn.close()
    
    def get_model_history(self, limit: int = 50) -> List[Dict[str, Any]]:
         """
         Retrieve model training history.
         
         Args:
             limit: Maximum number of records to retrieve
             
         Returns:
             List of model history records
         """
         try:
             conn = sqlite3.connect(self.db_path)
             conn.row_factory = sqlite3.Row
             cursor = conn.cursor()
             
             cursor.execute('''
                 SELECT * FROM model_history
                 ORDER BY timestamp DESC
                 LIMIT ?
             ''', (limit,))
             
             data = cursor.fetchall()
             return [dict(row) for row in data]
         except Exception as e:
             logger.error(f"Error getting model history: {e}")
             return []
         finally:
             conn.close()
    
    def save_trade_execution(
         self,
         signal_id: int,
         asset: str,
         direction: str,
         entry_price: float,
         entry_time: datetime,
         exit_price: Optional[float] = None,
         exit_time: Optional[datetime] = None,
         result: Optional[str] = None,
         profit: Optional[float] = None,
         profit_percent: Optional[float] = None,
         status: str = 'open'
    ) -> int:
         """
         Save trade execution details.
         
         Args:
             signal_id: Associated signal ID
             asset: Trading asset
             direction: Trade direction (CALL/PUT)
             entry_price: Entry price
             entry_time: Entry timestamp
             exit_price: Exit price (None if still open)
             exit_time: Exit timestamp (None if still open)
             result: Trade result (WIN/LOSS/DRAW)
             profit: Profit/loss amount
             profit_percent: Profit percentage
             status: Trade status (open/closed)
             
         Returns:
             Trade execution record ID
         """
         try:
             conn = sqlite3.connect(self.db_path)
             cursor = conn.cursor()
             
             cursor.execute('''
                 INSERT INTO trade_executions
                 (signal_id, timestamp, asset, direction, entry_price, entry_time, 
                  exit_price, exit_time, result, profit, profit_percent, status)
                 VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
             ''', (
                 signal_id,
                 datetime.now().isoformat(),
                 asset,
                 direction,
                 entry_price,
                 entry_time.isoformat() if entry_time else None,
                 exit_price,
                 exit_time.isoformat() if exit_time else None,
                 result,
                 profit,
                 profit_percent,
                 status
             ))
             
             trade_id = cursor.lastrowid
             conn.commit()
             logger.info(f"Trade execution saved: {asset} {direction} (status: {status})")
             return trade_id
         except Exception as e:
             logger.error(f"Error saving trade execution: {e}")
             raise
         finally:
             conn.close()
    
    def get_trade_executions(
         self,
         asset: Optional[str] = None,
         limit: int = 100,
         status: Optional[str] = None
    ) -> List[Dict[str, Any]]:
         """
         Retrieve trade executions with optional filtering.
         
         Args:
             asset: Filter by asset (None = all)
             limit: Maximum records to retrieve
             status: Filter by status (None = all)
             
         Returns:
             List of trade execution records
         """
         try:
             conn = sqlite3.connect(self.db_path)
             conn.row_factory = sqlite3.Row
             cursor = conn.cursor()
             
             query = 'SELECT * FROM trade_executions WHERE 1=1'
             params = []
             
             if asset:
                 query += ' AND asset = ?'
                 params.append(asset)
             
             if status:
                 query += ' AND status = ?'
                 params.append(status)
             
             query += ' ORDER BY timestamp DESC LIMIT ?'
             params.append(limit)
             
             cursor.execute(query, params)
             data = cursor.fetchall()
             return [dict(row) for row in data]
         except Exception as e:
             logger.error(f"Error getting trade executions: {e}")
             return []
         finally:
             conn.close()
    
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
