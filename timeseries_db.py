"""
TimeSeries Database Manager - Fase 2
Optimización de almacenamiento y consulta de datos históricos.
Actualmente usando SQLite con índices optimizados.
(Preparado para migración a InfluxDB o TimescaleDB)
"""

import logging
import sqlite3
import pandas as pd
from typing import Optional, List, Dict, Any, Tuple
from datetime import datetime, timedelta
import threading

logger = logging.getLogger(__name__)


class TimeSeriesDB:
    """
    Base de datos optimizada para series temporales.
    
    Características:
    - Almacenamiento comprimido
    - Índices para consultas rápidas
    - Agregaciones precomputadas
    - Preparado para migración a InfluxDB
    """
    
    def __init__(self, db_path: str = 'timeseries.db'):
        """
        Inicializa la base de datos de series temporales.
        
        Args:
            db_path: Ruta del archivo SQLite
        """
        self.db_path = db_path
        self.lock = threading.Lock()
        
        self._initialize_database()
        logger.info("[TSDB] TimeSeriesDB inicializada")
    
    def _initialize_database(self) -> None:
        """Crea las tablas necesarias."""
        with sqlite3.connect(self.db_path) as conn:
            cursor = conn.cursor()
            
            # Tabla de precios OHLCV
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ohlcv (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asset TEXT NOT NULL,
                    timeframe INTEGER NOT NULL,
                    timestamp DATETIME NOT NULL,
                    open REAL NOT NULL,
                    high REAL NOT NULL,
                    low REAL NOT NULL,
                    close REAL NOT NULL,
                    volume REAL NOT NULL,
                    UNIQUE(asset, timeframe, timestamp)
                )
            """)
            
            # Índices para búsquedas rápidas
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_asset_time 
                ON ohlcv(asset, timeframe, timestamp DESC)
            """)
            
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_timestamp 
                ON ohlcv(timestamp DESC)
            """)
            
            # Tabla de agregaciones
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS aggregates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    asset TEXT NOT NULL,
                    period TEXT NOT NULL,
                    timestamp DATETIME NOT NULL,
                    high REAL,
                    low REAL,
                    close REAL,
                    volume REAL,
                    UNIQUE(asset, period, timestamp)
                )
            """)
            
            conn.commit()
            logger.debug("[TSDB] Tablas creadas/verificadas")
    
    def insert_candles(self, asset: str, timeframe: int, candles: List[Dict[str, Any]]) -> None:
        """
        Inserta múltiples candles.
        
        Args:
            asset: Símbolo del activo
            timeframe: Timeframe en minutos
            candles: Lista de candles con {timestamp, open, high, low, close, volume}
        """
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    
                    for candle in candles:
                        cursor.execute("""
                            INSERT OR REPLACE INTO ohlcv 
                            (asset, timeframe, timestamp, open, high, low, close, volume)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """, (
                            asset,
                            timeframe,
                            candle['timestamp'],
                            candle['open'],
                            candle['high'],
                            candle['low'],
                            candle['close'],
                            candle.get('volume', 0)
                        ))
                    
                    conn.commit()
                    logger.debug(f"[TSDB] {len(candles)} candles insertados para {asset}")
        
        except Exception as e:
            logger.error(f"[TSDB] Error insertando candles: {e}")
    
    def get_candles(
        self,
        asset: str,
        timeframe: int,
        start_time: Optional[datetime] = None,
        end_time: Optional[datetime] = None,
        limit: int = 1000
    ) -> Optional[pd.DataFrame]:
        """
        Obtiene candles en rango de tiempo.
        
        Args:
            asset: Símbolo del activo
            timeframe: Timeframe en minutos
            start_time: Tiempo inicial (si es None, últimas 24h)
            end_time: Tiempo final (si es None, ahora)
            limit: Máximo de candles
            
        Returns:
            DataFrame con OHLCV o None
        """
        try:
            if end_time is None:
                end_time = datetime.now()
            
            if start_time is None:
                start_time = end_time - timedelta(hours=24)
            
            with self.lock:
                query = """
                    SELECT timestamp, open, high, low, close, volume
                    FROM ohlcv
                    WHERE asset = ? AND timeframe = ?
                    AND timestamp >= ? AND timestamp <= ?
                    ORDER BY timestamp DESC
                    LIMIT ?
                """
                
                df = pd.read_sql_query(
                    query,
                    sqlite3.connect(self.db_path),
                    params=(asset, timeframe, start_time, end_time, limit),
                    parse_dates=['timestamp'],
                    index_col='timestamp'
                )
                
                if df.empty:
                    logger.warning(f"[TSDB] No hay datos para {asset} {timeframe}min")
                    return None
                
                return df.sort_index()
        
        except Exception as e:
            logger.error(f"[TSDB] Error obteniendo candles: {e}")
            return None
    
    def get_latest_candle(self, asset: str, timeframe: int) -> Optional[Dict[str, Any]]:
        """
        Obtiene el último candle.
        
        Args:
            asset: Símbolo del activo
            timeframe: Timeframe en minutos
            
        Returns:
            Dict con OHLCV o None
        """
        try:
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute("""
                        SELECT timestamp, open, high, low, close, volume
                        FROM ohlcv
                        WHERE asset = ? AND timeframe = ?
                        ORDER BY timestamp DESC
                        LIMIT 1
                    """, (asset, timeframe))
                    
                    row = cursor.fetchone()
                    if row:
                        return {
                            'timestamp': row[0],
                            'open': row[1],
                            'high': row[2],
                            'low': row[3],
                            'close': row[4],
                            'volume': row[5]
                        }
        
        except Exception as e:
            logger.error(f"[TSDB] Error obteniendo último candle: {e}")
        
        return None
    
    def get_statistics(self, asset: str, timeframe: int, periods: int = 20) -> Dict[str, float]:
        """
        Obtiene estadísticas rápidas de los últimos candles.
        
        Args:
            asset: Símbolo del activo
            timeframe: Timeframe en minutos
            periods: Número de candles
            
        Returns:
            Dict con estadísticas
        """
        try:
            df = self.get_candles(asset, timeframe, limit=periods)
            
            if df is None or df.empty:
                return {}
            
            return {
                'high': df['high'].max(),
                'low': df['low'].min(),
                'close': df['close'].iloc[-1],
                'avg_volume': df['volume'].mean(),
                'volatility': df['close'].pct_change().std()
            }
        
        except Exception as e:
            logger.error(f"[TSDB] Error calculando estadísticas: {e}")
            return {}
    
    def cleanup_old_data(self, days_to_keep: int = 30) -> int:
        """
        Limpia datos más antiguos que lo especificado.
        
        Args:
            days_to_keep: Días de datos a mantener
            
        Returns:
            Número de registros eliminados
        """
        try:
            cutoff_date = datetime.now() - timedelta(days=days_to_keep)
            
            with self.lock:
                with sqlite3.connect(self.db_path) as conn:
                    cursor = conn.cursor()
                    cursor.execute(
                        "DELETE FROM ohlcv WHERE timestamp < ?",
                        (cutoff_date,)
                    )
                    deleted = cursor.rowcount
                    conn.commit()
            
            logger.info(f"[TSDB] {deleted} registros antiguos eliminados")
            return deleted
        
        except Exception as e:
            logger.error(f"[TSDB] Error limpiando datos: {e}")
            return 0
    
    def get_db_size(self) -> str:
        """Obtiene tamaño de la BD en MB."""
        try:
            import os
            size_bytes = os.path.getsize(self.db_path)
            size_mb = size_bytes / (1024 * 1024)
            return f"{size_mb:.2f} MB"
        except Exception as e:
            logger.error(f"[TSDB] Error obteniendo tamaño: {e}")
            return "Unknown"


if __name__ == '__main__':
    print("✅ TimeSeriesDB module ready")
