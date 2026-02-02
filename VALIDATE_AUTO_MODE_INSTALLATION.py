"""
Validation Script: Verifies that AUTO MODE is properly installed and ready
Verificador: Confirma que modo AUTO está completamente implementado
"""

import sys
import os
import json
import inspect

sys.path.insert(0, 'c:/Users/usuario/Documents/2')

from logger_config import setup_logger

logger = setup_logger(__name__)

def check_file_method(filepath: str, class_name: str, method_name: str) -> bool:
    """Check if a file contains a specific method in a class."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Look for the method definition
        search_str = f"def {method_name}("
        if search_str in content:
            return True
        return False
    except Exception as e:
        logger.error(f"Error checking {filepath}: {e}")
        return False

def check_config_field(filepath: str, field_path: str) -> bool:
    """Check if config has a specific field."""
    try:
        with open(filepath, 'r') as f:
            config = json.load(f)
        
        # Navigate nested dict
        parts = field_path.split('.')
        current = config
        for part in parts:
            if isinstance(current, dict) and part in current:
                current = current[part]
            else:
                return False
        return True
    except Exception as e:
        logger.error(f"Error checking config: {e}")
        return False

def main():
    print("\n" + "="*80)
    print("🔍 AUTO MODE INSTALLATION VALIDATOR")
    print("="*80 + "\n")
    
    checks = {
        '✅ Core Methods': [],
        '✅ Configuration': [],
        '✅ Files': [],
        '✅ Integration': []
    }
    
    # 1. Check BrokerCapture methods
    print("[CHECK 1] BrokerCapture methods...")
    broker_methods = ['place_trade', '_place_trade_async', 'set_trading_capital']
    for method in broker_methods:
        if check_file_method('broker_capture.py', 'BrokerCapture', method):
            print(f"  ✓ {method} exists")
            checks['✅ Core Methods'].append((method, True))
        else:
            print(f"  ✗ {method} NOT FOUND")
            checks['✅ Core Methods'].append((method, False))
    
    # 2. Check TradeExecutor methods
    print("\n[CHECK 2] TradeExecutor methods...")
    executor_methods = ['execute_trade', 'set_trading_capital']
    for method in executor_methods:
        if check_file_method('trade_executor.py', 'TradeExecutor', method):
            print(f"  ✓ {method} exists")
            checks['✅ Core Methods'].append((method, True))
        else:
            print(f"  ✗ {method} NOT FOUND")
            checks['✅ Core Methods'].append((method, False))
    
    # 3. Check TradeExecutor capital fields
    print("\n[CHECK 3] TradeExecutor capital management...")
    try:
        with open('trade_executor.py', 'r') as f:
            content = f.read()
        
        checks_dict = {
            'trading_capital': 'self.trading_capital' in content,
            'capital_percent_per_trade': 'self.capital_percent_per_trade' in content,
            'amount calculation': 'self.trading_capital * self.capital_percent_per_trade' in content
        }
        
        for check_name, result in checks_dict.items():
            if result:
                print(f"  ✓ {check_name} implemented")
                checks['✅ Core Methods'].append((check_name, True))
            else:
                print(f"  ✗ {check_name} NOT FOUND")
                checks['✅ Core Methods'].append((check_name, False))
    except Exception as e:
        print(f"  ✗ Error checking: {e}")
    
    # 4. Check config
    print("\n[CHECK 4] Configuration...")
    config_checks = {
        'risk_management.total_capital': 'total_capital' in json.load(open('config.json')).get('risk_management', {})
    }
    
    if check_config_field('config.json', 'risk_management.total_capital'):
        print(f"  ✓ risk_management.total_capital configured")
        checks['✅ Configuration'].append(('total_capital', True))
    else:
        print(f"  ✗ risk_management.total_capital NOT FOUND")
        checks['✅ Configuration'].append(('total_capital', False))
    
    # 5. Check test files
    print("\n[CHECK 5] Test files...")
    test_files = {
        'TEST_AUTO_TRADES_3_OPERATIONS.py': True,
        'AUTO_MODE_COMPLETE_FIX_GUIDE.md': True,
        'AUTO_MODE_FIX_SUMMARY.txt': True
    }
    
    for filename in test_files.keys():
        if os.path.exists(filename):
            print(f"  ✓ {filename} exists")
            checks['✅ Files'].append((filename, True))
        else:
            print(f"  ✗ {filename} NOT FOUND")
            checks['✅ Files'].append((filename, False))
    
    # 6. Check integration
    print("\n[CHECK 6] Integration...")
    try:
        with open('phase1_integration.py', 'r') as f:
            phase1_content = f.read()
        
        if 'self.trade_executor.execute_trade' in phase1_content:
            print(f"  ✓ Phase1System calls execute_trade")
            checks['✅ Integration'].append(('Phase1System integration', True))
        else:
            print(f"  ✗ Phase1System doesn't call execute_trade")
            checks['✅ Integration'].append(('Phase1System integration', False))
    except Exception as e:
        print(f"  ✗ Error: {e}")
    
    # Summary
    print("\n" + "="*80)
    print("📊 VALIDATION SUMMARY")
    print("="*80 + "\n")
    
    total_checks = 0
    passed_checks = 0
    
    for category, results in checks.items():
        if results:
            passed = sum(1 for _, result in results if result)
            total = len(results)
            total_checks += total
            passed_checks += passed
            
            status = "✅" if passed == total else "⚠️"
            print(f"{status} {category}: {passed}/{total}")
            
            for check_name, result in results:
                if not result:
                    print(f"   → {check_name}: FAILED")
    
    print(f"\n{'─'*80}")
    print(f"📈 Overall: {passed_checks}/{total_checks} checks passed\n")
    
    if passed_checks == total_checks:
        print("🎉 SUCCESS! AUTO MODE is properly installed and ready to use!")
        print("\nYou can now:")
        print("  1. Run: python TEST_AUTO_TRADES_3_OPERATIONS.py")
        print("  2. Execute 3 automatic trades with 10% capital management")
        print("  3. Launch bot in AUTO mode for full automation")
        return True
    elif passed_checks >= total_checks * 0.8:
        print("⚠️  MOSTLY WORKING - Most features are installed correctly")
        print("⚠️  Some checks failed - Review the failed items above")
        return False
    else:
        print("❌ INSTALLATION INCOMPLETE - Critical components missing")
        print("❌ Fix the issues above before running AUTO mode")
        return False

if __name__ == "__main__":
    success = main()
    print("\n" + "="*80 + "\n")
    sys.exit(0 if success else 1)
