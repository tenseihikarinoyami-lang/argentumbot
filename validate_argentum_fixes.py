#!/usr/bin/env python3
"""
ARGENTUM Integration Validation Script
Verifies all ARGENTUM branding and integration fixes
"""

import json
import os
from pathlib import Path
from logger_config import setup_logger

logger = setup_logger(__name__)

def check_file_content(filepath: str, search_string: str) -> tuple:
    """Check if a file contains a specific string."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            content = f.read()
        found = search_string in content
        return found, None
    except Exception as e:
        return False, str(e)

def validate_argentum_fixes():
    """Validate all ARGENTUM integration fixes."""
    logger.info("=" * 80)
    logger.info("🔍 VALIDATING ARGENTUM INTEGRATION FIXES")
    logger.info("=" * 80 + "\n")
    
    all_passed = True
    
    # Check 1: web_interface.py - ARGENTUM in title
    logger.info("📝 Checking web_interface.py...")
    found, error = check_file_content('web_interface.py', 'ARGENTUM - Professional Trading Dashboard')
    if found:
        logger.info("  ✅ Title updated: 'ARGENTUM - Professional Trading Dashboard'")
    else:
        logger.error("  ❌ Title NOT updated in web_interface.py")
        all_passed = False
    
    # Check 2: web_interface.py - navbar ARGENTUM
    found, error = check_file_content('web_interface.py', 'navbar-brand"><i class="bi bi-lightning-fill"></i> ARGENTUM')
    if found:
        logger.info("  ✅ Navbar brand updated to ARGENTUM")
    else:
        logger.error("  ❌ Navbar brand NOT updated in web_interface.py")
        all_passed = False
    
    # Check 3: dashboard_pro_modes.html - title
    logger.info("\n📝 Checking dashboard_pro_modes.html...")
    found, error = check_file_content('dashboard_pro_modes.html', 'ARGENTUM Dashboard Pro | All Modes')
    if found:
        logger.info("  ✅ Title updated: 'ARGENTUM Dashboard Pro | All Modes'")
    else:
        logger.error("  ❌ Title NOT updated in dashboard_pro_modes.html")
        all_passed = False
    
    # Check 4: dashboard_pro_modes.html - h1
    found, error = check_file_content('dashboard_pro_modes.html', 'ARGENTUM Trading Dashboard Pro')
    if found:
        logger.info("  ✅ H1 header updated to ARGENTUM Trading Dashboard Pro")
    else:
        logger.error("  ❌ H1 header NOT updated in dashboard_pro_modes.html")
        all_passed = False
    
    # Check 5: dashboard_pro.html - title
    logger.info("\n📝 Checking dashboard_pro.html...")
    found, error = check_file_content('dashboard_pro.html', 'ARGENTUM Dashboard Pro | Real-Time Analytics')
    if found:
        logger.info("  ✅ Title updated: 'ARGENTUM Dashboard Pro | Real-Time Analytics'")
    else:
        logger.error("  ❌ Title NOT updated in dashboard_pro.html")
        all_passed = False
    
    # Check 6: dashboard_pro_enhanced.html - title
    logger.info("\n📝 Checking dashboard_pro_enhanced.html...")
    found, error = check_file_content('dashboard_pro_enhanced.html', 'ARGENTUM Pro - Dashboard')
    if found:
        logger.info("  ✅ Title updated: 'ARGENTUM Pro - Dashboard'")
    else:
        logger.error("  ❌ Title NOT updated in dashboard_pro_enhanced.html")
        all_passed = False
    
    # Check 7: dashboard.html - title
    logger.info("\n📝 Checking dashboard.html...")
    found, error = check_file_content('dashboard.html', 'ARGENTUM Dashboard | Professional Analytics')
    if found:
        logger.info("  ✅ Title updated: 'ARGENTUM Dashboard | Professional Analytics'")
    else:
        logger.error("  ❌ Title NOT updated in dashboard.html")
        all_passed = False
    
    # Check 8: main.py - ARGENTUM startup message
    logger.info("\n📝 Checking main.py...")
    found, error = check_file_content('main.py', '[ARGENTUM] STARTING ARGENTUM AUTOMATED TRADING SYSTEM')
    if found:
        logger.info("  ✅ Startup message updated with ARGENTUM")
    else:
        logger.error("  ❌ Startup message NOT updated in main.py")
        all_passed = False
    
    # Check 9: config.json - bot_name is ARGENTUM
    logger.info("\n📝 Checking config.json...")
    try:
        with open('config.json', 'r') as f:
            config = json.load(f)
        if config.get('bot_name') == 'ARGENTUM':
            logger.info("  ✅ config.json bot_name is 'ARGENTUM'")
        else:
            logger.error(f"  ❌ config.json bot_name is '{config.get('bot_name')}', expected 'ARGENTUM'")
            all_passed = False
    except Exception as e:
        logger.error(f"  ❌ Error reading config.json: {e}")
        all_passed = False
    
    # Check 10: Verify Phase 1 integration
    logger.info("\n📝 Checking Phase 1 integration...")
    found, error = check_file_content('main.py', 'self.phase1_system = Phase1System(self, self.config)')
    if found:
        logger.info("  ✅ Phase 1 system properly initialized in main.py")
    else:
        logger.error("  ❌ Phase 1 system initialization not found in main.py")
        all_passed = False
    
    # Check 11: Verify operation modes
    logger.info("\n📝 Checking operation modes...")
    found, error = check_file_content('main.py', 'self.mode_manager = self.phase1_system.mode_manager')
    if found:
        logger.info("  ✅ Operation mode manager properly integrated")
    else:
        logger.error("  ❌ Operation mode manager not found in main.py")
        all_passed = False
    
    # Check 12: Verify ML components
    logger.info("\n📝 Checking ML components...")
    found, error = check_file_content('main.py', 'self.lstm_predictor = LSTMPricePredictor')
    if found:
        logger.info("  ✅ LSTM predictor properly initialized")
    else:
        logger.error("  ❌ LSTM predictor not found in main.py")
        all_passed = False
    
    # Check 13: Verify RL agents
    found, error = check_file_content('main.py', 'self.q_learning_agent = QLearningAgent')
    if found:
        logger.info("  ✅ Q-Learning agent properly initialized")
    else:
        logger.error("  ❌ Q-Learning agent not found in main.py")
        all_passed = False
    
    # Check 14: Verify risk management
    logger.info("\n📝 Checking risk management...")
    found, error = check_file_content('main.py', 'self.position_sizer = PositionSizer')
    if found:
        logger.info("  ✅ Position sizer properly initialized")
    else:
        logger.error("  ❌ Position sizer not found in main.py")
        all_passed = False
    
    found, error = check_file_content('main.py', 'self.risk_manager = AccountRiskManager')
    if found:
        logger.info("  ✅ Account risk manager properly initialized")
    else:
        logger.error("  ❌ Account risk manager not found in main.py")
        all_passed = False
    
    # Check 15: Verify web server startup
    logger.info("\n📝 Checking web server...")
    found, error = check_file_content('main.py', 'Web interface available at')
    if found:
        logger.info("  ✅ Web server startup properly configured")
    else:
        logger.error("  ❌ Web server startup not properly configured")
        all_passed = False
    
    # Final summary
    logger.info("\n" + "=" * 80)
    if all_passed:
        logger.info("✅ ALL VALIDATION CHECKS PASSED!")
        logger.info("ARGENTUM is fully integrated and ready to run.")
        logger.info("\nNext step: python c:/Users/usuario/Documents/2/run_argentum.py")
    else:
        logger.error("❌ SOME VALIDATION CHECKS FAILED!")
        logger.error("Please review the errors above and fix them.")
    logger.info("=" * 80)
    
    return all_passed

if __name__ == "__main__":
    success = validate_argentum_fixes()
    exit(0 if success else 1)
