"""
Web Interface History Module - Adds trade history and model history tracking

This module extends the web interface with:
- Trade execution history view
- Model training history dashboard
- Export/Print functionality
- Filtering and sorting capabilities
"""

from flask import jsonify, request
from typing import Dict, List, Any
from datetime import datetime, timedelta
import json
from logger_config import setup_logger

logger = setup_logger(__name__)


def add_history_routes(app, database):
    """
    Add history-related routes to Flask app (DEPRECATED - routes moved to web_interface.py).
    
    Args:
        app: Flask application instance
        database: TradingDatabase instance
    """
    # Routes are now defined in web_interface.py to avoid duplicates
    logger.info("[DEPRECATED] add_history_routes called but routes already registered")
    
    @app.route('/api/signals_by_asset', methods=['GET'])
    def get_signals_by_asset():
        """
        Get signals grouped by asset with statistics.
        
        Returns:
            JSON with asset-grouped signals
        """
        try:
            limit = int(request.args.get('limit', 500))
            
            # Get all recent signals
            all_signals = database.get_recent_signals(limit=limit)
            
            # Group by asset
            by_asset = {}
            for signal in all_signals:
                if isinstance(signal, dict):
                    asset = signal.get('asset', 'UNKNOWN')
                else:
                    asset = dict(signal).get('asset', 'UNKNOWN')
                
                if asset not in by_asset:
                    by_asset[asset] = []
                by_asset[asset].append(signal)
            
            # Calculate stats per asset
            asset_stats = {}
            for asset, signals in by_asset.items():
                wins = sum(1 for s in signals if (s.get('result') if isinstance(s, dict) else dict(s).get('result')) == 'win')
                losses = sum(1 for s in signals if (s.get('result') if isinstance(s, dict) else dict(s).get('result')) == 'loss')
                total = len(signals)
                win_rate = (wins / total * 100) if total > 0 else 0
                
                asset_stats[asset] = {
                    'total': total,
                    'wins': wins,
                    'losses': losses,
                    'win_rate': win_rate
                }
            
            logger.info(f"Retrieved signals for {len(asset_stats)} assets")
            
            return jsonify({
                'status': 'success',
                'assets': asset_stats
            }), 200
            
        except Exception as e:
            logger.error(f"Error retrieving signals by asset: {e}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/model_history', methods=['GET'])
    def get_model_history():
        """
        Get model training history.
        
        Query Parameters:
            - limit: Number of records (default: 50)
            - model_type: Filter by model type
        
        Returns:
            JSON with model history
        """
        try:
            limit = int(request.args.get('limit', 50))
            model_type = request.args.get('model_type', None)
            
            # Get model history
            history = database.get_model_history(limit=limit)
            
            # Filter by type if specified
            if model_type:
                history = [m for m in history if m.get('model_type') == model_type]
            
            # Parse metadata JSON strings
            for model in history:
                if isinstance(model.get('metadata'), str):
                    try:
                        model['metadata'] = json.loads(model['metadata'])
                    except:
                        model['metadata'] = {}
            
            logger.info(f"Retrieved {len(history)} model records")
            
            return jsonify({
                'status': 'success',
                'count': len(history),
                'models': history
            }), 200
            
        except Exception as e:
            logger.error(f"Error retrieving model history: {e}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/export_trades_csv', methods=['GET'])
    def export_trades_csv():
        """
        Export trade history as CSV.
        
        Returns:
            CSV file download
        """
        try:
            from io import StringIO
            import csv
            
            trades = database.get_trade_executions(limit=10000)
            
            if not trades:
                return jsonify({'status': 'error', 'message': 'No trades to export'}), 404
            
            # Create CSV
            output = StringIO()
            fieldnames = [
                'timestamp', 'asset', 'direction', 'entry_price', 'exit_price',
                'result', 'profit', 'status'
            ]
            writer = csv.DictWriter(output, fieldnames=fieldnames, extrasaction='ignore')
            
            writer.writeheader()
            for trade in trades:
                if isinstance(trade, dict):
                    # Crear diccionario SOLO con los campos necesarios
                    row_data = {}
                    for field in fieldnames:
                        row_data[field] = trade.get(field, '')
                    writer.writerow(row_data)
                else:
                    # Convertir a dict primero
                    trade_dict = dict(trade)
                    row_data = {}
                    for field in fieldnames:
                        row_data[field] = trade_dict.get(field, '')
                    writer.writerow(row_data)
            
            csv_content = output.getvalue()
            
            logger.info(f"Exported {len(trades)} trades to CSV")
            
            return csv_content, 200, {
                'Content-Type': 'text/csv',
                'Content-Disposition': 'attachment; filename="trades_history.csv"'
            }
            
        except Exception as e:
            logger.error(f"Error exporting trades: {e}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/export_signals_csv', methods=['GET'])
    def export_signals_csv():
        """
        Export signal history as CSV.
        
        Returns:
            CSV file download
        """
        try:
            from io import StringIO
            import csv
            
            signals = database.get_recent_signals(limit=10000)
            
            if not signals:
                return jsonify({'status': 'error', 'message': 'No signals to export'}), 404
            
            # Create CSV
            output = StringIO()
            writer = csv.DictWriter(output, fieldnames=[
                'timestamp', 'asset', 'timeframe', 'direction', 'confidence',
                'entry_price', 'exit_price', 'result', 'profit'
            ])
            
            writer.writeheader()
            for signal in signals:
                if isinstance(signal, dict):
                    writer.writerow(signal)
                else:
                    writer.writerow(dict(signal))
            
            csv_content = output.getvalue()
            
            logger.info(f"Exported {len(signals)} signals to CSV")
            
            return csv_content, 200, {
                'Content-Type': 'text/csv',
                'Content-Disposition': 'attachment; filename="signals_history.csv"'
            }
            
        except Exception as e:
            logger.error(f"Error exporting signals: {e}")
            return jsonify({'status': 'error', 'message': str(e)}), 500
    
    @app.route('/api/comparison/models', methods=['GET'])
    def compare_models():
        """
        Get model comparison data.
        
        Returns:
            JSON with model performance comparison
        """
        try:
            history = database.get_model_history(limit=100)
            
            if not history:
                return jsonify({
                    'status': 'success',
                    'comparison': []
                }), 200
            
            # Create comparison list
            comparison = []
            for model in history[:20]:  # Top 20 models
                comparison.append({
                    'model_name': model.get('model_name', 'Unknown'),
                    'model_type': model.get('model_type', 'Unknown'),
                    'version': model.get('version', 'N/A'),
                    'accuracy': round(model.get('accuracy', 0) * 100, 2),
                    'precision': round(model.get('precision', 0) * 100, 2),
                    'recall': round(model.get('recall', 0) * 100, 2),
                    'f1_score': round(model.get('f1_score', 0) * 100, 2),
                    'win_rate': round(model.get('win_rate', 0) * 100, 2),
                    'timestamp': model.get('timestamp', 'N/A')
                })
            
            logger.info(f"Generated comparison for {len(comparison)} models")
            
            return jsonify({
                'status': 'success',
                'comparison': comparison
            }), 200
            
        except Exception as e:
            logger.error(f"Error comparing models: {e}")
            return jsonify({'status': 'error', 'message': str(e)}), 500

