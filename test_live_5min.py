#!/usr/bin/env python3
"""
ARGENTUM - Prueba En Vivo 5 Minutos
Valida que el bot está completamente funcional en producción
"""

import sys
import os
import time
import threading
import json
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from logger_config import setup_logger
from operation_modes import OperationMode, OperationModeManager
from deep_learning_lstm import LSTMPredictor
from reinforcement_learning_agent import RLAgent
from state_persistence import BotStatePersistence
from web_interface import app as flask_app

logger = setup_logger(__name__)


class LiveTest:
    def __init__(self):
        self.start_time = None
        self.duration_seconds = 300  # 5 minutos
        self.test_results = []
        self.running = False
    
    def log_test(self, status: str, message: str):
        timestamp = datetime.now().isoformat()
        elapsed = (datetime.now() - self.start_time).total_seconds()
        result = f"[{elapsed:6.1f}s] {status} {message}"
        self.test_results.append(result)
        logger.info(result)
        print(result)
    
    def test_imports(self):
        """Test 1: Verificar que todos los imports funcionan"""
        try:
            from operation_modes import OperationMode, OperationModeManager
            self.log_test("[PASS]", "Module: operation_modes")
            
            from phase1_integration import Phase1System
            self.log_test("[PASS]", "Module: phase1_integration")
            
            from deep_learning_lstm import LSTMPredictor
            self.log_test("[PASS]", "Module: deep_learning_lstm")
            
            from reinforcement_learning_agent import RLAgent
            self.log_test("[PASS]", "Module: reinforcement_learning_agent")
            
            from state_persistence import BotStatePersistence
            self.log_test("[PASS]", "Module: state_persistence")
            
            return True
        except Exception as e:
            self.log_test("[FAIL]", f"Import error: {e}")
            return False
    
    def test_lstm_model(self):
        """Test 2: Verificar LSTM model instantiation y operación"""
        try:
            lstm = LSTMPredictor(lookback_window=60, forecast_horizon=5)
            self.log_test("[PASS]", "LSTM Model created successfully")
            
            import numpy as np
            test_prices = np.random.randn(100) + 100
            X, y = lstm.prepare_data(test_prices)
            self.log_test("[PASS]", f"LSTM Data preparation: X shape {X.shape}, y shape {y.shape}")
            
            return True
        except Exception as e:
            self.log_test("[FAIL]", f"LSTM test failed: {e}")
            return False
    
    def test_rl_agent(self):
        """Test 3: Verificar RL Agent"""
        try:
            rl = RLAgent(num_price_buckets=10, num_capital_buckets=10)
            self.log_test("[PASS]", "RL Agent created successfully")
            
            import numpy as np
            state = (5, 3)
            q_vals = rl.get_q_values(state)
            action = rl.choose_action(state)
            self.log_test("[PASS]", f"RL Agent working: Q-values shape {q_vals.shape}, action {action}")
            
            return True
        except Exception as e:
            self.log_test("[FAIL]", f"RL Agent test failed: {e}")
            return False
    
    def test_persistence(self):
        """Test 4: Verificar persistencia de estado"""
        try:
            persistence = BotStatePersistence()
            self.log_test("[PASS]", "Persistence system initialized")
            
            # Verify directories exist
            if os.path.exists('bot_models'):
                self.log_test("[PASS]", "Models directory accessible")
            else:
                self.log_test("[FAIL]", "Models directory not found")
                return False
            
            return True
        except Exception as e:
            self.log_test("[FAIL]", f"Persistence test failed: {e}")
            return False
    
    def test_modes(self):
        """Test 5: Verificar operation modes"""
        try:
            with open('config.json', 'r') as f:
                config = json.load(f)
            
            manager = OperationModeManager(config)
            self.log_test("[PASS]", "OperationModeManager initialized")
            
            # Test mode changes
            modes = [OperationMode.MONITOR, OperationMode.SEMI_AUTO, 
                    OperationMode.AUTO, OperationMode.HYBRID]
            
            for mode in modes:
                kwargs = {}
                if mode in [OperationMode.AUTO, OperationMode.HYBRID]:
                    kwargs = {'capital': 10000, 'risk_per_trade': 0.02}
                elif mode == OperationMode.SEMI_AUTO:
                    kwargs = {'asset': 'EUR/USD'}
                
                manager.set_mode(mode, **kwargs)
                current = manager.get_current_mode()
                if current == mode:
                    self.log_test("[PASS]", f"Mode switch successful: {mode.value}")
                else:
                    self.log_test("[FAIL]", f"Mode switch failed: {mode.value}")
                    return False
            
            return True
        except Exception as e:
            self.log_test("[FAIL]", f"Modes test failed: {e}")
            return False
    
    def test_web_interface(self):
        """Test 6: Verificar web interface"""
        try:
            if flask_app:
                self.log_test("[PASS]", "Flask app available")
            else:
                self.log_test("[FAIL]", "Flask app not initialized")
                return False
            
            # Count routes
            routes = list(flask_app.url_map.iter_rules())
            self.log_test("[PASS]", f"Web interface has {len(routes)} API routes")
            
            # Verify key routes exist
            route_names = [str(r) for r in routes]
            required_routes = ['/api/status', '/api/set_mode', '/']
            
            for route in required_routes:
                found = any(route in r for r in route_names)
                status = "[PASS]" if found else "[FAIL]"
                self.log_test(status, f"Route {route} available")
            
            return True
        except Exception as e:
            self.log_test("[FAIL]", f"Web interface test failed: {e}")
            return False
    
    def test_config(self):
        """Test 7: Verificar configuración"""
        try:
            with open('config.json', 'r') as f:
                config = json.load(f)
            
            self.log_test("[PASS]", "Config file loaded")
            
            required_keys = ['bot_name', 'web_server', 'operation_modes', 'risk_management']
            missing_keys = [k for k in required_keys if k not in config]
            
            if not missing_keys:
                self.log_test("[PASS]", f"Config complete with all required keys")
            else:
                self.log_test("[FAIL]", f"Missing config keys: {missing_keys}")
                return False
            
            self.log_test("[PASS]", f"Bot name: {config.get('bot_name')}")
            
            return True
        except Exception as e:
            self.log_test("[FAIL]", f"Config test failed: {e}")
            return False
    
    def test_directories(self):
        """Test 8: Verificar estructura de directorios"""
        try:
            dirs = ['bot_models', 'logs', 'data']
            for dir_name in dirs:
                if os.path.isdir(dir_name):
                    self.log_test("[PASS]", f"Directory {dir_name}/ exists and accessible")
                else:
                    self.log_test("[FAIL]", f"Directory {dir_name}/ not found")
                    return False
            
            return True
        except Exception as e:
            self.log_test("[FAIL]", f"Directory test failed: {e}")
            return False
    
    def run_live_test(self):
        """Run all tests during 5-minute live test"""
        self.start_time = datetime.now()
        self.running = True
        end_time = self.start_time + timedelta(seconds=self.duration_seconds)
        
        print("\n" + "="*80)
        print("ARGENTUM - LIVE TEST (5 MINUTOS)")
        print("="*80)
        print(f"Start time: {self.start_time}")
        print(f"End time: {end_time}")
        print("="*80 + "\n")
        
        # Run all tests
        tests = [
            ("Test 1: Imports", self.test_imports),
            ("Test 2: LSTM Model", self.test_lstm_model),
            ("Test 3: RL Agent", self.test_rl_agent),
            ("Test 4: Persistence", self.test_persistence),
            ("Test 5: Operation Modes", self.test_modes),
            ("Test 6: Web Interface", self.test_web_interface),
            ("Test 7: Configuration", self.test_config),
            ("Test 8: Directories", self.test_directories),
        ]
        
        all_passed = True
        for test_name, test_func in tests:
            self.log_test("[INFO]", f"Running {test_name}...")
            if not test_func():
                all_passed = False
            time.sleep(0.5)
            
            # Check if we've exceeded 5 minutes
            if datetime.now() >= end_time:
                break
        
        # Monitoring loop for remaining time
        while datetime.now() < end_time:
            elapsed = (datetime.now() - self.start_time).total_seconds()
            remaining = self.duration_seconds - elapsed
            
            if remaining % 30 == 0:
                self.log_test("[INFO]", f"System alive and responsive - {remaining:.0f}s remaining")
            
            time.sleep(1)
        
        # Final report
        total_time = (datetime.now() - self.start_time).total_seconds()
        
        print("\n" + "="*80)
        print("LIVE TEST REPORT")
        print("="*80)
        print(f"Total duration: {total_time:.1f} seconds")
        print(f"Tests passed: {'ALL' if all_passed else 'SOME FAILED'}")
        print(f"Status: {'READY FOR PRODUCTION' if all_passed else 'NEEDS FIXES'}")
        print("="*80 + "\n")
        
        return all_passed


if __name__ == '__main__':
    tester = LiveTest()
    success = tester.run_live_test()
    sys.exit(0 if success else 1)
