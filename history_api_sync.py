"""
🔄 HISTORY API SYNC - Sincronización de Historial en Tiempo Real
═════════════════════════════════════════════════════════════════

Mantiene sincronizado el historial entre:
- Base de datos local
- API REST
- Dashboard HTML en tiempo real

Proporciona endpoints para el dashboard que siempre devuelven datos actualizados.
"""

from flask import Blueprint, request, jsonify
from datetime import datetime, timedelta
from typing import Dict, List, Optional
import logging
import json

logger = logging.getLogger(__name__)


class HistoryAPISync:
    """API REST para sincronización de historial"""
    
    def __init__(self, database=None, history_tracker=None):
        self.database = database
        self.history_tracker = history_tracker
        self.bp = Blueprint('history_api', __name__, url_prefix='/api/history')
        self.register_routes()
    
    def register_routes(self):
        """Registra todos los endpoints de API"""
        
        @self.bp.route('/trades', methods=['GET'])
        def get_trades():
            """Obtiene historial de trades con filtros"""
            try:
                asset = request.args.get('asset', '')
                status = request.args.get('status', '')
                days = int(request.args.get('days', '30'))
                limit = int(request.args.get('limit', '500'))
                
                trades = self.history_tracker.get_trades_history(
                    asset=asset if asset else None,
                    status=status if status else None,
                    days=days,
                    limit=limit
                )
                
                # Enriquecer datos
                enriched_trades = self._enrich_trades(trades)
                
                return jsonify({
                    'status': 'success',
                    'trades': enriched_trades,
                    'count': len(enriched_trades),
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                logger.error(f"Error en GET /trades: {e}")
                return jsonify({'status': 'error', 'message': str(e)}), 500
        
        @self.bp.route('/stats', methods=['GET'])
        def get_stats():
            """Obtiene estadísticas en tiempo real"""
            try:
                asset = request.args.get('asset', '')
                days = int(request.args.get('days', '30'))
                
                trades = self.history_tracker.get_trades_history(
                    asset=asset if asset else None,
                    days=days
                )
                
                stats = self.history_tracker.calculate_statistics(trades)
                
                return jsonify({
                    'status': 'success',
                    'stats': stats,
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                logger.error(f"Error en GET /stats: {e}")
                return jsonify({'status': 'error', 'message': str(e)}), 500
        
        @self.bp.route('/trades', methods=['POST'])
        def create_trade():
            """Crea un nuevo trade"""
            try:
                data = request.get_json()
                
                # Validar datos requeridos
                required = ['asset', 'direction', 'entry_price', 'entry_time']
                if not all(k in data for k in required):
                    return jsonify({'status': 'error', 'message': 'Campos requeridos faltantes'}), 400
                
                trade_id = self.history_tracker.save_trade_execution(data)
                
                if not trade_id:
                    return jsonify({'status': 'error', 'message': 'Error guardando trade'}), 500
                
                return jsonify({
                    'status': 'success',
                    'trade_id': trade_id,
                    'message': f'Trade creado: {trade_id}'
                }), 201
            except Exception as e:
                logger.error(f"Error en POST /trades: {e}")
                return jsonify({'status': 'error', 'message': str(e)}), 500
        
        @self.bp.route('/trades/<int:trade_id>', methods=['PUT'])
        def update_trade(trade_id):
            """Actualiza un trade existente"""
            try:
                data = request.get_json()
                
                success = self.history_tracker.update_trade_exit(trade_id, data)
                
                if not success:
                    return jsonify({'status': 'error', 'message': 'Trade no encontrado'}), 404
                
                return jsonify({
                    'status': 'success',
                    'trade_id': trade_id,
                    'message': f'Trade actualizado: {trade_id}'
                })
            except Exception as e:
                logger.error(f"Error en PUT /trades/{trade_id}: {e}")
                return jsonify({'status': 'error', 'message': str(e)}), 500
        
        @self.bp.route('/trades/<int:trade_id>/validate', methods=['GET'])
        def validate_trade(trade_id):
            """Valida que un trade tenga todos los datos necesarios"""
            try:
                is_valid, errors = self.history_tracker.validate_trade_data(trade_id)
                
                return jsonify({
                    'status': 'success',
                    'trade_id': trade_id,
                    'is_valid': is_valid,
                    'errors': errors
                })
            except Exception as e:
                logger.error(f"Error en GET /trades/{trade_id}/validate: {e}")
                return jsonify({'status': 'error', 'message': str(e)}), 500
        
        @self.bp.route('/export/csv', methods=['GET'])
        def export_csv():
            """Exporta historial como CSV"""
            try:
                import csv
                from io import StringIO
                from flask import make_response
                
                days = int(request.args.get('days', '30'))
                trades = self.history_tracker.get_trades_history(days=days, limit=10000)
                
                # Crear CSV
                output = StringIO()
                if trades:
                    fieldnames = [
                        'Fecha/Hora', 'Activo', 'Dirección', 'Entrada',
                        'Salida', 'Resultado', 'Ganancia', 'Estado'
                    ]
                    writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
                    writer.writeheader()
                    
                    for trade in trades:
                        # Crear diccionario SOLO con los campos necesarios
                        row_data = {
                            'Fecha/Hora': trade.get('timestamp', ''),
                            'Activo': trade.get('asset', ''),
                            'Dirección': trade.get('direction', ''),
                            'Entrada': f"{float(trade.get('entry_price', 0)):.5f}" if trade.get('entry_price') else '',
                            'Salida': f"{float(trade.get('exit_price', 0)):.5f}" if trade.get('exit_price') else '',
                            'Resultado': trade.get('result', '') or 'ABIERTO',
                            'Ganancia': f"{float(trade.get('profit', 0)):.2f}" if trade.get('profit') else '',
                            'Estado': trade.get('status', '')
                        }
                        writer.writerow(row_data)
                else:
                    fieldnames = [
                        'Fecha/Hora', 'Activo', 'Dirección', 'Entrada',
                        'Salida', 'Resultado', 'Ganancia', 'Estado'
                    ]
                    writer = csv.DictWriter(output, fieldnames=fieldnames)
                    writer.writeheader()
                
                response = make_response(output.getvalue())
                response.headers['Content-Disposition'] = 'attachment; filename=trade_history.csv'
                response.headers['Content-type'] = 'text/csv'
                return response
            except Exception as e:
                logger.error(f"Error en GET /export/csv: {e}")
                return jsonify({'status': 'error', 'message': str(e)}), 500
        
        @self.bp.route('/health', methods=['GET'])
        def health_check():
            """Verifica la salud del sistema de historial"""
            try:
                # Obtener último trade
                trades = self.history_tracker.get_trades_history(limit=1)
                last_trade_time = trades[0].get('timestamp') if trades else None
                
                # Obtener estadísticas
                all_trades = self.history_tracker.get_trades_history(limit=1000)
                stats = self.history_tracker.calculate_statistics(all_trades)
                
                return jsonify({
                    'status': 'healthy',
                    'last_trade': last_trade_time,
                    'total_trades': stats['total'],
                    'win_rate': stats['win_rate'],
                    'timestamp': datetime.now().isoformat()
                })
            except Exception as e:
                logger.error(f"Error en health check: {e}")
                return jsonify({'status': 'unhealthy', 'message': str(e)}), 500
    
    def _enrich_trades(self, trades: List[Dict]) -> List[Dict]:
        """Enriquece los datos de trades con información adicional"""
        enriched = []
        
        for trade in trades:
            enriched_trade = dict(trade)
            
            # Formatear timestamps
            if enriched_trade.get('timestamp'):
                enriched_trade['timestamp_formatted'] = self._format_datetime(enriched_trade['timestamp'])
            
            # Formatear precios
            if enriched_trade.get('entry_price'):
                enriched_trade['entry_price_formatted'] = f"{float(enriched_trade['entry_price']):.5f}"
            
            if enriched_trade.get('exit_price'):
                enriched_trade['exit_price_formatted'] = f"{float(enriched_trade['exit_price']):.5f}"
            
            # Formatear ganancia
            if enriched_trade.get('profit'):
                profit = float(enriched_trade['profit'])
                enriched_trade['profit_formatted'] = f"{profit:+.2f}"
                enriched_trade['profit_type'] = 'positive' if profit >= 0 else 'negative'
            
            # Calcular duración
            if enriched_trade.get('entry_time') and enriched_trade.get('exit_time'):
                entry = datetime.fromisoformat(enriched_trade['entry_time'])
                exit_t = datetime.fromisoformat(enriched_trade['exit_time'])
                duration = exit_t - entry
                enriched_trade['duration_seconds'] = int(duration.total_seconds())
                enriched_trade['duration_formatted'] = self._format_duration(duration)
            
            # Iconos y etiquetas
            enriched_trade['direction_icon'] = '📈' if enriched_trade.get('direction') == 'CALL' else '📉'
            enriched_trade['result_icon'] = {
                'WIN': '✅',
                'LOSS': '❌',
                'DRAW': '↔️'
            }.get(enriched_trade.get('result'), '?')
            
            enriched.append(enriched_trade)
        
        return enriched
    
    def _format_datetime(self, dt_str: str) -> str:
        """Formatea datetime para display"""
        try:
            if isinstance(dt_str, str):
                dt = datetime.fromisoformat(dt_str.replace('Z', '+00:00'))
            else:
                dt = dt_str
            return dt.strftime('%d/%m/%Y %H:%M:%S')
        except:
            return str(dt_str)
    
    def _format_duration(self, duration: timedelta) -> str:
        """Formatea duración para display"""
        total_seconds = int(duration.total_seconds())
        
        if total_seconds < 60:
            return f"{total_seconds}s"
        elif total_seconds < 3600:
            minutes = total_seconds // 60
            return f"{minutes}m"
        else:
            hours = total_seconds // 3600
            minutes = (total_seconds % 3600) // 60
            return f"{hours}h {minutes}m"
    
    def get_blueprint(self):
        """Retorna el blueprint para registrar en Flask"""
        return self.bp


# Funciones de integración con main.py

def integrate_history_api(app, database, history_tracker):
    """
    Integra el API de historial en la aplicación Flask
    
    Usar en main.py:
        from history_api_sync import integrate_history_api
        
        # Después de crear app y database:
        integrate_history_api(app, database, history_tracker)
    """
    try:
        api_sync = HistoryAPISync(database=database, history_tracker=history_tracker)
        app.register_blueprint(api_sync.get_blueprint())
        logger.info("✅ API de historial registrada exitosamente")
        return api_sync
    except Exception as e:
        logger.error(f"❌ Error registrando API de historial: {e}")
        return None


def create_history_middleware(history_tracker):
    """
    Crea middleware para registrar automáticamente los trades
    
    Usar después de cada ejecución de trade en main.py:
        middleware = create_history_middleware(history_tracker)
        middleware.log_trade_execution(trade_data)
    """
    class HistoryMiddleware:
        def __init__(self, tracker):
            self.tracker = tracker
        
        def log_trade_execution(self, trade_data: Dict) -> Optional[int]:
            """Registra la ejecución de un trade"""
            try:
                trade_id = self.tracker.save_trade_execution(trade_data)
                if trade_id:
                    logger.info(f"✅ Trade registrado en historial: ID={trade_id}")
                return trade_id
            except Exception as e:
                logger.error(f"❌ Error registrando trade: {e}")
                return None
        
        def log_trade_result(self, trade_id: int, result_data: Dict) -> bool:
            """Registra el resultado de un trade"""
            try:
                success = self.tracker.update_trade_exit(trade_id, result_data)
                if success:
                    logger.info(f"✅ Resultado registrado: ID={trade_id}, Result={result_data.get('result')}")
                return success
            except Exception as e:
                logger.error(f"❌ Error registrando resultado: {e}")
                return False
    
    return HistoryMiddleware(history_tracker)


# Ejemplos de uso en main.py:
"""
# 1. Importar módulos
from history_tracker import HistoryTracker
from history_api_sync import integrate_history_api, create_history_middleware

# 2. En __init__:
self.history_tracker = HistoryTracker(db_path='timeseries.db')
self.history_middleware = create_history_middleware(self.history_tracker)

# 3. Registrar API (después de crear app):
integrate_history_api(app, self.database, self.history_tracker)

# 4. Cuando ejecutas un trade:
trade_id = self.history_middleware.log_trade_execution({
    'asset': 'EUR/USD',
    'direction': 'CALL',
    'entry_price': 1.0750,
    'entry_time': datetime.now(),
    'confidence': 0.85
})

# 5. Cuando obtiene el resultado:
self.history_middleware.log_trade_result(trade_id, {
    'exit_price': 1.0760,
    'exit_time': datetime.now(),
    'result': 'WIN',
    'profit': 10.50
})

# 6. El dashboard se actualizará automáticamente cada 5 segundos
#    desde: http://localhost:5000/dashboard_history.html
"""
