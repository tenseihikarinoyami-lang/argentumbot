#!/usr/bin/env python3
"""
ARGENTUM - Universal Multi-platform Starter
Detects OS and launches the appropriate runner
"""

import sys
import os
import subprocess
import platform
from pathlib import Path


class UniversalStarter:
    def __init__(self):
        self.system = platform.system()
        self.machine = platform.machine()
        self.project_root = Path(__file__).parent.parent.absolute()
        
    def print_banner(self):
        print("\n" + "="*80)
        print("ARGENTUM - Universal Trading Bot Launcher")
        print("="*80)
        print(f"Platform: {self.system} ({self.machine})")
        print(f"Python: {sys.version.split()[0]}")
        print(f"Project Root: {self.project_root}")
        print("="*80 + "\n")
    
    def check_requirements(self):
        """Check if all requirements are met"""
        print("[INFO] Checking system requirements...")
        
        # Check Python version
        if sys.version_info < (3, 11):
            print(f"[ERROR] Python 3.11+ required (found {sys.version_info.major}.{sys.version_info.minor})")
            return False
        
        # Check project root exists
        if not self.project_root.exists():
            print(f"[ERROR] Project root not found: {self.project_root}")
            return False
        
        # Check config.json exists
        config_file = self.project_root / "config.json"
        if not config_file.exists():
            print(f"[ERROR] config.json not found at {config_file}")
            return False
        
        # Check run_argentum.py exists
        main_script = self.project_root / "run_argentum.py"
        if not main_script.exists():
            print(f"[ERROR] run_argentum.py not found at {main_script}")
            return False
        
        print("[OK] All requirements met\n")
        return True
    
    def start_windows(self):
        """Start on Windows using batch file"""
        print("[INFO] Windows platform detected")
        print("[INFO] Starting ARGENTUM via batch launcher...\n")
        
        batch_file = self.project_root / "multiplataformas" / "run_argentum.bat"
        
        if not batch_file.exists():
            print("[INFO] Batch file not found, using direct Python execution...")
            self.start_direct()
            return
        
        try:
            subprocess.run(str(batch_file), shell=True, check=False)
        except Exception as e:
            print(f"[ERROR] Failed to start batch: {e}")
            print("[INFO] Falling back to direct Python execution...")
            self.start_direct()
    
    def start_linux_mac(self):
        """Start on Linux/Mac using shell script"""
        print(f"[INFO] {self.system} platform detected")
        print("[INFO] Starting ARGENTUM via shell launcher...\n")
        
        shell_script = self.project_root / "multiplataformas" / "run_argentum.sh"
        
        if not shell_script.exists():
            print("[INFO] Shell script not found, using direct Python execution...")
            self.start_direct()
            return
        
        try:
            # Make executable
            os.chmod(shell_script, 0o755)
            subprocess.run(["/bin/bash", str(shell_script)], check=False)
        except Exception as e:
            print(f"[ERROR] Failed to start shell script: {e}")
            print("[INFO] Falling back to direct Python execution...")
            self.start_direct()
    
    def start_direct(self):
        """Start directly using Python"""
        print("[INFO] Starting ARGENTUM directly via Python...")
        print("[INFO] (Virtual environment setup may be required)\n")
        
        main_script = self.project_root / "run_argentum.py"
        
        try:
            subprocess.run([sys.executable, str(main_script)], check=False)
        except Exception as e:
            print(f"[ERROR] Failed to start bot: {e}")
            sys.exit(1)
    
    def start_docker(self):
        """Start using Docker"""
        print("[INFO] Starting ARGENTUM via Docker...")
        
        docker_compose = self.project_root / "docker-compose.yml"
        
        if not docker_compose.exists():
            print(f"[ERROR] docker-compose.yml not found")
            return False
        
        try:
            print("[INFO] Building Docker image...")
            subprocess.run(
                ["docker-compose", "up", "-d"],
                cwd=str(self.project_root),
                check=False
            )
            print("\n[OK] ARGENTUM started in Docker")
            print("[INFO] Access dashboard at: http://localhost:5000")
            return True
        except Exception as e:
            print(f"[ERROR] Docker startup failed: {e}")
            return False
    
    def run(self):
        """Main execution"""
        self.print_banner()
        
        if not self.check_requirements():
            print("[ERROR] System requirements not met")
            sys.exit(1)
        
        # Try Docker first if available
        try:
            result = subprocess.run(
                ["docker", "--version"],
                capture_output=True,
                timeout=2
            )
            if result.returncode == 0:
                print("[INFO] Docker detected")
                choice = input("Start with Docker? (y/n): ").strip().lower()
                if choice == 'y':
                    if self.start_docker():
                        return
                    print("[INFO] Falling back to native execution...")
        except Exception:
            pass
        
        # Start native
        if self.system == "Windows":
            self.start_windows()
        elif self.system in ["Linux", "Darwin"]:
            self.start_linux_mac()
        else:
            print(f"[WARNING] Unknown platform: {self.system}")
            self.start_direct()


def main():
    starter = UniversalStarter()
    starter.run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n[INFO] Shutdown requested")
        sys.exit(0)
    except Exception as e:
        print(f"[ERROR] Unexpected error: {e}")
        sys.exit(1)
