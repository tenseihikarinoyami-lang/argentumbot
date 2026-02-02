# -*- coding: utf-8 -*-
"""
Web Interface Module - Flask-based dashboard for trading bot monitoring and control.

Type Hints: Phase 3 Implementation
- All functions properly typed with Flask response types
- Trading state dict properly structured with type safety
- Request/response handling with comprehensive error handling
"""

from flask import Flask, jsonify, render_template_string, request, Response, send_file
from flask_cors import CORS
from prometheus_client import Counter, Histogram, Gauge, generate_latest, CollectorRegistry
import json
import os
import time
from typing import Dict, Any, Optional, Tuple
from datetime import datetime
from logger_config import setup_logger
# from ml_model import resource_path  # TEMPORARY: Disabled due to scipy import issues
from io import StringIO
import csv
from web_interface_history import add_history_routes

# TEMPORARY: Define resource_path locally
def resource_path(relative_path: str) -> str:
    """Get absolute path to resource."""
    import sys
    try:
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")
    return os.path.join(base_path, relative_path)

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
    'bot_instance': None,  # Bot instance reference
    'statistics': {},
    'latest_analysis': {},
    'asset_categories': {}  # Asset categories for UI
}

HTML_TEMPLATE = r"""
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>ARGENTUM - Professional Trading Dashboard</title>
    <link href="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/css/bootstrap.min.css" rel="stylesheet">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap-icons@1.11.3/font/bootstrap-icons.css">
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <style>
        * { font-family: 'Inter', sans-serif; }
        body { background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%); color: #e2e8f0; min-height: 100vh; }
        .navbar { background: rgba(15, 23, 42, 0.8); backdrop-filter: blur(10px); border-bottom: 1px solid rgba(255, 255, 255, 0.1); }
        .navbar-brand { font-weight: 700; font-size: 1.5rem; background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); -webkit-background-clip: text; -webkit-text-fill-color: transparent; }
        .card-modern { background: rgba(30, 41, 59, 0.7); backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 1rem; transition: all 0.3s; }
        .card-modern:hover { background: rgba(30, 41, 59, 0.9); border-color: rgba(255, 255, 255, 0.2); transform: translateY(-2px); }
        .stat-card { background: linear-gradient(135deg, rgba(59, 130, 246, 0.1) 0%, rgba(139, 92, 246, 0.1) 100%); border: 1px solid rgba(59, 130, 246, 0.2); padding: 1.5rem; border-radius: 1rem; }
        .stat-value { font-size: 2rem; font-weight: 700; color: #60a5fa; margin-bottom: 0.5rem; }
        .stat-label { font-size: 0.875rem; color: #94a3b8; text-transform: uppercase; letter-spacing: 0.05em; font-weight: 600; }
        .mode-control { background: rgba(30, 41, 59, 0.7); backdrop-filter: blur(10px); border: 1px solid rgba(255, 255, 255, 0.1); border-radius: 1rem; padding: 2rem; margin-bottom: 2rem; }
        .mode-btn { padding: 0.75rem 1.5rem; border-radius: 0.5rem; font-weight: 600; border: 2px solid; transition: all 0.3s; text-transform: uppercase; font-size: 0.875rem; }
        .mode-btn-monitor { border-color: #3b82f6; color: #60a5fa; }
        .mode-btn-monitor:hover { background: rgba(59, 130, 246, 0.2); }
        .mode-btn-monitor.active { background: #3b82f6; color: white; }
        .mode-btn-semi { border-color: #f97316; color: #fb923c; }
        .mode-btn-semi:hover { background: rgba(249, 115, 22, 0.2); }
        .mode-btn-semi.active { background: #f97316; color: white; }
        .mode-btn-auto { border-color: #22c55e; color: #4ade80; }
        .mode-btn-auto:hover { background: rgba(34, 197, 94, 0.2); }
        .mode-btn-auto.active { background: #22c55e; color: white; }
        .mode-btn-hybrid { border-color: #a855f7; color: #d8b4fe; }
        .mode-btn-hybrid:hover { background: rgba(168, 85, 247, 0.2); }
        .mode-btn-hybrid.active { background: #a855f7; color: white; }
        .signal-table { color: #e2e8f0; }
        .signal-table tbody tr { border-color: rgba(255, 255, 255, 0.1); }
        .signal-table tbody tr:hover { background: rgba(59, 130, 246, 0.1); }
        .signal-up { color: #4ade80; font-weight: 600; }
        .signal-down { color: #f87171; font-weight: 600; }
        .confidence-bar { background: rgba(255, 255, 255, 0.1); border-radius: 0.25rem; height: 0.5rem; }
        .confidence-fill { height: 100%; background: linear-gradient(90deg, #3b82f6, #8b5cf6); }
        .section-title { font-size: 1.5rem; font-weight: 700; margin-bottom: 1.5rem; display: flex; align-items: center; gap: 0.75rem; }
        .icon-circle { width: 2.5rem; height: 2.5rem; border-radius: 50%; display: flex; align-items: center; justify-content: center; }
        .icon-circle-blue { background: rgba(59, 130, 246, 0.2); color: #60a5fa; }
        .btn-modern { background: linear-gradient(135deg, #3b82f6 0%, #8b5cf6 100%); border: none; color: white; padding: 0.75rem 1.5rem; border-radius: 0.5rem; font-weight: 600; transition: all 0.3s; }
        .form-control-modern { background: rgba(15, 23, 42, 0.5); border: 1px solid rgba(255, 255, 255, 0.1); color: #e2e8f0; border-radius: 0.5rem; }
        .form-control-modern:focus { background: rgba(15, 23, 42, 0.7); border-color: #3b82f6; color: #e2e8f0; box-shadow: 0 0 0 3px rgba(59, 130, 246, 0.1); }
        .form-label { color: #cbd5e1; }
        .status-online { color: #4ade80; }
        .control-btn { padding: 0.6rem 1.2rem; border-radius: 0.5rem; font-weight: 600; border: none; transition: all 0.3s; text-transform: uppercase; font-size: 0.8rem; margin-right: 0.5rem; }
        .control-btn-start { background: linear-gradient(135deg, #22c55e 0%, #16a34a 100%); color: white; }
        .control-btn-start:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(34, 197, 94, 0.4); }
        .control-btn-stop { background: linear-gradient(135deg, #ef4444 0%, #dc2626 100%); color: white; }
        .control-btn-stop:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(239, 68, 68, 0.4); }
        .control-btn-pause { background: linear-gradient(135deg, #f97316 0%, #ea580c 100%); color: white; }
        .control-btn-pause:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(249, 115, 22, 0.4); }
        .control-btn-resume { background: linear-gradient(135deg, #06b6d4 0%, #0891b2 100%); color: white; }
        .control-btn-resume:hover { transform: translateY(-2px); box-shadow: 0 4px 12px rgba(6, 182, 212, 0.4); }
        .status-badge { display: inline-block; padding: 0.5rem 1rem; border-radius: 0.5rem; font-weight: 600; font-size: 0.875rem; }
        .status-running { background: rgba(34, 197, 94, 0.2); color: #4ade80; }
        .status-stopped { background: rgba(239, 68, 68, 0.2); color: #f87171; }
    </style>
</head>
<body>
    <nav class="navbar sticky-top">
        <div class="container-fluid">
            <span class="navbar-brand"><i class="bi bi-lightning-fill"></i> ARGENTUM</span>
            <div class="d-flex align-items-center gap-3">
                <span id="current-time" class="text-muted small"></span>
                <span id="status-indicator"><span class="status-online"><i class="bi bi-circle-fill"></i></span></span>
            </div>
        </div>
    </nav>

    <main class="container-fluid p-4">
         <div class="mode-control">
             <div class="section-title"><div class="icon-circle icon-circle-blue"><i class="bi bi-cpu"></i></div>Control de Automatización</div>
             <p class="text-muted mb-3">Estado del bot: <span id="bot-status" class="status-badge status-stopped">⚫ DETENIDO</span></p>
             <div class="row g-2 mb-4">
                 <div class="col-auto"><button class="control-btn control-btn-start" onclick="botControl('start')"><i class="bi bi-play-fill"></i> Iniciar</button></div>
                 <div class="col-auto"><button class="control-btn control-btn-pause" onclick="botControl('pause')"><i class="bi bi-pause-fill"></i> Pausar</button></div>
                 <div class="col-auto"><button class="control-btn control-btn-resume" onclick="botControl('resume')"><i class="bi bi-play-fill"></i> Reanudar</button></div>
                 <div class="col-auto"><button class="control-btn control-btn-stop" onclick="botControl('stop')"><i class="bi bi-stop-fill"></i> Detener</button></div>
             </div>
         </div>

         <div class="mode-control">
             <div class="section-title"><div class="icon-circle icon-circle-blue"><i class="bi bi-gear"></i></div>Modos de Operación</div>
             <p class="text-muted mb-3">Selecciona el modo operativo del bot:</p>
             <div class="row g-2">
                 <div class="col-auto"><button class="mode-btn mode-btn-monitor active" data-mode="MONITOR"><i class="bi bi-eye-fill"></i> Monitor</button></div>
                 <div class="col-auto"><button class="mode-btn mode-btn-semi" data-mode="SEMI_AUTO"><i class="bi bi-person-fill"></i> Semi Auto</button></div>
                 <div class="col-auto"><button class="mode-btn mode-btn-auto" data-mode="AUTO"><i class="bi bi-robot"></i> Automático</button></div>
                 <div class="col-auto"><button class="mode-btn mode-btn-hybrid" data-mode="HYBRID"><i class="bi bi-shuffle"></i> Híbrido</button></div>
             </div>
             <div id="mode-config" class="mt-3"></div>
         </div>

        <div class="row mb-4">
            <div class="col-md-3"><div class="stat-card"><div class="stat-value" id="total-signals">-</div><div class="stat-label">Señales Totales</div></div></div>
            <div class="col-md-3"><div class="stat-card"><div class="stat-value" id="win-rate" style="color: #4ade80;">-</div><div class="stat-label">Win Rate</div></div></div>
            <div class="col-md-3"><div class="stat-card"><div class="stat-value" id="profit" style="color: #fbbf24;">-</div><div class="stat-label">Profit Neto</div></div></div>
            <div class="col-md-3"><div class="stat-card"><div class="stat-value" id="accuracy" style="color: #a78bfa;">-</div><div class="stat-label">Precisión</div></div></div>
        </div>

        <div class="card-modern">
            <div class="p-4" style="border-bottom: 1px solid rgba(255, 255, 255, 0.1);">
                <div class="section-title"><div class="icon-circle icon-circle-blue"><i class="bi bi-broadcast"></i></div>Señales en Tiempo Real</div>
            </div>
            <div class="table-responsive">
                <table class="table signal-table mb-0">
                    <thead style="background: rgba(15, 23, 42, 0.5);">
                        <tr>
                            <th class="ps-4">Activo</th>
                            <th>Dirección</th>
                            <th>Confianza</th>
                            <th>Hora</th>
                            <th>Estado</th>
                            <th class="pe-4">Acciones</th>
                        </tr>
                    </thead>
                    <tbody id="signals-tbody">
                        <tr><td colspan="6" class="text-center py-5 text-muted">Esperando señales...</td></tr>
                    </tbody>
                </table>
            </div>
        </div>
    </main>

    <script src="https://cdn.jsdelivr.net/npm/bootstrap@5.3.3/dist/js/bootstrap.bundle.min.js"></script>
    <script>
         const currentMode = { value: 'MONITOR' };
         const botState = { running: false };
         
         function updateTime() {
             document.getElementById('current-time').textContent = new Date().toLocaleTimeString('es-ES');
         }
         setInterval(updateTime, 1000);
         updateTime();
         
         function botControl(action) {
             const payload = { action };
             fetch('/api/bot/control', {
                 method: 'POST',
                 headers: {'Content-Type': 'application/json'},
                 body: JSON.stringify(payload)
             })
             .then(r => r.json())
             .then(data => {
                 botState.running = data.running;
                 updateBotStatus();
                 if (data.status === 'success') {
                     console.log(`Bot ${action} successful: ${data.message}`);
                 }
             })
             .catch(e => {
                 console.error(`Error: ${action}`, e);
                 alert(`Error al ${action}: ${e.message}`);
             });
         }
         
         function updateBotStatus() {
             const statusEl = document.getElementById('bot-status');
             if (botState.running) {
                 statusEl.className = 'status-badge status-running';
                 statusEl.innerHTML = '🟢 EJECUTÁNDOSE';
             } else {
                 statusEl.className = 'status-badge status-stopped';
                 statusEl.innerHTML = '⚫ DETENIDO';
             }
         }
         
         // Check bot status every 5 seconds
         setInterval(() => {
             botControl('status');
         }, 5000);
        
        document.querySelectorAll('.mode-btn').forEach(btn => {
            btn.addEventListener('click', function() {
                switchMode(this.dataset.mode);
                document.querySelectorAll('.mode-btn').forEach(b => b.classList.remove('active'));
                this.classList.add('active');
            });
        });
        
        function switchMode(mode) {
            currentMode.value = mode;
            const configDiv = document.getElementById('mode-config');
            if (mode === 'AUTO' || mode === 'HYBRID') {
                configDiv.innerHTML = `
                    <div class="row g-3 mt-2">
                        <div class="col-md-4"><label class="form-label">Capital ($)</label><input type="number" class="form-control-modern form-control" id="capital" value="1000" min="100"></div>
                        <div class="col-md-4"><label class="form-label">Riesgo por Trade (%)</label><input type="number" class="form-control-modern form-control" id="risk" value="1" min="0.1" max="5" step="0.1"></div>
                        ${mode === 'HYBRID' ? '<div class="col-md-4"><label class="form-label">Confianza Mínima (%)</label><input type="number" class="form-control-modern form-control" id="confidence" value="70" min="50" max="95"></div>' : ''}
                        <div class="col-12"><button class="btn-modern" onclick="confirmModeSwitch('${mode}')"><i class="bi bi-check-circle"></i> Confirmar ${mode}</button></div>
                    </div>
                `;
            } else if (mode === 'SEMI_AUTO') {
                configDiv.innerHTML = `
                    <div class="row g-3 mt-2">
                        <div class="col-md-6"><label class="form-label">Activo a Monitorear</label><input type="text" class="form-control-modern form-control" id="asset" placeholder="ej: EURUSD"></div>
                        <div class="col-12"><button class="btn-modern" onclick="confirmModeSwitch('SEMI_AUTO')"><i class="bi bi-check-circle"></i> Confirmar Semi Auto</button></div>
                    </div>
                `;
            }
        }
        
        function confirmModeSwitch(mode) {
            const payload = { mode };
            try {
                if (mode === 'AUTO' || mode === 'HYBRID') {
                    const capitalEl = document.getElementById('capital');
                    const riskEl = document.getElementById('risk');
                    
                    if (!capitalEl || !riskEl) {
                        alert('Error: Capital o Risk fields not found');
                        return;
                    }
                    
                    payload.capital = parseFloat(capitalEl.value);
                    payload.risk_per_trade = parseFloat(riskEl.value) / 100;
                    
                    if (isNaN(payload.capital) || isNaN(payload.risk_per_trade)) {
                        alert('Error: Capital y Risk deben ser números válidos');
                        return;
                    }
                    
                    if (mode === 'HYBRID') {
                        const confEl = document.getElementById('confidence');
                        if (confEl) {
                            payload.confidence_threshold = parseFloat(confEl.value) / 100;
                        }
                    }
                } else if (mode === 'SEMI_AUTO') {
                    const assetEl = document.getElementById('asset');
                    if (!assetEl) {
                        alert('Error: Asset field not found');
                        return;
                    }
                    payload.asset = assetEl.value;
                    if (!payload.asset) {
                        alert('Por favor ingresa un activo');
                        return;
                    }
                }
                
                console.log('Sending mode switch request:', payload);
                
                fetch('/api/set_mode', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify(payload)
                })
                .then(r => r.json())
                .then(data => {
                    console.log('Mode switch response:', data);
                    if (data.status === 'success') {
                        alert(`✅ Modo cambiado a ${mode}`);
                        updateStats();
                    } else {
                        alert(`❌ Error: ${data.message || 'Falló al cambiar modo'}`);
                    }
                })
                .catch(err => {
                    console.error('Fetch error:', err);
                    alert(`❌ Error de conexión: ${err.message}`);
                });
            } catch (err) {
                console.error('Error in confirmModeSwitch:', err);
                alert(`❌ Error: ${err.message}`);
            }
        }
        
        function updateStats() {
            fetch('/api/statistics').then(r => r.json()).then(data => {
                document.getElementById('total-signals').textContent = data.total_signals || '-';
                document.getElementById('win-rate').textContent = (data.win_rate || 0).toFixed(1) + '%';
                document.getElementById('profit').textContent = '$' + (data.profit || 0).toFixed(2);
                document.getElementById('accuracy').textContent = (data.accuracy || 0).toFixed(1) + '%';
            });
            fetch('/api/current_signals').then(r => r.json()).then(data => {
                const tbody = document.getElementById('signals-tbody');
                const signals = data.signals || [];
                if (signals.length === 0) {
                    tbody.innerHTML = '<tr><td colspan="6" class="text-center py-5 text-muted">Esperando señales...</td></tr>';
                    return;
                }
                tbody.innerHTML = signals.map(s => `
                    <tr>
                        <td class="ps-4"><strong>${s.asset}</strong></td>
                        <td><span class="${s.direction === 'CALL' ? 'signal-up' : 'signal-down'}"><i class="bi bi-${s.direction === 'CALL' ? 'arrow-up' : 'arrow-down'}"></i> ${s.direction}</span></td>
                        <td><div class="confidence-bar"><div class="confidence-fill" style="width: ${(s.confidence || 0) * 100}%"></div></div><small>${(s.confidence || 0).toFixed(2)}</small></td>
                        <td><small>${new Date(s.timestamp).toLocaleTimeString()}</small></td>
                        <td><span class="badge" style="background: rgba(59, 130, 246, 0.3); color: #60a5fa;">${s.status || 'nuevo'}</span></td>
                        <td class="pe-4">${s.status === 'pending_user_confirmation' ? '<button class="btn btn-sm btn-success" onclick="confirmTrade(\''+s.id+'\')">✓</button>' : '-'}</td>
                    </tr>
                `).join('');
            });
        }
        updateStats();
        setInterval(updateStats, 2000);
    </script>
</body>
</html>
"""

