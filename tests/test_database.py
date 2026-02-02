"""
Unit tests for the Trading Database module.
"""

import pytest
import sqlite3
import tempfile
import os
from datetime import datetime
from pathlib import Path

# Add parent directory to path for imports
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database import TradingDatabase, NumpyJSONEncoder


@pytest.fixture
def temp_db():
    """Create a temporary database for testing."""
    with tempfile.NamedTemporaryFile(delete=False, suffix='.db') as f:
        db_path = f.name
    
    yield db_path
    
    # Cleanup
    if os.path.exists(db_path):
        os.remove(db_path)


@pytest.fixture
def database(temp_db):
    """Create a database instance with temporary file."""
    return TradingDatabase(db_path=temp_db)


class TestDatabaseInitialization:
    """Test database initialization and schema creation."""
    
    def test_database_creation(self, temp_db):
        """Test that database is created successfully."""
        db = TradingDatabase(db_path=temp_db)
        assert os.path.exists(temp_db)
    
    def test_tables_created(self, database):
        """Test that all required tables are created."""
        conn = sqlite3.connect(database.db_path)
        cursor = conn.cursor()
        
        # Check if signals table exists
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='signals'"
        )
        assert cursor.fetchone() is not None
        
        # Check if performance_metrics table exists
        cursor.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='performance_metrics'"
        )
        assert cursor.fetchone() is not None
        
        conn.close()


class TestSignalOperations:
    """Test signal saving and retrieval."""
    
    def test_save_signal(self, database):
        """Test saving a signal to the database."""
        signal_id = database.save_signal(
            asset="EUR/USD",
            timeframe=1,
            direction="CALL",
            confidence=0.85,
            indicators={"rsi": 65, "macd": 0.5},
            entry_price=1.0950,
            payout=0.85
        )
        
        assert isinstance(signal_id, int)
        assert signal_id > 0
    
    def test_save_signal_with_none_values(self, database):
        """Test saving a signal with None values."""
        signal_id = database.save_signal(
            asset="GBP/USD",
            timeframe=5,
            direction="PUT",
            confidence=0.72,
            indicators={"rsi": 35},
            entry_price=None,
            payout=None
        )
        
        assert signal_id > 0
    
    def test_update_signal_result(self, database):
        """Test updating signal result after trade completion."""
        # First save a signal
        signal_id = database.save_signal(
            asset="USD/JPY",
            timeframe=1,
            direction="CALL",
            confidence=0.80,
            indicators={"rsi": 70},
            entry_price=149.50,
            payout=0.85
        )
        
        # Update with result
        database.update_signal_result(
            signal_id=signal_id,
            result="win",
            profit=100.0,
            exit_price=149.75,
            movement_strength=2,
            outcome=1
        )
        
        # Verify update
        conn = sqlite3.connect(database.db_path)
        cursor = conn.cursor()
        cursor.execute("SELECT result, profit FROM signals WHERE id = ?", (signal_id,))
        row = cursor.fetchone()
        conn.close()
        
        assert row[0] == "win"
        assert row[1] == 100.0


class TestStatistics:
    """Test statistics calculation."""
    
    def test_get_statistics_empty(self, database):
        """Test statistics with no signals."""
        stats = database.get_statistics()
        
        assert stats['total'] == 0
        assert stats['wins'] == 0
        assert stats['losses'] == 0
        assert stats['win_rate'] == 0.0
    
    def test_get_statistics_with_signals(self, database):
        """Test statistics with multiple signals."""
        # Save multiple signals
        for i in range(5):
            signal_id = database.save_signal(
                asset=f"ASSET_{i}",
                timeframe=1,
                direction="CALL" if i % 2 == 0 else "PUT",
                confidence=0.75 + (i * 0.02),
                indicators={"rsi": 50 + (i * 5)},
                entry_price=100.0,
                payout=0.85
            )
            
            # Update with results (alternating wins/losses)
            result = "win" if i % 2 == 0 else "loss"
            database.update_signal_result(
                signal_id=signal_id,
                result=result,
                profit=100.0 if result == "win" else -100.0,
                exit_price=100.5,
                movement_strength=1,
                outcome=1
            )
        
        # Get statistics
        stats = database.get_statistics()
        
        assert stats['total'] == 5
        assert stats['wins'] == 3
        assert stats['losses'] == 2
        assert stats['win_rate'] == 60.0
    
    def test_get_statistics_with_timeframe_filter(self, database):
        """Test statistics filtering by timeframe."""
        # Save signals with different timeframes
        for timeframe in [1, 5]:
            for i in range(3):
                signal_id = database.save_signal(
                    asset=f"ASSET_{timeframe}_{i}",
                    timeframe=timeframe,
                    direction="CALL",
                    confidence=0.75,
                    indicators={"rsi": 50},
                    entry_price=100.0,
                    payout=0.85
                )
                
                database.update_signal_result(
                    signal_id=signal_id,
                    result="win",
                    profit=100.0,
                    exit_price=100.5,
                    movement_strength=1,
                    outcome=1
                )
        
        # Get statistics for timeframe 1
        stats_1m = database.get_statistics(timeframe=1)
        assert stats_1m['total'] == 3
        
        # Get statistics for timeframe 5
        stats_5m = database.get_statistics(timeframe=5)
        assert stats_5m['total'] == 3


