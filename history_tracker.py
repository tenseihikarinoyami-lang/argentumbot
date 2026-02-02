"""
📊 HISTORY TRACKER - Sistema de Actualización de Historial en Tiempo Real
═══════════════════════════════════════════════════════════════════════════

Asegura que el historial de operaciones se actualice correctamente con todos los datos:
- Fecha/Hora
- Activo
- Dirección (CALL/PUT)
- Entrada (precio de entrada)
- Salida (precio de salida)
- Resultado (WIN/LOSS/DRAW)
- Ganancia (profit/loss)
- Estado (OPEN/CLOSED)

"""

import sqlite3
import json
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple
import logging

logger = logging.getLogger(__name__)


class HistoryTracker:
    """Tracker avanzado del historial de operaciones"""
    
    def __init__(self, db_path: str = 'timeseries.db'):
        self.db_path = db_path
        self.ensure_tables_exist()
    
    def ensure_tables_exist(self):
        """Asegura que las tablas necesarias existan"""
        conn = None
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Tabla principal de historial de trades
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS trade_executions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    asset TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    entry_price REAL NOT NULL,
                    exit_price REAL,
                    entry_time DATETIME NOT NULL,
                    exit_time DATETIME,
                    result TEXT,
                    profit REAL,
                    status TEXT DEFAULT 'OPEN',
                    confidence REAL,
                    indicators JSON,
                    notes TEXT,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP
                )
            ''')
            
            # Tabla de actualización de historial
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS history_updates (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    trade_id INTEGER NOT NULL,
                    update_type TEXT NOT NULL,
                    old_value TEXT,
                    new_value TEXT,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY(trade_id) REFERENCES trade_executions(id)
                )
            ''')
            
            # Tabla de estadísticas en vivo
            cursor.execute('''
                CREATE TABLE IF NOT EXISTS live_statistics (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                    total_trades INTEGER,
                    wins INTEGER,
                    losses INTEGER,
                    draws INTEGER,
                    total_profit REAL,
                    win_rate REAL,
                    avg_profit REAL,
                    asset TEXT,
                    period_minutes INTEGER DEFAULT 5
                )
            ''')
            
            conn.commit()
            logger.info("✅ Tablas de historial verificadas/creadas")
            
        except Exception as e:
            logger.error(f"❌ Error creando tablas: {e}")
        finally:
            if conn:
                conn.close()
    
    def save_trade_execution(self, trade_data: Dict) -> int:
        """
        Guarda una ejecución de trade con todos los datos
        
        Args:
            trade_data: {
                'asset': str,
                'direction': 'CALL'|'PUT',
                'entry_price': float,
                'entry_time': datetime,
                'confidence': float (optional),
                'indicators': dict (optional)
            }
        
        Returns:
            trade_id: ID del trade guardado
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Validar datos requeridos
            required_fields = ['asset', 'direction', 'entry_price', 'entry_time']
            for field in required_fields:
                if field not in trade_data:
                    raise ValueError(f"Campo requerido faltante: {field}")
            
            # Asegurar que direction sea mayúscula
            direction = trade_data['direction'].upper()
            if direction not in ['CALL', 'PUT']:
                raise ValueError(f"Dirección inválida: {direction}")
            
            # Insertar trade
            cursor.execute('''
                INSERT INTO trade_executions 
                (asset, direction, entry_price, entry_time, confidence, indicators, status)
                VALUES (?, ?, ?, ?, ?, ?, 'OPEN')
            ''', (
                trade_data['asset'].upper(),
                direction,
                float(trade_data['entry_price']),
                trade_data['entry_time'],
                trade_data.get('confidence', 0.0),
                json.dumps(trade_data.get('indicators', {}))
            ))
            
            trade_id = cursor.lastrowid
            conn.commit()
            
            logger.info(f"✅ Trade guardado: ID={trade_id}, Asset={trade_data['asset']}, Direction={direction}")
            return trade_id
            
        except Exception as e:
            logger.error(f"❌ Error guardando trade: {e}")
            return None
        finally:
            conn.close()
    
    def update_trade_exit(self, trade_id: int, exit_data: Dict) -> bool:
        """
        Actualiza información de salida de un trade
        
        Args:
            trade_id: ID del trade a actualizar
            exit_data: {
                'exit_price': float,
                'exit_time': datetime,
                'result': 'WIN'|'LOSS'|'DRAW',
                'profit': float
            }
        
        Returns:
            bool: True si fue exitoso
        """
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            # Validar datos
            if exit_data.get('result') and exit_data['result'].upper() not in ['WIN', 'LOSS', 'DRAW']:
                raise ValueError(f"Resultado inválido: {exit_data['result']}")
            
            # Obtener datos anteriores para historial de cambios
            cursor.execute('SELECT * FROM trade_executions WHERE id = ?', (trade_id,))
            old_trade = cursor.fetchone()
            
            if not old_trade:
                logger.warning(f"⚠️ Trade no encontrado: {trade_id}")
                return False
            
            # Actualizar trade
            updates = []
            values = []
            
            if 'exit_price' in exit_data:
                updates.append('exit_price = ?')
                values.append(float(exit_data['exit_price']))
            
            if 'exit_time' in exit_data:
                updates.append('exit_time = ?')
                values.append(exit_data['exit_time'])
            
            if 'result' in exit_data:
                updates.append('result = ?')
                values.append(exit_data['result'].upper())
            
            if 'profit' in exit_data:
                updates.append('profit = ?')
                values.append(float(exit_data['profit']))
            
            updates.append('status = ?')
            values.append('CLOSED')
            
            updates.append('updated_at = ?')
            values.append(datetime.now())
            
            values.append(trade_id)
            
            query = f"UPDATE trade_executions SET {', '.join(updates)} WHERE id = ?"
            cursor.execute(query, values)
            
            # Registrar cambios en el historial
            self._log_changes(cursor, trade_id, old_trade, exit_data)
            
            conn.commit()
            logger.info(f"✅ Trade actualizado: ID={trade_id}, Result={exit_data.get('result')}, Profit={exit_data.get('profit')}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Error actualizando trade: {e}")
            return False
        finally:
            conn.close()
    
    def _log_changes(self, cursor, trade_id: int, old_data, new_data: Dict):
        """Registra los cambios realizados en un trade"""
        try:
            for key, new_value in new_data.items():
                cursor.execute('''
                    INSERT INTO history_updates (trade_id, update_type, old_value, new_value)
                    VALUES (?, ?, ?, ?)
                ''', (trade_id, key, str(old_data), str(new_value)))
        except Exception as e:
            logger.warning(f"⚠️ Error registrando cambios: {e}")
    
    def get_trades_history(
        self, 
        asset: Optional[str] = None,
        status: Optional[str] = None,
        days: int = 30,
        limit: int = 500
    ) -> List[Dict]:
        """
        Obtiene historial de trades con filtros
        
        Args:
            asset: Filtrar por activo (ej: EUR/USD)
            status: Filtrar por estado (OPEN/CLOSED)
            days: Últimos N días
            limit: Máximo de resultados
        
        Returns:
            Lista de trades
        """
        try:
            conn = sqlite3.connect(self.db_path)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()
            
            query = 'SELECT * FROM trade_executions WHERE 1=1'
            params = []
            
            # Filtro de fecha
            since = datetime.now() - timedelta(days=days)
            query += ' AND timestamp > ?'
            params.append(since)
            
            # Filtro de activo
            if asset:
                query += ' AND asset = ?'
                params.append(asset.upper())
            
            # Filtro de estado
            if status:
                query += ' AND status = ?'
                params.append(status.upper())
            
            # Ordenar por fecha descendente y limitar
            query += ' ORDER BY timestamp DESC LIMIT ?'
            params.append(limit)
            
            cursor.execute(query, params)
            
            trades = []
            for row in cursor.fetchall():
                trade_dict = dict(row)
                
                # Parsear JSON si es necesario
                if trade_dict.get('indicators'):
                    try:
                        trade_dict['indicators'] = json.loads(trade_dict['indicators'])
                    except:
                        pass
                
                trades.append(trade_dict)
            
            return trades
            
        except Exception as e:
            logger.error(f"❌ Error obteniendo historial: {e}")
            return []
        finally:
            conn.close()
    
    def calculate_statistics(self, trades: List[Dict]) -> Dict:
        """Calcula estadísticas de los trades"""
        if not trades:
            return {
                'total': 0,
                'wins': 0,
                'losses': 0,
                'draws': 0,
                'win_rate': 0.0,
                'total_profit': 0.0,
                'avg_profit': 0.0
            }
        
        completed_trades = [t for t in trades if t.get('status') == 'CLOSED']
        
        wins = len([t for t in completed_trades if t.get('result') == 'WIN'])
        losses = len([t for t in completed_trades if t.get('result') == 'LOSS'])
        draws = len([t for t in completed_trades if t.get('result') == 'DRAW'])
        
        total_profit = sum(float(t.get('profit', 0)) for t in completed_trades)
        avg_profit = total_profit / len(completed_trades) if completed_trades else 0.0
        
        win_rate = (wins / len(completed_trades) * 100) if completed_trades else 0.0
        
        return {
            'total': len(trades),
            'wins': wins,
            'losses': losses,
            'draws': draws,
            'win_rate': win_rate,
            'total_profit': total_profit,
            'avg_profit': avg_profit
        }
    
    def save_live_statistics(self, stats: Dict, asset: Optional[str] = None):
        """Guarda estadísticas en vivo para monitoreo"""
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('''
                INSERT INTO live_statistics 
                (total_trades, wins, losses, draws, total_profit, win_rate, avg_profit, asset)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                stats.get('total', 0),
                stats.get('wins', 0),
                stats.get('losses', 0),
                stats.get('draws', 0),
                stats.get('total_profit', 0.0),
                stats.get('win_rate', 0.0),
                stats.get('avg_profit', 0.0),
                asset
            ))
            
            conn.commit()
            
        except Exception as e:
            logger.warning(f"⚠️ Error guardando estadísticas en vivo: {e}")
        finally:
            conn.close()
    
    def validate_trade_data(self, trade_id: int) -> Tuple[bool, List[str]]:
        """
        Valida que un trade tenga todos los datos necesarios
        
        Returns:
            (is_valid, list_of_errors)
        """
        errors = []
        
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            
            cursor.execute('SELECT * FROM trade_executions WHERE id = ?', (trade_id,))
            trade = cursor.fetchone()
            
            if not trade:
                return False, ["Trade no encontrado"]
            
            trade = dict(zip([description[0] for description in cursor.description], trade))
            
            # Validaciones
            required_fields = ['asset', 'direction', 'entry_price', 'entry_time']
            for field in required_fields:
                if not trade.get(field):
                    errors.append(f"Campo requerido vacío: {field}")
            
            if trade.get('status') == 'CLOSED':
                closed_fields = ['exit_price', 'exit_time', 'result', 'profit']
                for field in closed_fields:
                    if not trade.get(field):
                        errors.append(f"Campo de cierre vacío: {field}")
            
            return len(errors) == 0, errors
            
        except Exception as e:
            return False, [f"Error validando: {str(e)}"]
        finally:
            conn.close()
    
    def sync_trades_with_api(self, api_trades: List[Dict]) -> Dict:
        """
        Sincroniza trades desde API externa
        
        Returns:
            {
                'created': int,
                'updated': int,
                'errors': int
            }
        """
        stats = {'created': 0, 'updated': 0, 'errors': 0}
        
        try:
            for api_trade in api_trades:
                if self._is_new_trade(api_trade):
                    if self.save_trade_execution(api_trade):
                        stats['created'] += 1
                    else:
                        stats['errors'] += 1
                else:
                    if self.update_trade_exit(api_trade['id'], api_trade):
                        stats['updated'] += 1
                    else:
                        stats['errors'] += 1
            
            logger.info(f"✅ Sincronización completada: {stats}")
            
        except Exception as e:
            logger.error(f"❌ Error sincronizando trades: {e}")
        
        return stats
    
    def _is_new_trade(self, trade_data: Dict) -> bool:
        """Determina si un trade es nuevo o actualización"""
        return trade_data.get('status') == 'OPEN' or 'exit_price' not in trade_data


# Ejemplo de uso
if __name__ == '__main__':
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    tracker = HistoryTracker()
    
    # Guardar un trade
    trade_id = tracker.save_trade_execution({
        'asset': 'EUR/USD',
        'direction': 'CALL',
        'entry_price': 1.0750,
        'entry_time': datetime.now(),
        'confidence': 0.85
    })
    
    if trade_id:
        # Actualizar con datos de salida
        tracker.update_trade_exit(trade_id, {
            'exit_price': 1.0760,
            'exit_time': datetime.now(),
            'result': 'WIN',
            'profit': 10.50
        })
    
    # Obtener historial
    trades = tracker.get_trades_history(days=7)
    stats = tracker.calculate_statistics(trades)
    
    print("\n" + "="*60)
    print("📊 ESTADÍSTICAS DEL HISTORIAL")
    print("="*60)
    print(f"Total de Trades: {stats['total']}")
    print(f"✅ Ganadores: {stats['wins']}")
    print(f"❌ Perdedores: {stats['losses']}")
    print(f"↔️  Empates: {stats['draws']}")
    print(f"📈 Win Rate: {stats['win_rate']:.2f}%")
    print(f"💰 Ganancia Total: ${stats['total_profit']:.2f}")
    print(f"📊 Ganancia Promedio: ${stats['avg_profit']:.2f}")
    print("="*60)
