#!/usr/bin/env python3
"""
Verification script for Anti-Bot Stealth System
Checks all components are properly integrated and functional
"""

import sys
import os

def check_imports():
    """Verify all required modules can be imported"""
    print("VERIFICACION DEL SISTEMA ANTI-BOT")
    print("="*70 + "\n")
    
    print("[1/5] Verificando imports...")
    errors = []
    
    try:
        from market_data_service import MarketDataService
        print("   ✅ MarketDataService importable")
    except ImportError as e:
        errors.append(f"❌ MarketDataService: {e}")
        print(f"   ❌ MarketDataService: {e}")
    
    try:
        from data_interceptor import DataInterceptor, WebSocketInterceptor
        print("   ✅ DataInterceptor y WebSocketInterceptor importables")
    except ImportError as e:
        errors.append(f"❌ DataInterceptor: {e}")
        print(f"   ❌ DataInterceptor: {e}")
    
    try:
        from broker_capture import BrokerCapture
        print("   ✅ BrokerCapture importable")
    except ImportError as e:
        errors.append(f"❌ BrokerCapture: {e}")
        print(f"   ❌ BrokerCapture: {e}")
    
    try:
        import main
        print("   ✅ main.py importable")
    except ImportError as e:
        errors.append(f"❌ main.py: {e}")
        print(f"   ❌ main.py: {e}")
    
    return errors

def check_file_attributes():
    """Check that classes have required attributes"""
    print("\n[2/5] Verificando atributos de clases...")
    errors = []
    
    try:
        from market_data_service import MarketDataService
        mds = MarketDataService()
        
        assert hasattr(mds, 'interceptor'), "MarketDataService falta: interceptor"
        assert hasattr(mds, 'ws_listener'), "MarketDataService falta: ws_listener"
        assert hasattr(mds, 'get_candles'), "MarketDataService falta: get_candles"
        assert hasattr(mds, 'initialize'), "MarketDataService falta: initialize"
        print("   ✅ MarketDataService tiene todos los atributos requeridos")
    except Exception as e:
        errors.append(f"❌ MarketDataService: {e}")
        print(f"   ❌ MarketDataService: {e}")
    
    try:
        from data_interceptor import DataInterceptor
        di = DataInterceptor()
        
        assert hasattr(di, 'candles_cache'), "DataInterceptor falta: candles_cache"
        assert hasattr(di, 'setup_interception'), "DataInterceptor falta: setup_interception"
        print("   ✅ DataInterceptor tiene todos los atributos requeridos")
    except Exception as e:
        errors.append(f"❌ DataInterceptor: {e}")
        print(f"   ❌ DataInterceptor: {e}")
    
    return errors

def check_broker_capture_integration():
    """Check that broker_capture.py has MarketDataService integration"""
    print("\n[3/5] Verificando integración en broker_capture.py...")
    errors = []
    
    try:
        with open(os.path.join(os.path.dirname(__file__), 'broker_capture.py'), 'r', encoding='utf-8') as f:
            content = f.read()
        
        checks = [
            ('MarketDataService import', 'from market_data_service import MarketDataService'),
            ('self.market_data_service init', 'self.market_data_service = MarketDataService()'),
            ('initialize call', 'await self.market_data_service.initialize(self.page)'),
            ('get_candles call', 'self.market_data_service.get_candles('),
            ('STEALTH comment', 'LAYER 1: Try Market Data Service (STEALTH CAPTURE)'),
        ]
        
        for check_name, check_str in checks:
            if check_str in content:
                print(f"   ✅ {check_name}")
            else:
                errors.append(f"❌ {check_name} NO ENCONTRADO")
                print(f"   ❌ {check_name} NO ENCONTRADO")
    
    except Exception as e:
        errors.append(f"❌ Error verificando broker_capture.py: {e}")
        print(f"   ❌ Error: {e}")
    
    return errors

def check_main_integration():
    """Check that main.py imports MarketDataService"""
    print("\n[4/5] Verificando integración en main.py...")
    errors = []
    
    try:
        with open(os.path.join(os.path.dirname(__file__), 'main.py'), 'r', encoding='utf-8') as f:
            content = f.read()
        
        checks = [
            ('MarketDataService import', 'from market_data_service import MarketDataService'),
            ('Anti-Bot security log', 'Anti-Bot Stealth System: ENABLED'),
            ('STEALTH logs', '[STEALTH] ✅'),
        ]
        
        for check_name, check_str in checks:
            if check_str in content:
                print(f"   ✅ {check_name}")
            else:
                errors.append(f"❌ {check_name} NO ENCONTRADO")
                print(f"   ❌ {check_name} NO ENCONTRADO")
    
    except Exception as e:
        errors.append(f"❌ Error verificando main.py: {e}")
        print(f"   ❌ Error: {e}")
    
    return errors

def check_support_files():
    """Check that support files exist"""
    print("\n[5/5] Verificando archivos de soporte...")
    errors = []
    
    support_files = [
        ('data_interceptor.py', 'Interceptor de datos'),
        ('market_data_service.py', 'Servicio de mercado'),
        ('monitor_data_service.py', 'Monitor del sistema'),
        ('data_service_config.json', 'Configuración'),
    ]
    
    for filename, description in support_files:
        filepath = os.path.join(os.path.dirname(__file__), filename)
        if os.path.exists(filepath):
            print(f"   ✅ {filename} ({description})")
        else:
            errors.append(f"❌ {filename} NO ENCONTRADO")
            print(f"   ❌ {filename} NO ENCONTRADO")
    
    return errors

def print_summary(all_errors):
    """Print summary of verification"""
    print("RESUMEN DE VERIFICACION")
    print("="*70 + "\n")
    
    if not all_errors:
        print("""
╔════════════════════════════════════════════════════════════════╗
║                                                                ║
║   OK: SISTEMA ANTI-BOT VERIFICADO Y FUNCIONAL!               ║
║                                                                ║
║   Todos los componentes estan integrados correctamente.        ║
║   El sistema esta listo para operar.                          ║
║                                                                ║
║   Para iniciar:                                               ║
║   1. Ejecuta: chrome.exe --remote-debugging-port=9222         ║
║   2. Luego:   python main.py                                  ║
║                                                                ║
╚════════════════════════════════════════════════════════════════╝
        """)
        return True
    else:
        print(f"⚠️ Se encontraron {len(all_errors)} error(es):\n")
        for i, error in enumerate(all_errors, 1):
            print(f"{i}. {error}")
        print("""
Para resolver los errores:
1. Verifica que todos los archivos de soporte existan
2. Reinicia el terminal
3. Ejecuta: python -m pip install -r requirements.txt
        """)
        return False

def main():
    """Run all verification checks"""
    all_errors = []
    
    all_errors.extend(check_imports())
    all_errors.extend(check_file_attributes())
    all_errors.extend(check_broker_capture_integration())
    all_errors.extend(check_main_integration())
    all_errors.extend(check_support_files())
    
    success = print_summary(all_errors)
    
    sys.exit(0 if success else 1)

if __name__ == '__main__':
    main()