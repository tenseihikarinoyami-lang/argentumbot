"""
Quick Start Script - Validates system setup and runs basic checks.

Type Hints: Phase 3 Implementation
- All functions have proper type annotations
- Return types clearly indicate success/failure status
- Comprehensive system validation before trading bot startup
"""

import os
import sys
import json
from pathlib import Path
from typing import Tuple, List, Dict, Any

# Import configuration validator
from config_validator import ConfigValidator
from logger_config import setup_logger

logger = setup_logger("QuickStart")


def check_python_version() -> bool:
    """Check if Python version is 3.8 or higher."""
    version_info = sys.version_info
    if version_info.major == 3 and version_info.minor >= 8:
        logger.info(f"[OK] Python version: {sys.version.split()[0]}")
        return True
    else:
        logger.error(f"[FAIL] Python {version_info.major}.{version_info.minor} detected. Python 3.8+ required.")
        return False


def check_required_files() -> bool:
    """
    Check if all required files exist.
    
    Returns:
        True if all required files found, False otherwise
    """
    required_files: List[str] = [
        'config.json',
        'requirements.txt',
        'main.py',
        'database.py',
        'broker_capture.py',
        'indicators.py',
        'signal_generator.py',
        'ml_model.py',
    ]
    
    logger.info("\n[*] Checking required files...")
    all_exist: bool = True
    
    for file in required_files:
        if os.path.exists(file):
            logger.info(f"   [OK] {file}")
        else:
            logger.error(f"   [FAIL] {file} NOT FOUND")
            all_exist = False
    
    return all_exist


def check_environment_setup() -> bool:
    """Check if .env file exists."""
    logger.info("\n[*] Checking environment setup...")
    
    if os.path.exists('.env'):
        logger.info("   [OK] .env file found")
        return True
    else:
        logger.warning("   [!] .env file NOT found")
        logger.warning("   Please copy .env.example to .env and add your credentials")
        return False


def check_configuration() -> bool:
    """Validate configuration file."""
    logger.info("\n[*] Validating configuration...")
    return ConfigValidator.print_validation_report('config.json')


def check_dependencies() -> bool:
    """
    Check if all dependencies are installed.
    
    Returns:
        True if all required packages installed, False otherwise
    """
    logger.info("\n[*] Checking dependencies...")
    
    # Map display names to actual package names in pkg_resources
    required_packages: Dict[str, str] = {
        'Playwright': 'playwright',
        'Pandas': 'pandas',
        'NumPy': 'numpy',
        'TA-Lib': 'ta-lib',
        'Scikit-Learn': 'scikit-learn',
        'Flask': 'flask',
        'Flask-CORS': 'flask-cors',
        'Requests': 'requests',
        'python-dotenv': 'python-dotenv',
        'Pillow': 'pillow'
    }
    
    all_installed: bool = True
    
    try:
        import pkg_resources
        installed_packages: set = {pkg.key for pkg in pkg_resources.working_set}
        
        for display_name, package_name in required_packages.items():
            if package_name.lower() in installed_packages:
                logger.info(f"   [OK] {display_name}")
            else:
                logger.warning(f"   [!] {display_name} not installed")
                all_installed = False
    except Exception as e:
        logger.warning(f"Could not verify packages: {e}")
        return False
    
    if not all_installed:
        logger.warning("   Run: pip install -r requirements.txt")
    
    return all_installed


def check_database() -> bool:
    """Check if database directory is writable."""
    logger.info("\n[*] Checking database...")
    
    try:
        # Check if we can create a test file
        test_file = '.db_write_test'
        Path(test_file).touch()
        Path(test_file).unlink()
        logger.info("   [OK] Database directory is writable")
        return True
    except Exception as e:
        logger.error(f"   [FAIL] Database directory is not writable: {e}")
        return False


def check_logs_directory() -> bool:
    """Check if logs directory exists and is writable."""
    logger.info("\n[*] Checking logs directory...")
    
    try:
        Path('logs').mkdir(exist_ok=True)
        logger.info("   [OK] Logs directory ready")
        return True
    except Exception as e:
        logger.error(f"   [FAIL] Cannot create logs directory: {e}")
        return False


def print_system_info() -> None:
    """
    Print system information for debugging purposes.
    
    Displays OS, Python version, processor, and RAM information.
    """
    logger.info("\n" + "=" * 80)
    logger.info("[*] System Information")
    logger.info("=" * 80)
    
    import platform
    logger.info(f"OS: {platform.system()} {platform.release()}")
    logger.info(f"Python: {sys.version.split()[0]}")
    logger.info(f"Processor: {platform.processor()}")
    
    try:
        import psutil
        logger.info(f"RAM: {psutil.virtual_memory().total // (1024**3)} GB")
        logger.info(f"Available RAM: {psutil.virtual_memory().available // (1024**3)} GB")
    except:
        pass


def print_startup_instructions() -> None:
    """
    Print instructions to start the trading bot.
    
    Displays startup commands and helpful resources.
    """
    logger.info("\n" + "=" * 80)
    logger.info("[*] Ready to Start!")
    logger.info("=" * 80)
    logger.info("\nTo start the trading bot:")
    logger.info("  1. Ensure .env file is configured with your credentials")
    logger.info("  2. Run: python main.py")
    logger.info("\nTo access web interface:")
    logger.info("  Open: http://localhost:5000")
    logger.info("\nFor help:")
    logger.info("  - Read: SETUP_GUIDE.md")
    logger.info("  - Check: IMPROVEMENTS.md for recent changes")
    logger.info("  - Review: logs/ directory for detailed logs")
    logger.info("=" * 80)


def run_quick_start() -> int:
    """
    Run all startup checks.
    
    Performs comprehensive system validation including Python version, required files,
    environment setup, configuration, dependencies, database access, and logs directory.
    
    Returns:
        0 if all checks pass, 1 otherwise
    """
    logger.info("=" * 80)
    logger.info("[*] Trading Bot Quick Start Verification")
    logger.info("=" * 80)
    
    # Run all checks
    checks: List[Tuple[str, Any]] = [
        ("Python Version", check_python_version),
        ("Required Files", check_required_files),
        ("Environment Setup", check_environment_setup),
        ("Configuration", check_configuration),
        ("Dependencies", check_dependencies),
        ("Database Access", check_database),
        ("Logs Directory", check_logs_directory),
    ]
    
    results: List[Tuple[str, bool]] = []
    for check_name, check_func in checks:
        try:
            result: bool = check_func()
            results.append((check_name, result))
        except Exception as e:
            logger.error(f"Error during {check_name}: {e}")
            results.append((check_name, False))
    
    # Print system info
    print_system_info()
    
    # Print summary
    logger.info("\n" + "=" * 80)
    logger.info("[*] VERIFICATION SUMMARY")
    logger.info("=" * 80)
    
    passed: int = 0
    failed: int = 0
    
    for check_name, result in results:
        status: str = "[PASS]" if result else "[FAIL]"
        logger.info(f"{status}: {check_name}")
        if result:
            passed += 1
        else:
            failed += 1
    
    logger.info("=" * 80)
    logger.info(f"Results: {passed} passed, {failed} failed")
    logger.info("=" * 80)
    
    # Print instructions if all checks pass
    if failed == 0:
        print_startup_instructions()
        logger.info("\n[OK] All checks passed! System is ready.")
        return 0
    else:
        logger.warning("\n[!] Please fix the issues above before running the bot.")
        return 1


if __name__ == "__main__":
    sys.exit(run_quick_start())