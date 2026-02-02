#!/usr/bin/env python3
"""
System Health Monitor - Real-time monitoring of trading bot health
Provides comprehensive diagnostics and alerts
"""

import os
import sys
import json
import psutil
import time
import subprocess
from datetime import datetime
from pathlib import Path
from typing import Dict, Tuple, List

class HealthMonitor:
    """Comprehensive health monitoring for trading bot"""
    
    def __init__(self):
        self.checks = []
        self.warnings = []
        self.errors = []
        self.start_time = datetime.now()
    
    def check_python_version(self) -> Tuple[bool, str]:
        """Check Python version"""
        version_info = sys.version_info
        if version_info.major == 3 and version_info.minor >= 8:
            return True, f"Python {version_info.major}.{version_info.minor}.{version_info.micro} ✅"
        return False, f"Python {version_info.major}.{version_info.minor} - Requires 3.8+ ❌"
    
    def check_required_files(self) -> Tuple[bool, str]:
        """Check all required files exist"""
        required = [
            'main.py', 'broker_capture.py', 'config.json',
            'requirements.txt', 'market_data_service.py',
            'data_interceptor.py'
        ]
        missing = [f for f in required if not os.path.exists(f)]
        if not missing:
            return True, f"All {len(required)} required files found ✅"
        return False, f"Missing files: {', '.join(missing)} ❌"
    
    def check_chrome_process(self) -> Tuple[bool, str]:
        """Check if Chrome is running with debugging"""
        try:
            chrome_procs = [p for p in psutil.process_iter(['pid', 'name']) 
                           if p.info['name'].lower() in ['chrome.exe', 'google chrome']]
            if chrome_procs:
                # Check if port 9222 is open
                try:
                    import socket
                    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
                    result = sock.connect_ex(('127.0.0.1', 9222))
                    sock.close()
                    if result == 0:
                        return True, f"Chrome running ({len(chrome_procs)} instance) with debug port 9222 ✅"
                    else:
                        return False, "Chrome running but debug port 9222 NOT open ❌"
                except:
                    return False, "Chrome running but cannot verify debug port ⚠️"
            return False, "Chrome NOT running - Start with: chrome.exe --remote-debugging-port=9222 ❌"
        except Exception as e:
            return False, f"Error checking Chrome: {e} ❌"
    
    def check_disk_space(self) -> Tuple[bool, str]:
        """Check available disk space"""
        usage = psutil.disk_usage('/')
        free_gb = usage.free / (1024**3)
        if free_gb > 2:
            return True, f"Disk space: {free_gb:.1f}GB free ✅"
        elif free_gb > 1:
            return False, f"Low disk space: {free_gb:.1f}GB free ⚠️"
        return False, f"Critical disk space: {free_gb:.1f}GB free ❌"
    
    def check_memory(self) -> Tuple[bool, str]:
        """Check system memory"""
        memory = psutil.virtual_memory()
        if memory.percent < 80:
            return True, f"Memory: {memory.percent}% used ✅"
        elif memory.percent < 90:
            return False, f"Memory: {memory.percent}% used ⚠️"
        return False, f"Memory: {memory.percent}% used (Critical) ❌"
    
    def check_cpu(self) -> Tuple[bool, str]:
        """Check CPU usage"""
        cpu_percent = psutil.cpu_percent(interval=2)
        if cpu_percent < 80:
            return True, f"CPU: {cpu_percent}% ✅"
        elif cpu_percent < 95:
            return False, f"CPU: {cpu_percent}% ⚠️"
        return False, f"CPU: {cpu_percent}% (High) ❌"
    
    def check_database(self) -> Tuple[bool, str]:
        """Check database integrity"""
        db_path = 'trading_signals.db'
        if not os.path.exists(db_path):
            return True, "Database not created yet (will be on first run) ℹ️"
        
        db_size_mb = os.path.getsize(db_path) / (1024**2)
        if db_size_mb > 100:
            self.warnings.append(f"Large database: {db_size_mb:.1f}MB")
        
        try:
            import sqlite3
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            cursor.execute("PRAGMA integrity_check")
            result = cursor.fetchone()[0]
            conn.close()
            
            if result == "ok":
                return True, f"Database: {db_size_mb:.1f}MB (Integrity OK) ✅"
            return False, f"Database corrupted: {result} ❌"
        except Exception as e:
            return False, f"Database error: {e} ❌"
    
    def check_logs_directory(self) -> Tuple[bool, str]:
        """Check logs directory"""
        if not os.path.exists('logs'):
            os.makedirs('logs', exist_ok=True)
        
        try:
            test_file = 'logs/.write_test'
            Path(test_file).touch()
            Path(test_file).unlink()
            
            log_files = len(list(Path('logs').glob('*.log')))
            return True, f"Logs directory: {log_files} log files ✅"
        except Exception as e:
            return False, f"Cannot write to logs: {e} ❌"
    
    def check_configuration(self) -> Tuple[bool, str]:
        """Check configuration validity"""
        try:
            with open('config.json') as f:
                config = json.load(f)
            
            required_keys = ['broker', 'assets', 'timeframes', 'ml_settings']
            missing = [k for k in required_keys if k not in config]
            
            if not missing:
                assets_count = len(config.get('assets', []))
                return True, f"Config valid: {assets_count} assets, timeframes {config.get('timeframes')} ✅"
            return False, f"Config missing keys: {missing} ❌"
        except json.JSONDecodeError:
            return False, "config.json has JSON errors ❌"
        except FileNotFoundError:
            return False, "config.json not found ❌"
        except Exception as e:
            return False, f"Config error: {e} ❌"
    
    def check_dependencies(self) -> Tuple[bool, str]:
        """Check required Python packages"""
        required = {
            'playwright': 'playwright',
            'pandas': 'pandas',
            'numpy': 'numpy',
            'sklearn': 'scikit-learn',
            'flask': 'flask',
            'requests': 'requests'
        }
        
        missing = []
        for import_name, package_name in required.items():
            try:
                __import__(import_name)
            except ImportError:
                missing.append(package_name)
        
        if not missing:
            return True, f"All {len(required)} required packages installed ✅"
        
        return False, f"Missing packages: {', '.join(missing)} ❌"
    
    def check_market_data_service(self) -> Tuple[bool, str]:
        """Check MarketDataService integration"""
        try:
            from market_data_service import MarketDataService
            from data_interceptor import DataInterceptor, WebSocketInterceptor
            
            mds = MarketDataService()
            
            if hasattr(mds, 'interceptor') and hasattr(mds, 'ws_listener'):
                return True, "MarketDataService properly initialized ✅"
            return False, "MarketDataService missing components ❌"
        except ImportError as e:
            return False, f"Cannot import MarketDataService: {e} ❌"
        except Exception as e:
            return False, f"MarketDataService error: {e} ❌"
    
    def check_broker_capture(self) -> Tuple[bool, str]:
        """Check BrokerCapture integration"""
        try:
            from broker_capture import BrokerCapture
            
            bc = BrokerCapture()
            if hasattr(bc, 'market_data_service'):
                return True, "BrokerCapture has MarketDataService integration ✅"
            return False, "BrokerCapture missing MarketDataService ❌"
        except ImportError as e:
            return False, f"Cannot import BrokerCapture: {e} ❌"
        except Exception as e:
            return False, f"BrokerCapture error: {e} ❌"
    
    def check_network_connectivity(self) -> Tuple[bool, str]:
        """Check network connectivity"""
        try:
            import socket
            socket.create_connection(("1.1.1.1", 443), timeout=2)
            return True, "Internet connection: Online ✅"
        except (socket.timeout, socket.error):
            return False, "Internet connection: Offline or slow ❌"
        except Exception as e:
            return False, f"Network error: {e} ❌"
    
    def check_telegram_connectivity(self) -> Tuple[bool, str]:
        """Check Telegram connectivity if configured"""
        try:
            with open('.env') as f:
                env_content = f.read()
                if 'TELEGRAM_TOKEN' not in env_content:
                    return True, "Telegram not configured (optional) ℹ️"
            
            import requests
            result = requests.get('https://api.telegram.org/', timeout=3)
            if result.status_code:
                return True, "Telegram API reachable ✅"
            return False, "Telegram API unreachable ❌"
        except FileNotFoundError:
            return True, ".env not found (optional) ℹ️"
        except requests.RequestException:
            return False, "Cannot reach Telegram API ❌"
        except Exception as e:
            return False, f"Telegram check error: {e} ⚠️"
    
    def run_all_checks(self) -> None:
        """Run all health checks"""
        checks_to_run = [
            ("Python Version", self.check_python_version),
            ("Required Files", self.check_required_files),
            ("Chrome Process", self.check_chrome_process),
            ("Disk Space", self.check_disk_space),
            ("Memory Usage", self.check_memory),
            ("CPU Usage", self.check_cpu),
            ("Database", self.check_database),
            ("Logs Directory", self.check_logs_directory),
            ("Configuration", self.check_configuration),
            ("Dependencies", self.check_dependencies),
            ("MarketDataService", self.check_market_data_service),
            ("BrokerCapture", self.check_broker_capture),
            ("Network", self.check_network_connectivity),
            ("Telegram API", self.check_telegram_connectivity),
        ]
        
        for check_name, check_func in checks_to_run:
            try:
                result, message = check_func()
                self.checks.append((check_name, result, message))
                
                if "❌" in message:
                    self.errors.append(message)
                elif "⚠️" in message:
                    self.warnings.append(message)
            except Exception as e:
                self.checks.append((check_name, False, f"{check_name} failed: {e} ❌"))
                self.errors.append(f"{check_name}: {e}")
    
    def print_report(self) -> None:
        """Print health report"""
        print("\n" + "="*70)
        print("🏥 SYSTEM HEALTH MONITOR - TRADING BOT")
        print("="*70 + "\n")
        
        # Print individual checks
        for check_name, result, message in self.checks:
            status = "✅" if result else "❌"
            print(f"{status} {check_name:25} {message}")
        
        # Summary
        passed = sum(1 for _, result, _ in self.checks if result)
        total = len(self.checks)
        
        print("\n" + "="*70)
        print(f"📊 SUMMARY: {passed}/{total} checks passed")
        print("="*70 + "\n")
        
        if self.warnings:
            print("⚠️ WARNINGS:")
            for warning in self.warnings:
                print(f"   - {warning}")
            print()
        
        if self.errors:
            print("❌ ERRORS:")
            for error in self.errors:
                print(f"   - {error}")
            print()
            print("⚙️ RECOMMENDATIONS:")
            print("   1. Fix the errors above before running the bot")
            print("   2. See OPERATION_GUIDE.md for detailed instructions")
            print("   3. See ADVANCED_TROUBLESHOOTING.md for complex issues")
        else:
            print("✅ SYSTEM READY! All checks passed.")
            print("\n🚀 To start the trading bot:")
            print("   1. Ensure Chrome is running: chrome.exe --remote-debugging-port=9222")
            print("   2. Run: python main.py")
            print("   3. Or use: powershell -ExecutionPolicy Bypass -File start_bot.ps1")
        
        print("\n📊 PERFORMANCE METRICS:")
        print(f"   - Python Version: {sys.version.split()[0]}")
        print(f"   - Current Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"   - Check Duration: {(datetime.now() - self.start_time).total_seconds():.2f}s")
        print("\n" + "="*70 + "\n")
    
    def save_report(self, filename: str = "health_report.json") -> None:
        """Save health report to JSON"""
        report = {
            'timestamp': datetime.now().isoformat(),
            'passed': sum(1 for _, result, _ in self.checks if result),
            'total': len(self.checks),
            'checks': [
                {
                    'name': name,
                    'passed': result,
                    'message': message
                }
                for name, result, message in self.checks
            ],
            'warnings': self.warnings,
            'errors': self.errors
        }
        
        with open(filename, 'w') as f:
            json.dump(report, f, indent=2)
        
        print(f"✅ Health report saved to {filename}")

def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(description="Trading Bot System Health Monitor")
    parser.add_argument('--save', action='store_true', help='Save report to JSON file')
    parser.add_argument('--continuous', action='store_true', help='Run monitoring continuously')
    parser.add_argument('--interval', type=int, default=60, help='Interval between checks (seconds)')
    
    args = parser.parse_args()
    
    if args.continuous:
        print("🔄 Continuous monitoring mode (press Ctrl+C to stop)")
        iteration = 0
        try:
            while True:
                iteration += 1
                print(f"\n\n📍 Iteration {iteration} - {datetime.now().strftime('%H:%M:%S')}")
                
                monitor = HealthMonitor()
                monitor.run_all_checks()
                monitor.print_report()
                
                if args.save:
                    monitor.save_report(f"health_report_{iteration}.json")
                
                print(f"Waiting {args.interval}s until next check...")
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print("\n\n👋 Monitoring stopped.")
    else:
        monitor = HealthMonitor()
        monitor.run_all_checks()
        monitor.print_report()
        
        if args.save:
            monitor.save_report()

if __name__ == "__main__":
    main()