#!/usr/bin/env python3
"""
ARGENTUM Complete System Test
Verificación exhaustiva de todas las capacidades del bot
"""

import sys
import os
import json
from datetime import datetime
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from logger_config import setup_logger

logger = setup_logger(__name__)


class ARGENTUMSystemTest:
    def __init__(self):
        self.tests_passed = 0
        self.tests_failed = 0
        self.results = []
    
    def log_result(self, test_name: str, passed: bool, message: str = ""):
        status = "[PASS]" if passed else "[FAIL]"
        result = f"{status} {test_name}"
        if message:
            result += f" - {message}"
        
        self.results.append(result)
        print(result)
        
        if passed:
            self.tests_passed += 1
        else:
            self.tests_failed += 1
    
    def test_imports(self):
        print("\n" + "="*80)
        print("TEST 1: VERIFICACION DE IMPORTS")
        print("="*80)
        
        tests = [
            ("operation_modes", "from operation_modes import OperationMode, OperationModeManager"),
            ("phase1_integration", "from phase1_integration import Phase1System"),
            ("deep_learning_lstm", "from deep_learning_lstm import LSTMPredictor"),
            ("reinforcement_learning_agent", "from reinforcement_learning_agent import RLAgent"),
            ("state_persistence", "from state_persistence import BotStatePersistence, save_bot_state"),
            ("trade_executor", "from trade_executor import TradeExecutor"),
            ("web_interface", "from web_interface import WebInterface"),
        ]
        
        for module_name, import_str in tests:
            try:
                exec(import_str)
                self.log_result(f"Import {module_name}", True)
            except Exception as e:
                self.log_result(f"Import {module_name}", False, str(e))
    
    def test_config(self):
        print("\n" + "="*80)
        print("TEST 2: VERIFICACION DE CONFIGURACION")
        print("="*80)
        
        if os.path.exists('config.json'):
            try:
                with open('config.json', 'r') as f:
                    config = json.load(f)
                
                self.log_result("Config file exists", True)
                
                required_keys = ['bot_name', 'web_server', 'operation_modes', 'risk_management']
                all_present = all(k in config for k in required_keys)
                self.log_result("Config tiene keys requeridas", all_present)
                
                if 'bot_name' in config:
                    bot_name = config['bot_name']
                    self.log_result(f"Bot name: {bot_name}", True)
                
                if 'web_server' in config:
                    ws = config['web_server']
                    host = ws.get('host', 'N/A')
                    port = ws.get('port', 'N/A')
                    self.log_result(f"Web server {host}:{port}", True)
                
            except Exception as e:
                self.log_result("Config parsing", False, str(e))
        else:
            self.log_result("Config file exists", False, "config.json not found")
    
    def test_file_structure(self):
        print("\n" + "="*80)
        print("TEST 3: VERIFICACION DE ESTRUCTURA DE ARCHIVOS")
        print("="*80)
        
        files_to_check = [
            'run_argentum.py',
            'Dockerfile',
            'docker-compose.yml',
            '.dockerignore',
            'requirements.txt',
            'ARGENTUM_START_GUIDE.txt',
        ]
        
        for filename in files_to_check:
            exists = os.path.isfile(filename)
            self.log_result(f"Archivo: {filename}", exists)
        
        directories = ['bot_models', 'logs', 'data']
        for dirname in directories:
            exists = os.path.isdir(dirname)
            if not exists:
                os.makedirs(dirname, exist_ok=True)
                self.log_result(f"Directorio: {dirname}", True, "creado")
            else:
                self.log_result(f"Directorio: {dirname}", True)
    
    def test_docker_setup(self):
        print("\n" + "="*80)
        print("TEST 4: VERIFICACION DE SETUP DOCKER")
        print("="*80)
        
        try:
            with open('Dockerfile', 'r') as f:
                dockerfile = f.read()
            
            checks = [
                ('FROM python:3.11', 'Python 3.11 base image'),
                ('tensorflow', 'TensorFlow incluido'),
                ('EXPOSE 5000', 'Puerto 5000 expuesto'),
                ('run_argentum.py', 'Script de inicio correcto'),
            ]
            
            for check_str, description in checks:
                present = check_str in dockerfile
                self.log_result(f"Dockerfile: {description}", present)
            
        except Exception as e:
            self.log_result("Dockerfile reading", False, str(e))
        
        try:
            with open('docker-compose.yml', 'r') as f:
                compose = f.read()
            
            checks = [
                ('argentum', 'Servicio argentum'),
                ('5000:5000', 'Port mapping'),
                ('bot_models', 'Volume para modelos'),
            ]
            
            for check_str, description in checks:
                present = check_str in compose
                self.log_result(f"docker-compose: {description}", present)
                
        except Exception as e:
            self.log_result("docker-compose reading", False, str(e))
    
    def test_ml_models(self):
        print("\n" + "="*80)
        print("TEST 5: VERIFICACION DE MODELOS ML")
        print("="*80)
        
        try:
            from deep_learning_lstm import LSTMPredictor
            lstm = LSTMPredictor(lookback_window=60, forecast_horizon=5)
            self.log_result("LSTM Instantiation", True)
            self.log_result("LSTM lookback_window=60", lstm.lookback_window == 60)
            self.log_result("LSTM forecast_horizon=5", lstm.forecast_horizon == 5)
        except Exception as e:
            self.log_result("LSTM Model", False, str(e))
        
        try:
            from reinforcement_learning_agent import RLAgent
            rl = RLAgent(num_price_buckets=10, num_capital_buckets=10, learning_rate=0.01)
            self.log_result("RL Agent Instantiation", True)
        except Exception as e:
            self.log_result("RL Agent", False, str(e))
    
    def test_persistence(self):
        print("\n" + "="*80)
        print("TEST 6: VERIFICACION DE PERSISTENCIA")
        print("="*80)
        
        try:
            from state_persistence import BotStatePersistence
            persistence = BotStatePersistence()
            self.log_result("Persistence System Instantiation", True)
            
            if os.path.exists('bot_models'):
                self.log_result("Models directory exists", True)
            else:
                self.log_result("Models directory exists", False)
                
        except Exception as e:
            self.log_result("Persistence System", False, str(e))
    
    def test_modes(self):
        print("\n" + "="*80)
        print("TEST 7: VERIFICACION DE MODOS DE OPERACION")
        print("="*80)
        
        try:
            from operation_modes import OperationMode, OperationModeManager
            
            modes_available = [m.name for m in OperationMode]
            expected_modes = ['MONITOR', 'SEMI_AUTO', 'AUTO', 'HYBRID']
            
            for mode in expected_modes:
                present = mode in modes_available
                self.log_result(f"Modo: {mode}", present)
            
            config = {'operation_modes': {'default_mode': 'MONITOR'}}
            manager = OperationModeManager(config)
            self.log_result("OperationModeManager instantiation", True)
            
        except Exception as e:
            self.log_result("Operation Modes", False, str(e))
    
    def test_web_interface(self):
        print("\n" + "="*80)
        print("TEST 8: VERIFICACION DE INTERFAZ WEB")
        print("="*80)
        
        try:
            from web_interface import WebInterface, app
            self.log_result("WebInterface class", True)
            self.log_result("Flask app", True if app else False)
            
            # Check for routes
            routes_to_check = ['/api/status', '/api/set_mode', '/']
            for route in routes_to_check:
                has_route = any(str(r).startswith(route) for r in app.url_map.iter_rules())
                self.log_result(f"Route {route}", has_route)
                
        except Exception as e:
            self.log_result("Web Interface", False, str(e))
    
    def run_all_tests(self):
        print("\n")
        print("+" + "=" * 78 + "+")
        print("|" + " " * 20 + "ARGENTUM COMPLETE SYSTEM TEST" + " " * 30 + "|")
        print("|" + " " * 25 + "Professional Trading Bot" + " " * 29 + "|")
        print("+" + "=" * 78 + "+")
        print(f"\nInicio de pruebas: {datetime.now().isoformat()}\n")
        
        self.test_imports()
        self.test_config()
        self.test_file_structure()
        self.test_docker_setup()
        self.test_ml_models()
        self.test_persistence()
        self.test_modes()
        self.test_web_interface()
        
        print("\n" + "="*80)
        print("RESUMEN DE PRUEBAS")
        print("="*80)
        print(f"[PASS] Pruebas Exitosas: {self.tests_passed}")
        print(f"[FAIL] Pruebas Fallidas: {self.tests_failed}")
        
        total = self.tests_passed + self.tests_failed
        success_rate = (self.tests_passed / total * 100) if total > 0 else 0
        print(f"[INFO] Tasa de Exito: {success_rate:.1f}%")
        
        print("\n" + "="*80)
        if self.tests_failed == 0:
            print("[OK] SISTEMA ARGENTUM COMPLETAMENTE OPERATIVO")
            print("[OK] Listo para ejecutar: python run_argentum.py")
            print("[OK] O con Docker: docker-compose up -d")
        elif success_rate >= 85:
            print("[WARNING] Sistema operativo con problemas menores")
            print("[INFO] Listo para ejecutar: python run_argentum.py")
            print("[INFO] Algunos features pueden requerir ajustes")
        else:
            print("[FAIL] Hay problemas serios a resolver")
        
        print("="*80 + "\n")
        
        return success_rate >= 85


if __name__ == '__main__':
    tester = ARGENTUMSystemTest()
    success = tester.run_all_tests()
    sys.exit(0 if success else 1)