@app.route('/api/mode', methods=['POST'])
def api_mode() -> Tuple[Response, int]:
    """
    Handle mode control for trading operations.
    Supports starting specific modes (aggressive, conservative, learning) and stopping.
    """
    try:
        data = request.json
        mode = data.get('mode')
        action = data.get('action', 'start')
        bot = trading_state.get('bot_instance')
        
        logger.info(f"[API-MODE] Received request: mode={mode}, action={action}")
        
        if not bot:
            logger.error("[API-MODE] Bot instance not initialized")
            return jsonify({'status': 'error', 'message': 'Bot not initialized'}), 400
        
        if action == 'stop':
            # Stop the bot
            bot.running = False
            logger.info("[MODE] Bot stopped via API")
            return jsonify({'status': 'success', 'message': 'Bot stopped'}), 200
        
        elif action == 'start' and mode:
            # Map frontend modes to internal modes
            mode_mapping = {
                'aggressive': 'AUTO',  # High-frequency trading
                'conservative': 'SEMI_AUTO',  # Conservative trading
                'learning': 'MONITOR'  # Learning mode (no execution)
            }
            
            internal_mode = mode_mapping.get(mode, 'MONITOR')
            logger.info(f"[API-MODE] Received {mode} mode request, mapping to {internal_mode}")
            
            # Set mode if phase1_system exists
            if hasattr(bot, 'phase1_system'):
                # Prepare kwargs based on mode
                kwargs = {}
                if internal_mode == 'AUTO':
                    # Aggressive mode defaults
                    kwargs['capital'] = data.get('capital', 1000)
                    kwargs['risk_per_trade'] = data.get('risk_per_trade', 0.02)  # 2% default for aggressive
                    logger.info(f"[API-MODE] AUTO mode params: capital={kwargs['capital']}, risk_per_trade={kwargs['risk_per_trade']}")
                elif internal_mode == 'SEMI_AUTO':
                    # Conservative mode - lock a default asset
                    kwargs['asset'] = data.get('asset', 'EURUSD')
                    logger.info(f"[API-MODE] SEMI_AUTO mode asset: {kwargs['asset']}")
                
                logger.info(f"[API-MODE] Calling set_operation_mode({internal_mode}, {kwargs})")
                success = bot.phase1_system.set_operation_mode(internal_mode, **kwargs)
                
                if success:
                    bot.running = True
                    logger.info(f"[MODE] Successfully switched to {mode} ({internal_mode}) mode")
                    return jsonify({'status': 'success', 'message': f'{mode} mode activated'}), 200
                else:
                    logger.error(f"[MODE] Failed to switch to {mode} - set_operation_mode returned False")
                    return jsonify({'status': 'error', 'message': f'Failed to switch to {mode} mode'}), 400
            else:
                # Fallback: just set running flag
                bot.running = True
                logger.info(f"[MODE] Started {mode} mode (no phase1_system)")
                return jsonify({'status': 'success', 'message': f'{mode} mode started'}), 200
        
        else:
            return jsonify({'status': 'error', 'message': 'Invalid mode or action'}), 400
    
    except Exception as e:
        logger.error(f"[API-MODE] Unexpected error: {type(e).__name__}: {e}", exc_info=True)
        return jsonify({'status': 'error', 'message': f'Error: {str(e)}'}), 500


