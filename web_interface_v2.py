"""
Web Interface v2 - Dashboard Profesional y Minimalista
Basado en estética watmud.readdy.co con tema oscuro y enfoque en datos.
"""

from flask import Flask, render_template_string, jsonify, request
import json
from datetime import datetime
from typing import Dict, Any, Optional
import threading
import logging

logger = logging.getLogger(__name__)

# HTML Template para Dashboard v2
DASHBOARD_V2_HTML = """
<!DOCTYPE html>
<html lang="es">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Trading Bot Pro - Dashboard</title>
    <style>
        * {
            margin: 0;
            padding: 0;
            box-sizing: border-box;
        }
        
        :root {
            --bg-primary: #0f0f23;
            --bg-secondary: #1a1a3e;
            --bg-tertiary: #252550;
            --text-primary: #ffffff;
            --text-secondary: #a0a0c0;
            --accent-green: #00d084;
            --accent-red: #ff3860;
            --accent-blue: #0066ff;
            --border-color: #333366;
        }
        
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
            background-color: var(--bg-primary);
            color: var(--text-primary);
            line-height: 1.6;
            overflow-x: hidden;
        }
        
        .container {
            max-width: 1400px;
            margin: 0 auto;
            padding: 24px;
        }
        
        /* Header */
        .header {
            display: flex;
            justify-content: space-between;
            align-items: center;
            margin-bottom: 40px;
            padding-bottom: 20px;
            border-bottom: 1px solid var(--border-color);
        }
        
        .header-title {
            font-size: 32px;
            font-weight: 600;
            background: linear-gradient(135deg, var(--accent-green), var(--accent-blue));
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
        }
        
        .header-status {
            display: flex;
            gap: 20px;
            align-items: center;
        }
        
        .status-badge {
            display: flex;
            align-items: center;
            gap: 8px;
            padding: 8px 16px;
            background-color: var(--bg-secondary);
            border-radius: 6px;
            font-size: 14px;
            color: var(--text-secondary);
        }
        
        .status-indicator {
            width: 8px;
            height: 8px;
            border-radius: 50%;
            background-color: var(--accent-green);
            animation: pulse 2s infinite;
        }
        
        @keyframes pulse {
            0%, 100% { opacity: 1; }
            50% { opacity: 0.5; }
        }
        
        /* KPI Panel */
        .kpi-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 24px;
            margin-bottom: 40px;
        }
        
        .kpi-card {
            background-color: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 24px;
            transition: all 0.3s ease;
        }
        
        .kpi-card:hover {
            border-color: var(--accent-blue);
            transform: translateY(-4px);
            box-shadow: 0 8px 24px rgba(0, 102, 255, 0.1);
        }
        
        .kpi-label {
            font-size: 13px;
            color: var(--text-secondary);
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 12px;
        }
        
        .kpi-value {
            font-size: 32px;
            font-weight: 700;
            color: var(--text-primary);
            margin-bottom: 8px;
        }
        
        .kpi-change {
            font-size: 12px;
            color: var(--text-secondary);
        }
        
        .kpi-change.positive {
            color: var(--accent-green);
        }
        
        .kpi-change.negative {
            color: var(--accent-red);
        }
        
        /* Mode Selection Panel */
        .mode-panel {
            background-color: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 24px;
            margin-bottom: 40px;
        }
        
        .mode-panel-title {
            font-size: 18px;
            font-weight: 600;
            margin-bottom: 20px;
            color: var(--text-primary);
        }
        
        .mode-buttons {
            display: flex;
            gap: 16px;
            flex-wrap: wrap;
        }
        
        .mode-button {
            flex: 1;
            min-width: 160px;
            padding: 16px;
            border: 2px solid var(--border-color);
            background-color: var(--bg-tertiary);
            color: var(--text-secondary);
            border-radius: 8px;
            cursor: pointer;
            font-size: 14px;
            font-weight: 500;
            transition: all 0.3s ease;
        }
        
        .mode-button:hover {
            border-color: var(--accent-blue);
            color: var(--text-primary);
        }
        
        .mode-button.active {
            border-color: var(--accent-green);
            background-color: rgba(0, 208, 132, 0.1);
            color: var(--accent-green);
        }
        
        .mode-button.monitor { --accent: #0066ff; }
        .mode-button.semi { --accent: #ffa500; }
        .mode-button.auto { --accent: #00d084; }
        
        /* Signal Feed */
        .signals-section {
            margin-bottom: 40px;
        }
        
        .section-title {
            font-size: 20px;
            font-weight: 600;
            margin-bottom: 20px;
            color: var(--text-primary);
            padding-bottom: 12px;
            border-bottom: 2px solid var(--border-color);
        }
        
        .signals-container {
            display: flex;
            flex-direction: column;
            gap: 16px;
            max-height: 600px;
            overflow-y: auto;
        }
        
        .signal-card {
            background-color: var(--bg-secondary);
            border-left: 4px solid var(--accent-blue);
            border: 1px solid var(--border-color);
            border-radius: 8px;
            padding: 16px;
            display: grid;
            grid-template-columns: 1fr auto;
            gap: 16px;
            align-items: center;
        }
        
        .signal-card.call {
            border-left-color: var(--accent-green);
        }
        
        .signal-card.put {
            border-left-color: var(--accent-red);
        }
        
        .signal-info {
            display: flex;
            gap: 16px;
            align-items: center;
        }
        
        .signal-icon {
            width: 40px;
            height: 40px;
            border-radius: 50%;
            display: flex;
            align-items: center;
            justify-content: center;
            font-size: 20px;
            background-color: var(--bg-tertiary);
        }
        
        .signal-card.call .signal-icon {
            background-color: rgba(0, 208, 132, 0.2);
        }
        
        .signal-card.put .signal-icon {
            background-color: rgba(255, 56, 96, 0.2);
        }
        
        .signal-details {
            display: flex;
            flex-direction: column;
            gap: 6px;
        }
        
        .signal-asset {
            font-weight: 600;
            font-size: 16px;
            color: var(--text-primary);
        }
        
        .signal-meta {
            font-size: 12px;
            color: var(--text-secondary);
        }
        
        .signal-confidence {
            display: flex;
            gap: 8px;
            align-items: center;
        }
        
        .confidence-bar {
            width: 100px;
            height: 4px;
            background-color: var(--bg-tertiary);
            border-radius: 2px;
            overflow: hidden;
        }
        
        .confidence-fill {
            height: 100%;
            background: linear-gradient(90deg, var(--accent-green), var(--accent-blue));
            border-radius: 2px;
        }
        
        /* Charts Grid */
        .charts-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 24px;
            margin-bottom: 40px;
        }
        
        .chart-card {
            background-color: var(--bg-secondary);
            border: 1px solid var(--border-color);
            border-radius: 12px;
            padding: 24px;
        }
        
        .chart-title {
            font-size: 14px;
            font-weight: 600;
            color: var(--text-secondary);
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 20px;
        }
        
        .chart-placeholder {
            width: 100%;
            height: 300px;
            background: linear-gradient(135deg, var(--bg-tertiary), var(--bg-primary));
            border-radius: 8px;
            display: flex;
            align-items: center;
            justify-content: center;
            color: var(--text-secondary);
            font-size: 14px;
        }
        
        /* Footer */
        .footer {
            padding-top: 20px;
            border-top: 1px solid var(--border-color);
            text-align: center;
            color: var(--text-secondary);
            font-size: 12px;
        }
        
        /* Scrollbar styling */
        ::-webkit-scrollbar {
            width: 8px;
        }
        
        ::-webkit-scrollbar-track {
            background-color: var(--bg-secondary);
        }
        
        ::-webkit-scrollbar-thumb {
            background-color: var(--border-color);
            border-radius: 4px;
        }
        
        ::-webkit-scrollbar-thumb:hover {
            background-color: var(--accent-blue);
        }
        
        /* Responsive */
        @media (max-width: 768px) {
            .container {
                padding: 16px;
            }
            
            .header {
                flex-direction: column;
                gap: 16px;
                text-align: center;
            }
            
            .kpi-grid {
                grid-template-columns: 1fr;
            }
            
            .charts-grid {
                grid-template-columns: 1fr;
            }
        }
    </style>
</head>
<body>
    <div class="container">
        <!-- Header -->
        <div class="header">
            <h1 class="header-title">Trading Bot Pro</h1>
            <div class="header-status">
                <div class="status-badge">
                    <div class="status-indicator"></div>
                    <span id="bot-status">MONITOR MODE</span>
                </div>
            </div>
        </div>
        
        <!-- KPI Panel -->
        <div class="kpi-grid">
            <div class="kpi-card">
                <div class="kpi-label">Balance</div>
                <div class="kpi-value" id="balance">$1,234.56</div>
                <div class="kpi-change positive">↑ +12.5%</div>
            </div>
            
            <div class="kpi-card">
                <div class="kpi-label">P/L Hoy</div>
                <div class="kpi-value" id="pnl">+$123.45</div>
                <div class="kpi-change positive">↑ +5.2%</div>
            </div>
            
            <div class="kpi-card">
                <div class="kpi-label">Win Rate</div>
                <div class="kpi-value" id="winrate">68%</div>
                <div class="kpi-change positive">↑ +2.1%</div>
            </div>
            
            <div class="kpi-card">
                <div class="kpi-label">Trades</div>
                <div class="kpi-value" id="trades">127</div>
                <div class="kpi-change">3 hoy</div>
            </div>
        </div>
        
        <!-- Mode Selection Panel -->
        <div class="mode-panel">
            <div class="mode-panel-title">🎛️ Modo de Operación</div>
            <div class="mode-buttons">
                <button class="mode-button monitor active" onclick="changeMode('monitor')">
                    📊 MONITOR<br><small>Señales sin ejecutar</small>
                </button>
                <button class="mode-button semi" onclick="changeMode('semi_auto')">
                    ⚙️ SEMIAUTOMÁTICO<br><small>Análisis en demanda</small>
                </button>
                <button class="mode-button auto" onclick="changeMode('auto')">
                    🤖 AUTOMÁTICO<br><small>Ejecución 100% autónoma</small>
                </button>
            </div>
        </div>
        
        <!-- Signals Feed -->
        <div class="signals-section">
            <div class="section-title">📡 Feed de Señales</div>
            <div class="signals-container" id="signals-container">
                <div class="signal-card call">
                    <div class="signal-info">
                        <div class="signal-icon">📈</div>
                        <div class="signal-details">
                            <div class="signal-asset">EUR/USD</div>
                            <div class="signal-meta">5 minutos • Hace 2 min</div>
                            <div class="signal-confidence">
                                <div class="confidence-bar">
                                    <div class="confidence-fill" style="width: 85%"></div>
                                </div>
                                <span>85%</span>
                            </div>
                        </div>
                    </div>
                    <div style="color: var(--accent-green); font-weight: 600; font-size: 18px;">CALL</div>
                </div>
                
                <div class="signal-card put">
                    <div class="signal-info">
                        <div class="signal-icon">📉</div>
                        <div class="signal-details">
                            <div class="signal-asset">GBP/USD</div>
                            <div class="signal-meta">5 minutos • Hace 5 min</div>
                            <div class="signal-confidence">
                                <div class="confidence-bar">
                                    <div class="confidence-fill" style="width: 72%"></div>
                                </div>
                                <span>72%</span>
                            </div>
                        </div>
                    </div>
                    <div style="color: var(--accent-red); font-weight: 600; font-size: 18px;">PUT</div>
                </div>
            </div>
        </div>
        
        <!-- Charts Grid -->
        <div class="charts-grid">
            <div class="chart-card">
                <div class="chart-title">📈 Rendimiento</div>
                <div class="chart-placeholder">Gráfico de línea (P/L histórico)</div>
            </div>
            
            <div class="chart-card">
                <div class="chart-title">🎯 Distribución de Trades</div>
                <div class="chart-placeholder">Gráfico de pastel (Wins/Losses)</div>
            </div>
        </div>
        
        <!-- Footer -->
        <div class="footer">
            <p>Trading Bot Pro v2.0 • Actualización en tiempo real • © 2025</p>
        </div>
    </div>
    
    <script>
        // Función para cambiar modo
        function changeMode(mode) {
            const buttons = document.querySelectorAll('.mode-button');
            buttons.forEach(btn => btn.classList.remove('active'));
            event.target.closest('.mode-button').classList.add('active');
            
            const statusMap = {
                'monitor': 'MONITOR MODE',
                'semi_auto': 'SEMI-AUTO MODE',
                'auto': 'AUTO MODE'
            };
            document.getElementById('bot-status').textContent = statusMap[mode];
            
            console.log(`Modo cambiado a: ${mode}`);
        }
        
        // Auto-actualización de datos
        setInterval(() => {
            // Aquí irían las llamadas AJAX para actualizar datos en tiempo real
            console.log('Actualizando datos...');
        }, 5000);
    </script>
</body>
</html>
"""


