"""
Validation Script - Verify Safety Fixes Applied
Checks that all critical safety changes were correctly implemented
"""

import json
import sys

def check_config():
    """Validate config.json has safe parameters"""
    print("=" * 60)
    print("VALIDANDO CONFIGURACIÓN (config.json)")
    print("=" * 60)
    
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        
        checks = []
        
        # Critical parameters
        checks.append(("trade_amount = 0.50", config.get('trade_amount') == 0.50))
        checks.append(("bot_balance = 10.0", config.get('bot_balance') == 10.0))
        checks.append(("auto_mode.enabled = false", config.get('auto_mode', {}).get('enabled') == False))
        checks.append(("auto_mode.execute_all = false", config.get('auto_mode', {}).get('execute_all') == False))
        
        # ML thresholds
        ml_settings = config.get('ml_settings', {})
        checks.append(("min_confidence = 0.70", ml_settings.get('min_confidence') == 0.70))
        checks.append(("min_ml_win_probability = 0.65", ml_settings.get('min_ml_win_probability') == 0.65))
        checks.append(("min_trend_confidence_for_execution = 0.75", ml_settings.get('min_trend_confidence_for_execution') == 0.75))
        checks.append(("target_win_rate = 65.0", ml_settings.get('target_win_rate') == 65.0))
        
        # Risk management
        risk = config.get('risk_management', {})
        checks.append(("total_capital = 10", risk.get('total_capital') == 10))
        checks.append(("max_risk_per_trade = 0.05", risk.get('max_risk_per_trade') == 0.05))
        checks.append(("max_daily_loss = 0.25", risk.get('max_daily_loss') == 0.25))
        
        # Other limits
        checks.append(("max_consecutive_losses = 3", config.get('max_consecutive_losses') == 3))
        checks.append(("max_daily_loss_pct = 0.25", config.get('max_daily_loss_pct') == 0.25))
        
        # Quality filters
        quality = config.get('quality_filters', {})
        checks.append(("atr_volatility_tolerance = 1.2", quality.get('atr_volatility_tolerance') == 1.2))
        checks.append(("min_candles_in_history = 50", quality.get('min_candles_in_history') == 50))
        
        # Monitor settings
        monitor = config.get('monitor_settings', {})
        checks.append(("asset_rotation_seconds = 120", monitor.get('asset_rotation_seconds') == 120))
        checks.append(("min_candles_before_signal = 100", monitor.get('min_candles_before_signal') == 100))
        
        # Asset count
        asset_count = len(config.get('assets', []))
        checks.append((f"assets count ≤ 25 (actual: {asset_count})", asset_count <= 25))
        
        # Print results
        passed = 0
        failed = 0
        for check_name, result in checks:
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{status}: {check_name}")
            if result:
                passed += 1
            else:
                failed += 1
        
        print(f"\nResultado: {passed}/{len(checks)} checks pasados")
        return failed == 0
        
    except Exception as e:
        print(f"❌ ERROR leyendo config.json: {e}")
        return False

def check_code_protections():
    """Validate main.py has code protections"""
    print("\n" + "=" * 60)
    print("VALIDANDO PROTECCIONES DE CÓDIGO (main.py)")
    print("=" * 60)
    
    try:
        with open('main.py', 'r', encoding='utf-8') as f:
            code = f.read()
        
        checks = []
        
        # Check for capital protection
        checks.append(("Capital bajo protection (< 20)", "if current_capital < 20:" in code))
        checks.append(("Capital crítico protection (< 10)", "if current_capital < 10:" in code))
        checks.append(("Límite 1 operación simultánea", "len(self.active_trades) >= 1" in code))
        checks.append(("Ajuste dinámico trade_amount", "trade_amount = min(trade_amount, current_capital * 0.05)" in code))
        
        # Check for daily limit protection
        checks.append(("Límite diario de operaciones", "daily_trades_key" in code))
        checks.append(("Contador diario", "self.daily_trade_counts" in code))
        
        # Check for shadow mode improvements
        checks.append(("Shadow mode health < 60", "if health_score < 60:" in code))
        checks.append(("Shadow mode capital < 5", "if current_capital < 5:" in code))
        
        # Check for reduced minimum stake
        checks.append(("Stake mínimo $0.50", "trade_amount = 0.50" in code))
        
        # Print results
        passed = 0
        failed = 0
        for check_name, result in checks:
            status = "✅ PASS" if result else "❌ FAIL"
            print(f"{status}: {check_name}")
            if result:
                passed += 1
            else:
                failed += 1
        
        print(f"\nResultado: {passed}/{len(checks)} checks pasados")
        return failed == 0
        
    except Exception as e:
        print(f"❌ ERROR leyendo main.py: {e}")
        return False

def main():
    """Run all validation checks"""
    print("\n" + "🛡️" * 30)
    print("VALIDACIÓN DE CORRECCIONES DE SEGURIDAD")
    print("🛡️" * 30 + "\n")
    
    config_ok = check_config()
    code_ok = check_code_protections()
    
    print("\n" + "=" * 60)
    print("RESUMEN FINAL")
    print("=" * 60)
    
    if config_ok and code_ok:
        print("✅ TODAS LAS VALIDACIONES PASARON")
        print("\n📋 Próximos pasos:")
        print("1. Reiniciar el bot en modo observación")
        print("2. Monitorear señales durante 1 semana")
        print("3. Validar win rate > 60% antes de activar auto-mode")
        print("\n⚠️  IMPORTANTE:")
        print("- auto_mode está DESACTIVADO (correcto)")
        print("- trade_amount = $0.50 (5% del capital)")
        print("- Solo se ejecutarán trades manualmente o después de validación")
        return 0
    else:
        print("❌ ALGUNAS VALIDACIONES FALLARON")
        print("\nRevisa los errores arriba y corrige manualmente.")
        return 1

if __name__ == "__main__":
    sys.exit(main())
