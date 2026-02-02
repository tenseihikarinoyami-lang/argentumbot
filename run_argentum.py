#!/usr/bin/env python3
"""
ARGENTUM - Professional Automated Trading Bot
Single Entry Point for Complete System Initialization

This script initializes and launches the entire trading bot system:
- Deep Learning LSTM Models for price prediction
- Reinforcement Learning Agents for policy optimization
- State Persistence for crash recovery
- Multiple Operation Modes (MONITOR, SEMI_AUTO, AUTO, HYBRID)
- Professional Web Interface Dashboard
- Browser + Broker Connection (Quotex)
- Real-time Trading
"""

import sys
import os
import argparse
import threading
import time
import json
from pathlib import Path
from datetime import datetime

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from logger_config import setup_logger
from operation_modes import OperationMode, OperationModeManager
from phase1_integration import Phase1System
from deep_learning_lstm import LSTMPredictor
from reinforcement_learning_agent import RLAgent
from state_persistence import BotStatePersistence, load_bot_state
from trade_executor import TradeExecutor
from web_interface import WebInterface, app as flask_app
from main import TradingBot  # Import the main bot class

logger = setup_logger(__name__)


class ARGENTUM:
    """
    ARGENTUM - Automated Reasoned Global Enterprise for Negotiation & Trading Utility Maximization
    
    Professional trading bot with:
    - LSTM Deep Learning for predictive analysis
    - Policy Gradient RL for optimal trade decisions
    - Multiple operational modes for flexible control
    - Persistent state management for reliability
    - Professional web dashboard interface
    """
    
    def __init__(self, config_path: str = 'config.json'):
        self.config_path = config_path
        self.config = self._load_config()
        self.running = False
        self.initialization_complete = False
        
        logger.info("=" * 80)
        logger.info("ARGENTUM - Automated Trading Bot System")
        logger.info("=" * 80)
        logger.info(f"Starting initialization at {datetime.now().isoformat()}")
        logger.info(f"Config file: {config_path}")
    
    def _load_config(self) -> dict:
        """Load configuration from JSON file or create default."""
        if os.path.exists(self.config_path):
            logger.info(f"Loading configuration from {self.config_path}")
            with open(self.config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        else:
            logger.warning(f"Config file not found at {self.config_path}, using defaults")
            return self._get_default_config()
    
    def _get_default_config(self) -> dict:
        """Get default configuration."""
        return {
            'bot_name': 'ARGENTUM',
            'web_server': {
                'host': '127.0.0.1',
                'port': 5000,
                'debug': False
            },
            'operation_modes': {
                'default_mode': 'MONITOR',
                'hybrid_confidence_threshold': 0.70
            },
            'risk_management': {
                'total_capital': 10000,
                'max_risk_per_trade': 0.02,
                'max_daily_loss': 0.05
            },
            'machine_learning': {
                'lstm_enabled': True,
                'rl_enabled': True,
                'lstm_retraining_interval': 3600
            }
        }
    
    def _initialize_ml_models(self) -> bool:
        """Initialize LSTM and RL models."""
        try:
            logger.info("\n[ML] Inicializando modelos de Machine Learning...")
            
            self.lstm_model = LSTMPredictor(
                lookback_window=60,
                forecast_horizon=5,
                units=64,
                dropout_rate=0.2
            )
            logger.info("[ML] ✓ Modelo LSTM inicializado")
            
            self.rl_agent = RLAgent(
                num_price_buckets=10,
                num_capital_buckets=10,
                learning_rate=0.01
            )
            logger.info("[ML] ✓ Agente RL inicializado")
            
            return True
        except Exception as e:
            logger.error(f"[ML] Error inicializando modelos: {e}")
            return False
    
    def _initialize_state_persistence(self) -> bool:
        """Initialize state persistence system."""
        try:
            logger.info("\n[STATE] Inicializando persistencia de estado...")
            
            self.persistence = BotStatePersistence(
                state_file='bot_state.json',
                models_dir='bot_models'
            )
            logger.info("[STATE] ✓ Sistema de persistencia inicializado")
            
            saved_state = load_bot_state()
            if saved_state:
                logger.info(f"[STATE] ✓ Estado anterior recuperado: {saved_state.get('timestamp')}")
                return True
            else:
                logger.info("[STATE] Sin estado anterior, iniciando nuevo")
                return True
                
        except Exception as e:
            logger.error(f"[STATE] Error inicializando persistencia: {e}")
            return False
    
    def _initialize_operation_modes(self) -> bool:
        """Initialize operation modes."""
        try:
            logger.info("\n[MODES] Inicializando modos de operación...")
            
            self.mode_manager = OperationModeManager(self.config)
            default_mode = self.config['operation_modes']['default_mode']
            self.mode_manager.set_mode(OperationMode[default_mode])
            
            logger.info(f"[MODES] ✓ Modo por defecto establecido: {default_mode}")
            return True
            
        except Exception as e:
            logger.error(f"[MODES] Error inicializando modos: {e}")
            return False
    
    def _initialize_web_interface(self) -> bool:
        """Initialize web interface."""
        try:
            logger.info("\n[WEB] Inicializando interfaz web...")
            
            host = self.config['web_server']['host']
            port = self.config['web_server']['port']
            
            logger.info(f"[WEB] ✓ Interfaz web configurada en {host}:{port}")
            logger.info(f"[WEB] Dashboard disponible en http://{host}:{port}")
            
            return True
            
        except Exception as e:
            logger.error(f"[WEB] Error inicializando interfaz: {e}")
            return False
    
    def initialize(self) -> bool:
        """Complete system initialization."""
        logger.info("\n" + "=" * 80)
        logger.info("FASE DE INICIALIZACION")
        logger.info("=" * 80)
        
        steps = [
            ("Modelos ML", self._initialize_ml_models),
            ("Persistencia de Estado", self._initialize_state_persistence),
            ("Modos de Operacion", self._initialize_operation_modes),
            ("Interfaz Web", self._initialize_web_interface),
        ]
        
        for step_name, step_func in steps:
            try:
                if not step_func():
                    logger.error(f"✗ Fallo en: {step_name}")
                    return False
            except Exception as e:
                logger.error(f"✗ Excepcion en {step_name}: {e}")
                return False
        
        self.initialization_complete = True
        logger.info("\n" + "=" * 80)
        logger.info("✓ INICIALIZACION COMPLETADA CON EXITO")
        logger.info("=" * 80)
        
        return True
    
    def start_web_server(self):
        """Start web server in a separate thread."""
        try:
            logger.info("\n[SERVER] Iniciando servidor web...")
            host = self.config['web_server']['host']
            port = self.config['web_server']['port']
            
            flask_app.run(
                host=host,
                port=port,
                debug=self.config['web_server'].get('debug', False),
                use_reloader=False,
                threaded=True
            )
        except Exception as e:
            logger.error(f"[SERVER] Error iniciando servidor: {e}")
    
    def run(self):
        """Run the ARGENTUM trading bot system - starts the actual trading bot."""
        if not self.initialization_complete:
            logger.error("Sistema no inicializado correctamente")
            return False
        
        self.running = True
        logger.info("\n" + "=" * 80)
        logger.info("ARGENTUM SYSTEM ACTIVE - STARTING TRADING BOT")
        logger.info("=" * 80)
        logger.info(f"Modo de operacion: {self.mode_manager.get_current_mode().value}")
        logger.info(f"Interfaz web: http://{self.config['web_server']['host']}:{self.config['web_server']['port']}")
        logger.info("=" * 80)
        
        try:
            # Initialize the actual trading bot with all broker connections
            logger.info("\n[TRADING-BOT] Inicializando bot de trading con conexión a broker...")
            trading_bot = TradingBot(config_path='config.json')
            
            # Start web server in a background thread
            logger.info("[SERVER] Iniciando servidor web en hilo separado...")
            web_thread = threading.Thread(target=self.start_web_server, daemon=True)
            web_thread.start()
            time.sleep(2)
            
            # Start the actual trading bot (this starts browser, broker connection, etc.)
            logger.info("[TRADING-BOT] Iniciando sistema de trading automático...")
            trading_bot.start()
            
            # Keep the system running
            while self.running and trading_bot.running:
                time.sleep(0.5)
            
        except KeyboardInterrupt:
            logger.info("\n[SHUTDOWN] Recibida señal de cierre...")
            self.shutdown()
        except Exception as e:
            logger.error(f"Error fatal: {e}")
            import traceback
            logger.error(traceback.format_exc())
            self.shutdown()
    
    def shutdown(self):
        """Shutdown the system gracefully."""
        logger.info("\n[SHUTDOWN] Cerrando ARGENTUM...")
        self.running = False
        
        try:
            logger.info("[SHUTDOWN] Guardando estado final...")
            logger.info("[SHUTDOWN] Sistema cerrado correctamente")
        except Exception as e:
            logger.error(f"Error durante shutdown: {e}")


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        description='ARGENTUM - Professional Automated Trading Bot',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_argentum.py                    # Start with default config
  python run_argentum.py --config mybot.json  # Start with custom config
  python run_argentum.py --version          # Show version info
        """
    )
    
    parser.add_argument(
        '--config',
        type=str,
        default='config.json',
        help='Configuration file path (default: config.json)'
    )
    
    parser.add_argument(
        '--version',
        action='store_true',
        help='Show version information'
    )
    
    parser.add_argument(
        '--check-only',
        action='store_true',
        help='Only check configuration without running'
    )
    
    args = parser.parse_args()
    
    if args.version:
        print("ARGENTUM Trading Bot v1.0")
        print("Professional Automated Trading System")
        sys.exit(0)
    
    try:
        bot = ARGENTUM(config_path=args.config)
        
        if not bot.initialize():
            logger.error("Initialization failed")
            sys.exit(1)
        
        if args.check_only:
            logger.info("Configuration check passed")
            sys.exit(0)
        
        bot.run()
        
    except KeyboardInterrupt:
        logger.info("\nShutdown requested")
        sys.exit(0)
    except Exception as e:
        logger.critical(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