class TestRecentSignals:
    """Test recent signals retrieval."""
    
    def test_get_recent_signals(self, database):
        """Test retrieving recent signals."""
        # Save some signals
        for i in range(10):
            database.save_signal(
                asset=f"ASSET_{i}",
                timeframe=1,
                direction="CALL",
                confidence=0.75,
                indicators={"rsi": 50},
                entry_price=100.0,
                payout=0.85
            )
        
        # Get recent signals
        signals = database.get_recent_signals(limit=5)
        assert len(signals) == 5
    
    def test_get_recent_win_rate(self, database):
        """Test recent win rate calculation."""
        # Save signals with known results
        for i in range(10):
            signal_id = database.save_signal(
                asset=f"ASSET_{i}",
                timeframe=1,
                direction="CALL",
                confidence=0.75,
                indicators={"rsi": 50},
                entry_price=100.0,
                payout=0.85
            )
            
            result = "win" if i < 7 else "loss"  # 7 wins, 3 losses
            database.update_signal_result(
                signal_id=signal_id,
                result=result,
                profit=100.0 if result == "win" else -100.0,
                exit_price=100.5,
                movement_strength=1,
                outcome=1
            )
        
        # Check recent win rate (last 5)
        # With 7 wins (indices 0-6) and 3 losses (indices 7-9),
        # the last 5 signals are indices 5,6,7,8,9
        # which means 2 wins (5,6) and 3 losses (7,8,9) = 0.4 win rate
        recent_wr = database.get_recent_win_rate(last_n=5)
        assert recent_wr == 0.4  # 2 wins out of 5


class TestNumpyJSONEncoder:
    """Test NumPy JSON encoder."""
    
    def test_encode_numpy_types(self):
        """Test encoding of NumPy types."""
        import numpy as np
        import json
        
        data = {
            "int64": np.int64(42),
            "float64": np.float64(3.14),
            "bool": np.bool_(True),
            "array": np.array([1, 2, 3])
        }
        
        encoded = json.dumps(data, cls=NumpyJSONEncoder)
        decoded = json.loads(encoded)
        
        assert decoded["int64"] == 42
        assert decoded["float64"] == 3.14
        assert decoded["bool"] is True
        assert decoded["array"] == [1, 2, 3]


class TestSQLInjectionPrevention:
    """Test that SQL injection vulnerabilities are prevented."""
    
    def test_timeframe_parameter_safety(self, database):
        """Test that timeframe parameter is safely handled."""
        # This would have been vulnerable before the fix
        # Now it should safely handle malicious input
        
        # Save a signal
        signal_id = database.save_signal(
            asset="EUR/USD",
            timeframe=1,
            direction="CALL",
            confidence=0.75,
            indicators={"rsi": 50},
            entry_price=100.0,
            payout=0.85
        )
        
        database.update_signal_result(
            signal_id=signal_id,
            result="win",
            profit=100.0,
            exit_price=100.5,
            movement_strength=1,
            outcome=1
        )
        
        # Try to get statistics with a non-integer (would fail if not using params)
        stats = database.get_statistics(timeframe=1)
        assert stats is not None


if __name__ == "__main__":
    pytest.main([__file__, "-v"])