class WebInterfaceV2:
    """Interfaz web v2 con diseño profesional."""
    
    def __init__(self, host: str = 'localhost', port: int = 5000):
        """
        Inicializa la interfaz web v2.
        
        Args:
            host: Host del servidor
            port: Puerto del servidor
        """
        self.app = Flask(__name__, static_folder=None)
        self.host = host
        self.port = port
        
        # Estado compartido
        self.bot_state = {
            'mode': 'monitor',
            'status': 'running',
            'balance': 1234.56,
            'pnl': 123.45,
            'winrate': 0.68,
            'total_trades': 127,
            'signals': [],
            'kpis': {}
        }
        
        # Registrar rutas
        self._register_routes()
        
        logger.info("[WEB-V2] WebInterfaceV2 inicializado")
    
    def _register_routes(self) -> None:
        """Registra todas las rutas de la API."""
        
        @self.app.route('/')
        def index():
            return render_template_string(DASHBOARD_V2_HTML)
        
        @self.app.route('/api/status', methods=['GET'])
        def get_status():
            return jsonify(self.bot_state)
        
        @self.app.route('/api/mode', methods=['GET'])
        def get_mode():
            return jsonify({'mode': self.bot_state['mode']})
        
        @self.app.route('/api/mode', methods=['POST'])
        def set_mode():
            data = request.json
            mode = data.get('mode', 'monitor')
            
            if mode in ['monitor', 'semi_auto', 'auto']:
                self.bot_state['mode'] = mode
                return jsonify({'success': True, 'mode': mode})
            
            return jsonify({'success': False, 'error': 'Invalid mode'}), 400
        
        @self.app.route('/api/signals', methods=['GET'])
        def get_signals():
            return jsonify({'signals': self.bot_state['signals']})
        
        @self.app.route('/api/kpis', methods=['GET'])
        def get_kpis():
            return jsonify(self.bot_state['kpis'])
        
        logger.info("[WEB-V2] Rutas registradas")
    
    def update_state(self, key: str, value: Any) -> None:
        """
        Actualiza el estado del bot.
        
        Args:
            key: Clave a actualizar
            value: Nuevo valor
        """
        if key in self.bot_state:
            self.bot_state[key] = value
    
    def add_signal(self, signal: Dict[str, Any]) -> None:
        """
        Añade una señal al feed.
        
        Args:
            signal: Datos de la señal
        """
        self.bot_state['signals'].insert(0, {
            **signal,
            'timestamp': datetime.now().isoformat()
        })
        
        # Limitar a las últimas 50 señales
        if len(self.bot_state['signals']) > 50:
            self.bot_state['signals'] = self.bot_state['signals'][:50]
    
    def run(self) -> None:
        """Inicia el servidor web."""
        logger.info(f"[WEB-V2] Iniciando servidor en {self.host}:{self.port}")
        self.app.run(host=self.host, port=self.port, debug=False, use_reloader=False)
    
    def run_async(self) -> None:
        """Inicia el servidor en un thread separado."""
        thread = threading.Thread(target=self.run, daemon=True)
        thread.start()
        logger.info("[WEB-V2] Servidor iniciado en thread")


if __name__ == '__main__':
    web = WebInterfaceV2()
    web.run()
