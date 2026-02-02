"""
Web Interface Module - Flask-based dashboard for trading bot monitoring and control.
Modernizado con soporte para 4 modos operacionales (MONITOR, SEMI_AUTO, AUTO, HYBRID)

Type Hints: Phase 3 Implementation + Modernization
- All functions properly typed with Flask response types
- Trading state dict properly structured with type safety
- Request/response handling with comprehensive error handling
- Modern UI with 4-mode operation support
"""

from flask import Flask, jsonify, render_template_string, request, Response
from flask_cors import CORS
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CollectorRegistry
import json
import os
import time
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
from logger_config import setup_logger
from ml_model import resource_path

logger = setup_logger(__name__)

app = Flask(__name__)
CORS(app)

# Custom JSON encoder to handle datetime and other non-serializable types
class CustomJSONEncoder(json.JSONEncoder):
    def default(self, obj):
        try:
            if isinstance(obj, datetime):
                return obj.isoformat()
            elif hasattr(obj, '__dict__'):
                return str(obj)
            else:
                return super().default(obj)
        except:
            return str(obj)

app.json_encoder = CustomJSONEncoder

# Prometheus metrics
REGISTRY = CollectorRegistry()
http_requests_total = Counter('http_requests_total', 'Total HTTP requests', ['method', 'endpoint', 'status'], registry=REGISTRY)
http_request_duration_seconds = Histogram('http_request_duration_seconds', 'HTTP request duration', ['method', 'endpoint'], registry=REGISTRY)
signal_generation_errors_total = Counter('signal_generation_errors_total', 'Total signal generation errors', registry=REGISTRY)
database_operations_total = Counter('database_operations_total', 'Total database operations', ['operation', 'status'], registry=REGISTRY)
process_resident_memory_bytes = Gauge('process_resident_memory_bytes', 'Process resident memory in bytes', registry=REGISTRY)

@app.before_request
def before_request():
    """Start timer for request duration"""
    request.start_time = time.time()

# Trading state - stores bot instance, signals, statistics, and asset categories
trading_state: Dict[str, Any] = {
    'current_signals': [],
    'bot_instance': None,
    'statistics': {},
    'latest_analysis': {},
    'asset_categories': {}
}

HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Trading Bot - Professional Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * { font-family: 'Inter', sans-serif; }
        body { background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); color: #e2e8f0; min-height: 100vh; }
        .navbar { background: rgba(15, 23, 42, 0.8); backdrop-filter: blur(10px); border-bottom: 1px solid rgba(255, 255, 255, 0.1); }
        .navbar-brand { font-weight: 700; font-size: 1.5rem; background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .card-modern { background: rgba(30, 41, 59, 0.7); backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 1rem; }
        .stat-card { background: linear-gradient(135deg, rgba(59, 130, 246, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%); border: 1px solid rgba(59, 130, 246, 0.2); padding: 1.5rem; border-radius: 1rem; }
        .stat-value { font-size: 2rem; font-weight: 700; color: #60a5fa; }
        .stat-label { font-size: 0.875rem; color: #94a3b8; text-transform: uppercase; }
        .mode-control { background: rgba(30, 41, 59, 0.7); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 1rem; padding: 2rem; margin-bottom: 2rem; }
        .mode-btn { padding: 0.75rem 1.5rem; font-weight: 600; border: 2px solid; transition: all 0.3s; text-transform: uppercase; }
        .mode-btn-monitor { border-color: #3b82f6; color: #60a5fa; }
        .mode-btn-monitor.active { background: #3b82f6; color: white; }
        .mode-btn-auto { border-color: #22c55e; color: #4ade80; }
        .mode-btn-auto.active { background: #22c55e; color: white; }
        .mode-btn-semi { border-color: #f97316; color: #fb923c; }
        .mode-btn-semi.active { background: #f97316; color: white; }
        .mode-btn-hybrid { border-color: #a855f7; color: #d8b4fe; }
        .mode-btn-hybrid.active { background: #a855f7; color: white; }
        .signal-table { color: #e2e8f0; }
        .signal-table tbody tr:hover { background: rgba(59, 130, 246, 0.1); }
        .signal-up { color: #4ade80; font-weight: 600; }
        .signal-down { color: #f87171; font-weight: 600; }
        .form-control-modern { background: rgba(15, 23, 42, 0.5); border: 1px solid rgba(255, 255, 255, 0.1); color: #e2e8f0; }
        .btn-modern { background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); border: none; color: white; }
    </style>
</head>
<body>
    <nav class="navbar sticky-top">
        <div class="container-fluid">
            <span class="navbar-brand"><i class="bi bi-lightning-fill"></i> Trading Bot</span>
            <div class="d-flex gap-3">
                <span id="current-time" class="text-muted small"></span>
            </div>
        </div>
    </nav>

    <main class="container-fluid p-4">
        <div class="mode-control">
            <h5><i class="bi bi-cpu"></i> Modos de Operación</h5>
            <p class="text-muted">Selecciona el modo operativo:</p>
            <div class="row g-2 mb-3">
                <div class="col-auto"><button class="mode-btn mode-btn-monitor active" data-mode="MONITOR"><i class="bi bi-eye-fill"></i> Monitor</button></div>
                <div class="col-auto"><button class="mode-btn mode-btn-semi" data-mode="SEMI_AUTO"><i class="bi bi-person-fill"></i> Semi Auto</button></div>
                <div class="col-auto"><button class="mode-btn mode-btn-auto" data-mode="AUTO"><i class="bi bi-robot"></i> Automático</button></div>
                <div class="col-auto"><button class="mode-btn mode-btn-hybrid" data-mode="HYBRID"><i class="bi bi-shuffle"></i> Híbrido</button></div>
            </div>
            <div id="mode-config"></div>
        </div>

        <div class="row mb-4">
            <div class="col-md-3"><div class="stat-card"><div class="stat-value" id="total-signals">-</div><div class="stat-label">Señales</div></div></div>
            <div class="col-md-3"><div class="stat-card"><div class="stat-value" style="color: #4ade80;" id="win-rate">-</div><div class="stat-label">Win Rate</div></div></div>
            <div class="col-md-3"><div class="stat-card"><div class="stat-value" style="color: #fbbf24;" id="profit">-</div><div class="stat-label">Profit</div></div></div>
            <div class="col-md-3"><div class="stat-card"><div class="stat-value" style="color: #a78bfa;" id="status">-</div><div class="stat-label">Estado</div></div></div>
        </div>

        <div class="card-modern">
            <div class="p-4" style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                <h5><i class="bi bi-broadcast"></i> Señales en Tiempo Real</h5>
            </div>
            <table class="table signal-table mb-0">
                <thead style="background: rgba(15, 23, 42, 0.5);">
                    <tr>
                        <th>Activo</th>
                        <th>Dirección</th>
                        <th>Confianza</th>
                        <th>Hora</th>
                        <th>Estado</th>
                    </tr>
                </thead>
                <tbody id="signals-tbody">
                    <tr><td colspan="5" class="text-center py-5 text-muted">Esperando señales...</td></tr>
                </tbody>
            </table>
        </div>
    </main>

    <script>
        function updateTime() {
            document.getElementById('current-time').textContent = new Date().toLocaleTimeString();
        }
        setInterval(updateTime, 1000);
        updateTime();

        document.querySelectorAll('.mode-btn').forEach(btn => {
            btn.addEventListener('click', function() {
                switchMode(this.dataset.mode);
                document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
                this.classList.add('active');
            });
        });

        function switchMode(mode) {
            const cfg = document.getElementById('mode-config');
            if (mode === 'AUTO' || mode === 'HYBRID') {
                cfg.innerHTML = `
                    <div class="row g-3">
                        <div class="col-md-4"><input type="number" class="form-control-modern form-control" id="capital" value="1000" placeholder="Capital ($)"></div>
                        <div class="col-md-4"><input type="number" class="form-control-modern form-control" id="risk" value="1" placeholder="Riesgo (%)"></div>
                        ${mode === 'HYBRID' ? '<div class="col-md-4"><input type="number" class="form-control-modern form-control" id="confidence" value="70" placeholder="Confianza Mín (%)"></div>' : ''}
                        <div class="col-12"><button class="btn-modern" onclick="applyMode('${mode}')">Aplicar</button></div>
                    </div>
                `;
            } else if (mode === 'SEMI_AUTO') {
                cfg.innerHTML = `
                    <div class="row g-3">
                        <div class="col-md-6"><input type="text" class="form-control-modern form-control" id="asset" placeholder="Activo (ej: EURUSD)"></div>
                        <div class="col-12"><button class="btn-modern" onclick="applyMode('SEMI_AUTO')">Aplicar</button></div>
                    </div>
                `;
            } else {
                cfg.innerHTML = '';
            }
        }

        function applyMode(mode) {
            const payload = { mode };
            if (mode === 'AUTO' || mode === 'HYBRID') {
                payload.capital = parseFloat(document.getElementById('capital').value);
                payload.risk_per_trade = parseFloat(document.getElementById('risk').value) / 100;
                if (mode === 'HYBRID') payload.confidence_threshold = parseFloat(document.getElementById('confidence').value) / 100;
            } else if (mode === 'SEMI_AUTO') {
                payload.asset = document.getElementById('asset').value;
            }
            fetch('/api/set_mode', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(payload) })
                .then(r => r.json()).then(data => updateStats());
        }

        function updateStats() {
            fetch('/api/statistics').then(r => r.json()).then(data => {
                document.getElementById('total-signals').textContent = data.total_signals || '-';
                document.getElementById('win-rate').textContent = (data.win_rate || 0).toFixed(1) + '%';
                document.getElementById('profit').textContent = '$' + (data.profit || 0).toFixed(2);
                document.getElementById('status').textContent = data.status || 'OK';
            });
            fetch('/api/current_signals').then(r => r.json()).then(data => {
                const tbody = document.getElementById('signals-tbody');
                const signals = data.signals || [];
                if (signals.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="5" class="text-center py-5 text-muted">Esperando señales...</td></tr>';
                    return;
                }
                tbody.innerHTML = signals.map(s => `
                    <tr>
                        <td><strong>${s.asset}</strong></td>
                        <td><span class="${s.direction === 'CALL' ? 'signal-up' : 'signal-down'}"><i class="bi bi-${s.direction === 'CALL' ? 'arrow-up' : 'arrow-down'}"></i> ${s.direction}</span></td>
                        <td>${(s.confidence || 0).toFixed(2)}</td>
                        <td>${new Date(s.timestamp).toLocaleTimeString()}</td>
                        <td><span class="badge bg-primary">${s.status || 'nuevo'}</span></td>
                    </tr>
                `).join('');
            });
        }
        updateStats();
        setInterval(updateStats, 3000);
    </script>
</body>
</html>
"""

@app.route('/')
def index() -> str:
    return render_template_string(HTML_TEMPLATE)

@app.route('/api/set_mode', methods=['POST'])
def set_mode() -> Tuple[Response, int]:
    """Set bot operation mode (MONITOR, SEMI_AUTO, AUTO, HYBRID)."""
    try:
        data = request.json
        mode = data.get('mode', 'MONITOR')
        bot = trading_state.get('bot_instance')
        
        if not bot or not hasattr(bot, 'phase1_system'):
            return jsonify({'status': 'error', 'message': 'Bot not initialized'}), 400
        
        kwargs = {}
        if mode in ['AUTO', 'HYBRID']:
            kwargs['capital'] = data.get('capital', 1000)
            kwargs['risk_per_trade'] = data.get('risk_per_trade', 0.01)
            if mode == 'HYBRID':
                kwargs['confidence_threshold'] = data.get('confidence_threshold', 0.70)
        elif mode == 'SEMI_AUTO':
            kwargs['asset'] = data.get('asset')
        
        success = bot.phase1_system.set_operation_mode(mode, **kwargs)
        
        if success:
            logger.info(f"[MODE] Switched to {mode} mode")
            return jsonify({'status': 'success', 'message': f'Switched to {mode}'}), 200
        else:
            return jsonify({'status': 'error', 'message': 'Failed to switch mode'}), 400
    except Exception as e:
        logger.error(f"Error setting mode: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/api/statistics', methods=['GET'])
def get_statistics() -> Tuple[Response, int]:
    """Get current trading statistics."""
    try:
        return jsonify({
            'total_signals': len(trading_state.get('current_signals', [])),
            'win_rate': trading_state.get('statistics', {}).get('win_rate', 0),
            'profit': trading_state.get('statistics', {}).get('total_profit', 0),
            'status': 'RUNNING'
        }), 200
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/current_signals', methods=['GET'])
def get_current_signals() -> Tuple[Response, int]:
    """Get current signals."""
    try:
        signals = trading_state.get('current_signals', [])
        return jsonify({'signals': signals}), 200
    except Exception as e:
        logger.error(f"Error getting signals: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/signal', methods=['POST'])
def add_signal() -> Tuple[Response, int]:
    """Add a new signal."""
    try:
        signal = request.json
        trading_state['current_signals'].insert(0, signal)
        if len(trading_state['current_signals']) > 10:
            trading_state['current_signals'] = trading_state['current_signals'][:10]
        return jsonify({'status': 'ok'}), 200
    except Exception as e:
        logger.error(f"Error adding signal: {e}")
        return jsonify({'status': 'error'}), 500

@app.route('/api/status', methods=['GET'])
def get_status() -> Tuple[Response, int]:
    """Get bot status."""
    try:
        return jsonify({
            'current_signals': trading_state.get('current_signals', []),
            'statistics': trading_state.get('statistics', {}),
            'asset_categories': trading_state.get('asset_categories', {})
        }), 200
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        return jsonify({'error': str(e)}), 500

@app.after_request
def after_request(response):
    """Record request metrics"""
    try:
        if hasattr(request, 'start_time'):
            duration = time.time() - request.start_time
            http_request_duration_seconds.labels(
                method=request.method,
                endpoint=request.path
            ).observe(duration)
    except:
        pass
    return response

def run_server(bot_instance: Any) -> None:
    """Start the Flask web server."""
    try:
        trading_state['bot_instance'] = bot_instance
        logger.info("Bot instance registered with web server")
        
        if hasattr(bot_instance, 'config'):
            config = bot_instance.config
            host = config.get('web_server', {}).get('host', '127.0.0.1')
            port = config.get('web_server', {}).get('port', 5000)
            logger.info(f"Starting web server on {host}:{port}")
            app.run(host=host, port=port, debug=False, use_reloader=False)
        else:
            app.run(host='127.0.0.1', port=5000, debug=False, use_reloader=False)
    except Exception as e:
        logger.critical(f"Fatal error in run_server: {e}")
        raise

def update_statistics(stats: Dict[str, Any]) -> None:
    """Update statistics in trading state."""
    trading_state['statistics'] = stats
    logger.debug(f"Statistics updated: {stats}")
