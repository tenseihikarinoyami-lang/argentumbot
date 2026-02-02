"""
🔌 API HISTORY ENDPOINTS - Endpoints Flask para Historial
═════════════════════════════════════════════════════════════

Proporciona endpoints REST que alimentan el dashboard HTML con datos completos
"""

from flask import Blueprint, request, jsonify, make_response
from history_service import HistoryService
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


def create_history_blueprint(db_path: str = 'timeseries.db') -> Blueprint:
    """
    Crea un blueprint de Flask con todos los endpoints de historial
    
    Uso en main.py:
        from api_history_endpoints import create_history_blueprint
        app.register_blueprint(create_history_blueprint())
    """
    
    bp = Blueprint('api_history', __name__, url_prefix='/api/history')
    history_service = HistoryService(db_path)
    
    # ════════════════════════════════════════════════════════════
    # GET /api/history/trades - Obtiene lista de trades
    # ════════════════════════════════════════════════════════════
    @bp.route('/trades', methods=['GET'])
    def get_trades():
        """
        Obtiene lista de trades con filtros opcionales
        
        Query params:
            - asset: Filtrar por activo (ej: EUR/USD)
            - status: OPEN o CLOSED
            - days: Últimos N días (default: 30)
            - limit: Máximo de resultados (default: 1000)
        """
        try:
            asset = request.args.get('asset', None)
            status = request.args.get('status', None)
            days = int(request.args.get('days', 30))
            limit = int(request.args.get('limit', 1000))
            
            trades = history_service.get_enriched_trades(
                asset=asset,
                status=status,
                days=days,
                limit=limit
            )
            
            stats = history_service.calculate_statistics(trades)
            
            return jsonify({
                'status': 'success',
                'data': trades,
                'count': len(trades),
                'stats': stats,
                'timestamp': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Error en GET /trades: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    # ════════════════════════════════════════════════════════════
    # GET /api/history/stats - Obtiene estadísticas
    # ════════════════════════════════════════════════════════════
    @bp.route('/stats', methods=['GET'])
    def get_stats():
        """
        Obtiene estadísticas del historial
        
        Query params:
            - days: Últimos N días (default: 30)
        """
        try:
            days = int(request.args.get('days', 30))
            
            trades = history_service.get_enriched_trades(days=days, limit=10000)
            stats = history_service.calculate_statistics(trades)
            
            return jsonify({
                'status': 'success',
                'stats': stats,
                'timestamp': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Error en GET /stats: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    # ════════════════════════════════════════════════════════════
    # GET /api/history/assets - Estadísticas por activo
    # ════════════════════════════════════════════════════════════
    @bp.route('/assets', methods=['GET'])
    def get_asset_stats():
        """
        Obtiene estadísticas desglosadas por activo
        
        Query params:
            - days: Últimos N días (default: 30)
        """
        try:
            days = int(request.args.get('days', 30))
            assets_stats = history_service.get_asset_statistics(days=days)
            
            return jsonify({
                'status': 'success',
                'assets': assets_stats,
                'timestamp': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Error en GET /assets: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    # ════════════════════════════════════════════════════════════
    # GET /api/history/export/csv - Descargar CSV
    # ════════════════════════════════════════════════════════════
    @bp.route('/export/csv', methods=['GET'])
    def export_csv():
        """
        Exporta historial como CSV legible en Excel
        
        Query params:
            - asset: Filtrar por activo (opcional)
            - status: OPEN o CLOSED (opcional)
            - days: Últimos N días (default: 30)
        """
        try:
            asset = request.args.get('asset', None)
            status = request.args.get('status', None)
            days = int(request.args.get('days', 30))
            
            csv_content = history_service.export_to_csv(
                asset=asset,
                status=status,
                days=days,
                limit=10000
            )
            
            # Crear respuesta con headers apropiados
            response = make_response(csv_content)
            response.headers['Content-Disposition'] = 'attachment; filename=trading_history.csv'
            response.headers['Content-Type'] = 'text/csv; charset=utf-8'
            response.headers['Cache-Control'] = 'no-cache'
            
            logger.info(f"✅ CSV exportado exitosamente")
            return response
        
        except Exception as e:
            logger.error(f"Error en GET /export/csv: {e}")
            return jsonify({
                'status': 'error',
                'message': str(e)
            }), 500
    
    # ════════════════════════════════════════════════════════════
    # GET /api/history/health - Health check
    # ════════════════════════════════════════════════════════════
    @bp.route('/health', methods=['GET'])
    def health_check():
        """Verifica que el sistema de historial esté funcionando"""
        try:
            trades = history_service.get_enriched_trades(limit=1)
            stats = history_service.calculate_statistics(trades) if trades else {}
            
            return jsonify({
                'status': 'healthy',
                'service': 'history',
                'has_data': len(trades) > 0,
                'timestamp': datetime.now().isoformat()
            })
        
        except Exception as e:
            logger.error(f"Error en health check: {e}")
            return jsonify({
                'status': 'unhealthy',
                'service': 'history',
                'error': str(e)
            }), 500
    
    return bp