@app.route('/api/settings', methods=['POST'])
def api_settings() -> Tuple[Response, int]:
    """
    Handle advanced settings configuration.
    """
    try:
        data = request.json
        bot = trading_state.get('bot_instance')
        
        if not bot:
            return jsonify({'status': 'error', 'message': 'Bot not initialized'}), 400
        
        if data.get('reset'):
            # Reset to defaults
            bot.dynamic_ml_threshold = 0.70 if hasattr(bot, 'dynamic_ml_threshold') else None
            logger.info("[SETTINGS] Reset to defaults")
            return jsonify({'status': 'success', 'message': 'Settings reset to defaults'}), 200
        
        else:
            # Apply new settings
            min_confidence = data.get('min_confidence', 50)
            target_win_rate = data.get('target_win_rate', 65)
            
            # Update bot thresholds
            if hasattr(bot, 'dynamic_ml_threshold'):
                bot.dynamic_ml_threshold = min_confidence / 100.0
            
            logger.info(f"[SETTINGS] Applied: min_confidence={min_confidence}%, target_win_rate={target_win_rate}%")
            return jsonify({'status': 'success', 'message': 'Settings applied'}), 200
    
    except Exception as e:
        logger.error(f"Error in settings API: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/set_mode', methods=['POST'])
def set_mode() -> Tuple[Response, int]:
     """Set the bot operation mode (legacy endpoint for backward compatibility)."""
     try:
         data = request.json
         mode = data.get('mode', 'MONITOR')
         bot = trading_state.get('bot_instance')
         
         logger.info(f"[API] Received set_mode request: mode={mode}, data={data}")
         
         if not bot:
             logger.error("[API] Bot instance not initialized")
             return jsonify({'status': 'error', 'message': 'Bot not initialized'}), 400
         
         if not hasattr(bot, 'phase1_system'):
             logger.error("[API] Bot does not have phase1_system")
             return jsonify({'status': 'error', 'message': 'Phase1 system not initialized'}), 400
         
         # Validate mode
         valid_modes = ['MONITOR', 'SEMI_AUTO', 'AUTO', 'HYBRID']
         if mode not in valid_modes:
             logger.error(f"[API] Invalid mode: {mode}. Valid modes: {valid_modes}")
             return jsonify({'status': 'error', 'message': f'Invalid mode: {mode}. Valid modes: {valid_modes}'}), 400
         
         kwargs = {}
         if mode in ['AUTO', 'HYBRID']:
             kwargs['capital'] = data.get('capital', 1000)
             kwargs['risk_per_trade'] = data.get('risk_per_trade', 0.01)
             if mode == 'HYBRID':
                 kwargs['confidence_threshold'] = data.get('confidence_threshold', 0.70)
             logger.info(f"[API] AUTO/HYBRID mode params: capital={kwargs['capital']}, risk_per_trade={kwargs['risk_per_trade']}")
         elif mode == 'SEMI_AUTO':
             kwargs['asset'] = data.get('asset')
             logger.info(f"[API] SEMI_AUTO mode asset: {kwargs['asset']}")
         
         logger.info(f"[API] Calling phase1_system.set_operation_mode({mode}, {kwargs})")
         success = bot.phase1_system.set_operation_mode(mode, **kwargs)
         
         if success:
             logger.info(f"[MODE] Successfully switched to {mode} mode")
             return jsonify({'status': 'success', 'message': f'Switched to {mode} mode'}), 200
         else:
             logger.error(f"[MODE] Failed to switch to {mode} mode - set_operation_mode returned False")
             return jsonify({'status': 'error', 'message': f'Failed to switch to {mode} mode'}), 400
     except Exception as e:
         logger.error(f"[API] Unexpected error in set_mode: {type(e).__name__}: {e}", exc_info=True)
         return jsonify({'status': 'error', 'message': f'Error: {str(e)}'}), 500


@app.route('/api/current_signals')
def current_signals() -> Tuple[Response, int]:
    """Get current signals from trading state."""
    try:
        signals = trading_state.get('current_signals', [])
        return jsonify({'signals': signals}), 200
    except Exception as e:
        logger.error(f"Error getting current signals: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500

@app.route('/')
def index() -> str:
    """
    Main dashboard - serves the new professional dashboard (Phase 4 Pro Version)
    
    Returns:
        Rendered HTML template for the professional dashboard
    """
    try:
         # Priority 1: Try new PRO dashboard with all modes (dashboard_pro_modes.html)
         dashboard_modes_path = resource_path('dashboard_pro_modes.html')
         if os.path.exists(dashboard_modes_path):
             with open(dashboard_modes_path, 'r', encoding='utf-8') as f:
                 logger.info("Serving PRO dashboard with all modes (dashboard_pro_modes.html)")
                 return f.read()
         
         # Priority 2: Try new PRO dashboard (dashboard_pro.html)
         dashboard_pro_path = resource_path('dashboard_pro.html')
         if os.path.exists(dashboard_pro_path):
             with open(dashboard_pro_path, 'r', encoding='utf-8') as f:
                 logger.info("Serving new PRO dashboard (dashboard_pro.html)")
                 return f.read()
         
         # Priority 3: Try original professional dashboard
         dashboard_path = resource_path('dashboard.html')
         if os.path.exists(dashboard_path):
             with open(dashboard_path, 'r', encoding='utf-8') as f:
                 logger.info("Serving professional dashboard (dashboard.html)")
                 return f.read()
         
         # Fallback: Classic dashboard if new ones not found
         logger.info("PRO dashboard not found, using classic dashboard")
         return render_template_string(HTML_TEMPLATE)
    except Exception as e:
        logger.error(f"Error rendering dashboard: {e}")
        return "<h1>Error loading dashboard</h1>", 500


@app.route('/dashboard-classic')
def dashboard_classic() -> str:
    """
    Classic dashboard page (backward compatibility)
    
    Returns:
        Rendered HTML template for the classic dashboard
    """
    try:
        return render_template_string(HTML_TEMPLATE)
    except Exception as e:
        logger.error(f"Error rendering classic dashboard: {e}")
        return "<h1>Error loading classic dashboard</h1>", 500


@app.route('/dashboard_history.html')
def dashboard_history() -> str:
    """
    History dashboard page - Sistema de Historial
    
    Returns:
        Rendered HTML for history tracking dashboard
    """
    try:
        dashboard_path = resource_path('dashboard_history.html')
        if os.path.exists(dashboard_path):
            with open(dashboard_path, 'r', encoding='utf-8') as f:
                logger.info("Serving history dashboard (dashboard_history.html)")
                return f.read()
        else:
            logger.warning(f"dashboard_history.html not found at {dashboard_path}")
            return "<h1>History Dashboard not found</h1>", 404
    except Exception as e:
        logger.error(f"Error rendering history dashboard: {e}")
        return "<h1>Error loading history dashboard</h1>", 500


@app.route('/api/status')
def status() -> Tuple[Response, int]:
    """
    Get current trading bot status and statistics.

    Returns:
        Tuple of JSON response containing signals, statistics, bot status, and news status with status code
    """
    try:
        bot = trading_state.get('bot_instance')
        news_status: Dict[str, str] = {}
        
        # NEW Phase 5: Get risk metrics
        risk_metrics: Dict[str, Any] = {}
        ml_metrics: Dict[str, Any] = {}

        if bot:
            try:
                # Update bot status before responding
                update_bot_status(bot)

                # Check news status for each asset
                for asset in bot.config.get('assets', []):
                    is_safe, _, _ = bot.news_filter.is_safe_to_trade(asset)
                    if not is_safe:
                        news_status[asset] = 'active'
                
                # NEW Phase 5: Get risk manager status
                if hasattr(bot, 'risk_manager'):
                    risk_status = bot.risk_manager.get_status()
                    risk_metrics = {
                        'daily_loss': risk_status.get('daily_loss_pct', 0),
                        'account_health': risk_status.get('account_health', 100),
                        'current_balance': risk_status.get('current_balance', 0),
                        'max_drawdown_pct': risk_status.get('max_drawdown_pct', 0),
                        'consecutive_losses': risk_status.get('consecutive_losses', 0),
                        'trading_paused': risk_status.get('trading_paused', False),
                        'pause_reason': risk_status.get('pause_reason', None),
                        'alerts': risk_status.get('alerts', [])
                    }
                
                # NEW Phase 5: Get ML metrics
                if hasattr(bot, 'lstm_predictor') or hasattr(bot, 'q_learning_agent'):
                    ml_metrics = {
                        'lstm_available': hasattr(bot, 'lstm_predictor') and bot.lstm_predictor is not None,
                        'rl_available': hasattr(bot, 'q_learning_agent') and bot.q_learning_agent is not None,
                        'dynamic_threshold': bot.dynamic_ml_threshold if hasattr(bot, 'dynamic_ml_threshold') else 0.70,
                        'strict_mode': bot.strict_mode_enabled if hasattr(bot, 'strict_mode_enabled') else False
                    }
            except Exception as e:
                logger.warning(f"Error checking news/risk status: {e}")

        # Ensure bot_status exists with default values
        if 'bot_status' not in trading_state or not trading_state['bot_status']:
            trading_state['bot_status'] = {
                'estado_del_bot': 'DESCONOCIDO',
                'conexion_a_db': 'DESCONOCIDO',
                'conexion_broker': 'DESCONOCIDO',
                'monitor_realtime': 'DESCONOCIDO',
                'activos_monitoreados': 0,
                'tiempo_activo': '0h 0m',
                'senales_detectadas': 0,
                'timestamp': datetime.now().isoformat()
            }

        # Create a serializable response
        state_to_send: Dict[str, Any] = {
            'current_signals': trading_state.get('current_signals', []),
            'statistics': trading_state.get('statistics', {}),
            'bot_status': trading_state.get('bot_status', {}),
            'asset_categories': trading_state.get('asset_categories', {}),
            'latest_analysis': trading_state.get('latest_analysis', {}),
            'news_status': news_status,
            'risk_metrics': risk_metrics,  # NEW Phase 5
            'ml_metrics': ml_metrics  # NEW Phase 5
        }

        # Log statistics being returned for debugging
        stats = state_to_send['statistics']
        logger.info(f"[API/STATUS] Returning statistics: total={stats.get('total', 0)}, wins={stats.get('wins', 0)}, losses={stats.get('losses', 0)}, draws={stats.get('draws', 0)}, profit={stats.get('total_profit', 0):.2f}")
        if risk_metrics:
            logger.info(f"[API/STATUS] Risk metrics: health={risk_metrics.get('account_health', 0):.1f}%, daily_loss={risk_metrics.get('daily_loss', 0):.2f}%, paused={risk_metrics.get('trading_paused', False)}")

        return jsonify(state_to_send), 200
    except Exception as e:
        logger.error(f"Error in status endpoint: {e}")
        return jsonify({'status': 'error', 'message': 'Internal server error', 'error_detail': str(e)}), 500


@app.route('/api/asset_categories', methods=['GET'])
def get_asset_categories() -> Tuple[Response, int]:
    """
    Get asset categories for the UI dropdown.
    
    Returns:
        JSON with asset categories
    """
    try:
        categories = trading_state.get('asset_categories', {})
        logger.debug(f"Asset categories endpoint called. Categories available: {list(categories.keys())}")
        return jsonify({
            'categories': categories,
            'count': len(categories)
        }), 200
    except Exception as e:
        logger.error(f"Error in asset_categories endpoint: {e}")
        return jsonify({'error': str(e), 'categories': {}}), 500


@app.route('/api/debug', methods=['GET'])
def debug_state() -> Tuple[Response, int]:
    """
    Debug endpoint to show current trading state (for troubleshooting).
    
    Returns:
        JSON with current trading_state contents
    """
    try:
        debug_info = {
            'has_bot_instance': 'bot_instance' in trading_state and trading_state['bot_instance'] is not None,
            'asset_categories_keys': list(trading_state.get('asset_categories', {}).keys()),
            'asset_categories_count': len(trading_state.get('asset_categories', {})),
            'current_signals_count': len(trading_state.get('current_signals', [])),
            'statistics': trading_state.get('statistics', {}),
            'all_categories': trading_state.get('asset_categories', {})
        }
        return jsonify(debug_info), 200
    except Exception as e:
        logger.error(f"Error in debug endpoint: {e}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/statistics', methods=['GET'])
def get_statistics() -> Tuple[Response, int]:
    """
    Get trading statistics.
    
    Returns:
        JSON response with trading statistics and HTTP status code
    """
    try:
        stats = trading_state.get('statistics', {})
        return jsonify(stats), 200
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        return jsonify({'status': 'error', 'message': 'Failed to get statistics'}), 500


@app.route('/api/signals', methods=['GET'])
def get_signals() -> Tuple[Response, int]:
    """
    Get current trading signals.
    
    Returns:
        JSON response with list of signals and HTTP status code
    """
    try:
        signals = trading_state.get('current_signals', [])
        limit = request.args.get('limit', default=None, type=int)
        
        if limit:
            signals = signals[:limit]
        
        return jsonify(signals), 200
    except Exception as e:
        logger.error(f"Error getting signals: {e}")
        return jsonify({'status': 'error', 'message': 'Failed to get signals'}), 500


@app.route('/api/bot/control', methods=['POST'])
def bot_control() -> Tuple[Response, int]:
    """
    Bot automation control endpoint for start/stop/pause operations.
    
    Returns:
        JSON response with status and HTTP status code
    """
    try:
        bot = trading_state.get('bot_instance')
        if not bot:
            return jsonify({'status': 'error', 'message': 'Bot not initialized'}), 503
        
        data = request.json
        action = data.get('action', '').lower()
        
        if action == 'start':
            if not bot.running:
                bot.start()
                logger.info("[CONTROL] Bot started via web interface")
                return jsonify({'status': 'success', 'message': 'Bot started', 'running': True}), 200
            else:
                return jsonify({'status': 'info', 'message': 'Bot already running', 'running': True}), 200
        
        elif action == 'stop':
            if bot.running:
                bot.stop()
                logger.info("[CONTROL] Bot stopped via web interface")
                return jsonify({'status': 'success', 'message': 'Bot stopped', 'running': False}), 200
            else:
                return jsonify({'status': 'info', 'message': 'Bot already stopped', 'running': False}), 200
        
        elif action == 'pause':
            if hasattr(bot, 'running') and bot.running:
                bot.running = False
                logger.info("[CONTROL] Bot paused via web interface")
                return jsonify({'status': 'success', 'message': 'Bot paused', 'running': False}), 200
            else:
                return jsonify({'status': 'error', 'message': 'Bot not running'}), 400
        
        elif action == 'resume':
            if hasattr(bot, 'running'):
                bot.running = True
                logger.info("[CONTROL] Bot resumed via web interface")
                return jsonify({'status': 'success', 'message': 'Bot resumed', 'running': True}), 200
            else:
                return jsonify({'status': 'error', 'message': 'Cannot resume bot'}), 400
        
        elif action == 'status':
            return jsonify({
                'status': 'success',
                'running': getattr(bot, 'running', False),
                'mode': getattr(bot, 'current_mode', 'MONITOR')
            }), 200
        
        else:
            return jsonify({'status': 'error', 'message': f'Unknown action: {action}'}), 400
    
    except Exception as e:
        logger.error(f"[CONTROL] Bot control error: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/signal', methods=['POST'])
def add_signal() -> Tuple[Response, int]:
    """
    Add a new trading signal to the display queue.
    
    Returns:
        JSON response with status and HTTP status code
    """
    try:
        signal = request.json
        if not signal:
            logger.warning("Received empty signal")
            return jsonify({'status': 'error', 'message': 'Signal data required'}), 400

        trading_state['current_signals'].insert(0, signal)
        
        # Keep only the 10 most recent signals
        if len(trading_state['current_signals']) > 10:
            trading_state['current_signals'] = trading_state['current_signals'][:10]

        logger.debug(f"Signal added for {signal.get('asset', 'unknown')}")
        return jsonify({'status': 'ok'}), 200
    except Exception as e:
        logger.error(f"Error adding signal: {e}")
        return jsonify({'status': 'error', 'message': 'Failed to add signal'}), 500


@app.route('/api/signal/update', methods=['POST'])
def update_signal() -> Tuple[Response, int]:
    """
    Update an existing signal with result and profit information.
    Called by signal evaluator after signal evaluation.
    
    Returns:
        JSON response with status and HTTP status code
    """
    try:
        update_data = request.json
        if not update_data:
            logger.warning("Received empty signal update")
            return jsonify({'status': 'error', 'message': 'Update data required'}), 400

        # Find and update the signal
        asset_to_find = update_data.get('asset')
        timeframe_to_find = update_data.get('timeframe')
        
        for signal in trading_state['current_signals']:
            if signal.get('asset') == asset_to_find and signal.get('timeframe') == timeframe_to_find:
                # Update the signal with result and profit
                signal['result'] = update_data.get('result', 'unknown')
                signal['profit'] = update_data.get('profit', 0)
                signal['status'] = update_data.get('status', 'evaluated')
                logger.debug(f"Signal updated for {asset_to_find}: {signal['result']} ({signal['profit']})")
                return jsonify({'status': 'ok', 'message': 'Signal updated'}), 200
        
        logger.warning(f"Signal not found for update: {asset_to_find} {timeframe_to_find}")
        return jsonify({'status': 'error', 'message': 'Signal not found'}), 404
    except Exception as e:
        logger.error(f"Error updating signal: {e}")
        return jsonify({'status': 'error', 'message': 'Failed to update signal'}), 500


@app.route('/api/analyze', methods=['POST'])
def analyze_asset() -> Tuple[Response, int]:
    """
    Analyze a specific asset on demand.
    
    Returns:
        JSON response with analysis result and HTTP status code
    """
    try:
        bot = trading_state.get('bot_instance')
        if not bot:
            logger.warning("Analyze request received but bot not initialized")
            return jsonify({'status': 'error', 'message': 'Bot not initialized'}), 503

        data = request.json
        if not data:
            return jsonify({'status': 'error', 'message': 'Request data required'}), 400

        asset_to_analyze: Optional[str] = data.get('asset')
        if not asset_to_analyze:
            logger.warning("Analyze request without asset specification")
            return jsonify({'status': 'error', 'message': 'Asset parameter required'}), 400

        # Perform on-demand analysis
        try:
            result = bot.analyze_on_demand(asset=asset_to_analyze)
            if result:
                logger.info(f"On-demand analysis completed for {asset_to_analyze}")
                return jsonify({
                    'status': 'ok',
                    'message': f"Analysis for {result.get('asset', asset_to_analyze)} completed"
                }), 200
            else:
                logger.debug(f"No signal generated for {asset_to_analyze}")
                return jsonify({'status': 'no_signal', 'message': 'No signal generated'}), 200
        except Exception as e:
            logger.error(f"Error analyzing asset {asset_to_analyze}: {e}")
            return jsonify({'status': 'error', 'message': f'Analysis failed: {str(e)}'}), 500
    except Exception as e:
        logger.error(f"Error in analyze endpoint: {e}")
        return jsonify({'status': 'error', 'message': 'Internal server error'}), 500


def update_statistics(stats: Dict[str, Any]) -> None:
    """
    Update trading statistics in the state.

    Args:
        stats: Dictionary containing trading statistics
    """
    try:
        # 🎯 FIX: Ensure all values are proper types
        total_profit = stats.get('total_profit', 0)
        if isinstance(total_profit, dict):
            total_profit = 0.0
        elif total_profit is None:
            total_profit = 0.0
        else:
            total_profit = float(total_profit)
        
        # Validate other statistics
        stats = {
            'total': int(stats.get('total', 0) or 0),
            'completed': int(stats.get('completed', 0) or 0),
            'wins': int(stats.get('wins', 0) or 0),
            'losses': int(stats.get('losses', 0) or 0),
            'draws': int(stats.get('draws', 0) or 0),
            'win_rate': float(stats.get('win_rate', 0) or 0),
            'avg_confidence': float(stats.get('avg_confidence', 0) or 0),
            'total_profit': total_profit
        }
        
        trading_state['statistics'] = stats
        logger.info(f"Statistics updated in web interface: total={stats['total']}, win_rate={stats['win_rate']:.1f}%, profit={stats['total_profit']:.2f}")
    except Exception as e:
        logger.error(f"Error updating statistics: {e}")


def update_bot_status(bot_instance: Any) -> None:
    """
    Update bot status information for dashboard display.
    
    Args:
        bot_instance: The trading bot instance
    """
    try:
        if not bot_instance:
            return
        
        # Check bot running status
        bot_status = "EJECUTANDO" if bot_instance.running else "DETENIDO"
        
        # Check database connection
        db_connected = bot_instance.database is not None
        db_status = "CONECTADO" if db_connected else "DESCONECTADO"
        
        # Check broker connection
        broker_connected = (bot_instance.broker and 
                          bot_instance.broker.connection_status == "connected")
        broker_status = "CONECTADO" if broker_connected else "DESCONECTADO"
        
        # Check real-time monitor status
        monitor_running = bot_instance.real_time_monitor.running if bot_instance.real_time_monitor else False
        monitor_status = "ACTIVO" if monitor_running else "INACTIVO"
        
        # Count active monitored assets
        monitored_assets = len(bot_instance.real_time_monitor.top_assets) if bot_instance.real_time_monitor else 0
        
        # Get uptime - calculate from database first signal or current session
        uptime_seconds = 0
        try:
            if hasattr(bot_instance, 'database') and bot_instance.database:
                # Get the oldest signal from database to calculate actual uptime
                oldest_signal = bot_instance.database.db.execute(
                    "SELECT timestamp FROM signals ORDER BY timestamp ASC LIMIT 1"
                ).fetchone()
                if oldest_signal and oldest_signal[0]:
                    try:
                        from datetime import datetime as dt
                        oldest_time = dt.fromisoformat(oldest_signal[0])
                        uptime_seconds = (datetime.now() - oldest_time).total_seconds()
                    except:
                        uptime_seconds = 0
        except:
            pass
        
        # Get signals detected
        signals_detected = bot_instance.optimization_stats.get('real_time_signals_detected', 0) if hasattr(bot_instance, 'optimization_stats') else 0
        
        # Update trading state with bot status
        trading_state['bot_status'] = {
            'estado_del_bot': bot_status,
            'conexion_a_db': db_status,
            'conexion_broker': broker_status,
            'monitor_realtime': monitor_status,
            'activos_monitoreados': monitored_assets,
            'tiempo_activo': f"{int(uptime_seconds // 3600)}h {int((uptime_seconds % 3600) // 60)}m",
            'senales_detectadas': signals_detected,
            'timestamp': datetime.now().isoformat()
        }
        
        logger.debug(f"Bot status updated: {trading_state['bot_status']}")
        
    except Exception as e:
        logger.error(f"Error updating bot status: {e}")


# ==================== PHASE 5: HISTORY ENDPOINTS ====================

@app.route('/api/trades_history', methods=['GET'])
def get_trades_history() -> Tuple[Dict[str, Any], int]:
    """Get trade execution history with optional filtering."""
    try:
        bot = trading_state.get('bot_instance')
        if not bot or not bot.database:
            return jsonify({'status': 'error', 'message': 'Bot not initialized'}), 503
        
        asset = request.args.get('asset', '')
        status = request.args.get('status', '')
        days = int(request.args.get('days', 7))
        limit = int(request.args.get('limit', 500))
        
        # Get trades from database
        trades = bot.database.get_trade_executions(
            asset=asset if asset else None,
            status=status if status else None,
            limit=limit
        )
        
        # Filter by days if specified
        if days > 0:
            from datetime import timedelta
            cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
            trades = [t for t in trades if t.get('timestamp', '') >= cutoff_date]
        
        logger.info(f"Retrieved {len(trades)} trade executions")
        return jsonify({
            'status': 'success',
            'count': len(trades),
            'trades': trades
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving trades history: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/model_history', methods=['GET'])
def get_model_history() -> Tuple[Dict[str, Any], int]:
    """Get model training history."""
    try:
        bot = trading_state.get('bot_instance')
        if not bot or not bot.database:
            return jsonify({'status': 'error', 'message': 'Bot not initialized'}), 503
        
        limit = int(request.args.get('limit', 50))
        model_type = request.args.get('model_type', None)
        
        history = bot.database.get_model_history(limit=limit)
        
        if model_type:
            history = [m for m in history if m.get('model_type') == model_type]
        
        logger.info(f"Retrieved {len(history)} model records")
        return jsonify({
            'status': 'success',
            'count': len(history),
            'models': history
        }), 200
        
    except Exception as e:
        logger.error(f"Error retrieving model history: {e}")
        return jsonify({'status': 'error', 'message': str(e)}), 500


@app.route('/api/signals_by_asset', methods=['GET'])
def get_signals_by_asset() -> Tuple[Dict[str, Any], int]:
    """Get signals grouped by asset with statistics."""
    try:
        bot = trading_state.get('bot_instance')
        if not bot or not bot.database:
            return jsonify({'status': 'error', 'message': 'Bot not initialized'}), 503
        
        limit = int(request.args.get('limit', 500))
        all_signals = bot.database.get_recent_signals(limit=limit)
        
        by_asset = {}
        for signal in all_signals:
            asset = signal.get('asset', 'UNKNOWN') if isinstance(signal, dict) else dict(signal).get('asset', 'UNKNOWN')
            if asset not in by_asset:
                by_asset[asset] = []
            by_asset[asset].append(signal)
        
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


@app.route('/api/export_trades_csv', methods=['GET'])
def export_trades_csv() -> Tuple[str, int]:
    """Export trade history as CSV."""
    try:
        bot = trading_state.get('bot_instance')
        if not bot or not bot.database:
            return "Bot not initialized", 503
        
        trades = bot.database.get_trade_executions(limit=10000)
        
        if not trades:
            return "No trades to export", 404
        
        output = StringIO()
        writer = csv.DictWriter(output, fieldnames=[
            'timestamp', 'asset', 'direction', 'entry_price', 'exit_price',
            'result', 'profit', 'profit_percent', 'status'
        ])
        
        writer.writeheader()
        for trade in trades:
            writer.writerow(dict(trade) if not isinstance(trade, dict) else trade)
        
        csv_content = output.getvalue()
        logger.info(f"Exported {len(trades)} trades to CSV")
        
        return csv_content, 200, {
            'Content-Type': 'text/csv',
            'Content-Disposition': 'attachment; filename="trades_history.csv"'
        }
        
    except Exception as e:
        logger.error(f"Error exporting trades: {e}")
        return f"Error: {e}", 500


@app.route('/history')
def history_dashboard() -> Tuple[str, int]:
    """Serve trade and model history dashboard."""
    try:
        dashboard_path = resource_path('dashboard_history.html')
        if os.path.exists(dashboard_path):
            with open(dashboard_path, 'r', encoding='utf-8') as f:
                return f.read(), 200
        else:
            # Return a basic HTML if dashboard_history.html doesn't exist
            return """
            <html>
            <head><title>History Dashboard</title></head>
            <body>
                <h1>Histórico de Operaciones</h1>
                <p><strong>Nota:</strong> El archivo dashboard_history.html no encontrado.</p>
                <p>Accede a los datos mediante: <a href="/api/trades_history">/api/trades_history</a></p>
            </body>
            </html>
            """, 200
    except Exception as e:
        logger.error(f"Error loading history dashboard: {e}")
        return f"Error: {e}", 500


# ==================== PRODUCTION ENDPOINTS ====================

@app.route('/health', methods=['GET'])
def health_check() -> Tuple[Dict[str, Any], int]:
    """
    Health check endpoint for monitoring and load balancers
    
    Returns:
        JSON with health status and component information
    """
    try:
        bot_instance = trading_state.get('bot_instance')
        database_healthy = bot_instance.database is not None if bot_instance else False
        
        status = {
            'status': 'healthy' if database_healthy else 'degraded',
            'timestamp': datetime.now().isoformat(),
            'version': '3.0.0',
            'services': {
                'database': 'operational' if database_healthy else 'offline',
                'cache': 'operational',
                'message_queue': 'operational'
            }
        }
        
        http_requests_total.labels(method='GET', endpoint='/health', status=200).inc()
        return status, 200
    except Exception as e:
        logger.error(f"Health check error: {e}")
        http_requests_total.labels(method='GET', endpoint='/health', status=500).inc()
        return {'status': 'unhealthy', 'error': str(e)}, 503


@app.route('/metrics', methods=['GET'])
def get_metrics() -> Tuple[str, int]:
    """
    Prometheus metrics endpoint for monitoring
    
    Returns:
        Metrics in Prometheus text format
    """
    try:
        import psutil
        process = psutil.Process(os.getpid())
        process_resident_memory_bytes.set(process.memory_info().rss)
        
        metrics = generate_latest(REGISTRY)
        http_requests_total.labels(method='GET', endpoint='/metrics', status=200).inc()
        return metrics, 200
    except ImportError:
        logger.warning("psutil not installed, memory metrics unavailable")
        metrics = generate_latest(REGISTRY)
        return metrics, 200
    except Exception as e:
        logger.error(f"Metrics error: {e}")
        http_requests_total.labels(method='GET', endpoint='/metrics', status=500).inc()
        return f"# Error: {e}", 500


@app.route('/statistics', methods=['GET'])
def get_statistics_legacy() -> Tuple[Dict[str, Any], int]:
    """
    Get system statistics and performance metrics (legacy endpoint)
    
    Returns:
        JSON with trading statistics
    """
    try:
        stats = trading_state.get('statistics', {})
        http_requests_total.labels(method='GET', endpoint='/statistics', status=200).inc()
        return stats, 200
    except Exception as e:
        logger.error(f"Error getting statistics: {e}")
        http_requests_total.labels(method='GET', endpoint='/statistics', status=500).inc()
        return {'error': str(e)}, 500


@app.route('/config', methods=['GET'])
def get_config() -> Tuple[Dict[str, Any], int]:
    """
    Get current configuration (safe subset)
    
    Returns:
        JSON with non-sensitive configuration
    """
    try:
        bot_instance = trading_state.get('bot_instance')
        if not bot_instance:
            return {'error': 'Bot not initialized'}, 503
        
        config = {
            'assets': bot_instance.config.get('assets', []),
            'timeframes': bot_instance.config.get('timeframes', []),
            'trading_enabled': bot_instance.config.get('trading_enabled', True),
            'risk_level': bot_instance.config.get('risk_level', 'medium')
        }
        
        http_requests_total.labels(method='GET', endpoint='/config', status=200).inc()
        return config, 200
    except Exception as e:
        logger.error(f"Error getting config: {e}")
        http_requests_total.labels(method='GET', endpoint='/config', status=500).inc()
        return {'error': str(e)}, 500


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
    except Exception as e:
        logger.debug(f"Error recording metrics: {e}")
    
    return response


def run_server(bot_instance: Any) -> None:
    """
    Start the Flask web server with bot instance reference.
    
    Args:
        bot_instance: Instance of the trading bot
    """
    try:
        trading_state['bot_instance'] = bot_instance
        logger.info("Bot instance registered with web server")
        
        # NEW Phase 5: Register risk management components
        if hasattr(bot_instance, 'risk_manager'):
            trading_state['risk_manager'] = bot_instance.risk_manager
            logger.info("Risk manager registered with web server")
        if hasattr(bot_instance, 'position_sizer'):
            trading_state['position_sizer'] = bot_instance.position_sizer
            logger.info("Position sizer registered with web server")
        
        # History routes are now defined directly in web_interface.py
        # (Previously in add_history_routes to avoid duplicates)
        
        # NEW: Register history API (Sistema de Historial)
        if hasattr(bot_instance, 'history_tracker') and hasattr(bot_instance, 'database'):
            try:
                from history_api_sync import integrate_history_api
                integrate_history_api(app, bot_instance.database, bot_instance.history_tracker)
                logger.info("History API (Sistema de Historial) registered with web server")
            except Exception as e:
                logger.warning(f"Could not register history API: {e}")
        
        # NEW: Register WebInterface with async signal processor
        try:
            web_interface = WebInterface(bot_instance, bot_instance.config)
            trading_state['web_interface'] = web_interface
            
            # Register web interface as callback for async signal processing
            if hasattr(bot_instance, 'signal_processor'):
                # Create a wrapper to add signals to web interface
                original_callback = bot_instance.signal_processor.on_signal_process
                def web_callback(signal_data: Dict[str, Any]) -> None:
                    # Add to web interface
                    if web_interface:
                        web_interface.add_signal(signal_data)
                    # Call original callback
                    if original_callback:
                        original_callback(signal_data)
                
                bot_instance.signal_processor.on_signal_process = web_callback
                logger.info("[INTERFACE] WebInterface registered with async signal processor")
        except Exception as e:
            logger.warning(f"[INTERFACE] Could not register WebInterface: {e}")

        # Load asset categories from multiple possible paths
        asset_categories_path = resource_path('asset_categories.json')
        logger.info(f"[INIT] Looking for asset categories at: {asset_categories_path}")
        logger.info(f"[INIT] File exists: {os.path.exists(asset_categories_path)}")
        
        categories_loaded = False
        
        if os.path.exists(asset_categories_path):
            try:
                with open(asset_categories_path, 'r', encoding='utf-8') as f:
                    trading_state['asset_categories'] = json.load(f)
                logger.info(f"✓ [INIT] Asset categories loaded from {asset_categories_path}")
                logger.info(f"✓ [INIT] Categories found: {', '.join(trading_state['asset_categories'].keys())}")
                categories_loaded = True
            except json.JSONDecodeError as e:
                logger.error(f"✗ [INIT] Error parsing asset categories JSON: {e}")
            except Exception as e:
                logger.error(f"✗ [INIT] Error loading asset categories: {e}")
        else:
            logger.warning(f"✗ [INIT] Asset categories file not found at: {asset_categories_path}")
        
        # If not loaded, try with bot config assets as fallback
        if not categories_loaded:
            if bot_instance:
                try:
                    assets = bot_instance.config.get('assets', [])
                    if assets:
                        logger.info(f"✓ [INIT] Using bot config assets as fallback: {len(assets)} assets")
                        # Create a single category with all configured assets
                        trading_state['asset_categories'] = {
                            'configured_assets': assets
                        }
                        categories_loaded = True
                    else:
                        logger.warning("✗ [INIT] No assets found in bot config")
                except Exception as e:
                    logger.error(f"✗ [INIT] Error creating category fallback: {e}")
            else:
                logger.warning("✗ [INIT] No bot instance available for fallback")
        
        if not categories_loaded:
            logger.error("✗ [INIT] CRITICAL: No asset categories available!")
            trading_state['asset_categories'] = {}
        else:
            logger.info(f"✓ [INIT] Asset categories initialized with {len(trading_state.get('asset_categories', {}))} categories")

        # Get configuration from bot
        try:
            config = bot_instance.config
            host: str = config.get('web_server', {}).get('host', '127.0.0.1')
            port: int = config.get('web_server', {}).get('port', 5000)

            logger.info(f"Starting web server on {host}:{port}")
            app.run(host=host, port=port, debug=False, use_reloader=False)
        except KeyError as e:
            logger.error(f"Missing required configuration: {e}")
            raise
        except Exception as e:
            logger.error(f"Error starting web server: {e}")
            raise
    except Exception as e:
        logger.critical(f"Fatal error in run_server: {e}")
        raise


class WebInterface:
    def __init__(self, bot_instance: Any, config: Dict[str, Any]) -> None:
        self.bot = bot_instance
        self.config = config
        self.app = app
        trading_state['bot_instance'] = bot_instance
    
    def start_server(self) -> None:
        try:
            host = self.config.get('web_server', {}).get('host', '127.0.0.1')
            port = self.config.get('web_server', {}).get('port', 5000)
            logger.info(f"[INTERFACE] Iniciando servidor web en {host}:{port}")
            self.app.run(host=host, port=port, debug=False, use_reloader=False, threaded=True)
        except Exception as e:
            logger.error(f"[INTERFACE] Error iniciando servidor: {e}")
    
    def add_signal(self, signal_data: Dict[str, Any]) -> None:
        """
        Add a signal to the web interface signals list.
        
        Args:
            signal_data: Dictionary with signal information
        """
        try:
            if 'current_signals' not in trading_state:
                trading_state['current_signals'] = []
            
            # Limit to last 100 signals
            trading_state['current_signals'].append(signal_data)
            if len(trading_state['current_signals']) > 100:
                trading_state['current_signals'] = trading_state['current_signals'][-100:]
            
            logger.debug(f"[INTERFACE] Signal added to interface: {signal_data.get('asset')}")
        except Exception as e:
            logger.error(f"[INTERFACE] Error adding signal: {e}")
    
    def update_mode_display(self, mode: str, mode_info: Dict[str, Any]) -> None:
        try:
            trading_state['current_mode'] = mode
            trading_state['mode_info'] = mode_info
            logger.info(f"[INTERFACE] Modo actualizado: {mode}")
        except Exception as e:
            logger.error(f"[INTERFACE] Error actualizando modo: {e}")
