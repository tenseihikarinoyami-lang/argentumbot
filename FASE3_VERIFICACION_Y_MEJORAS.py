"""
FASE 3: Verificacion y Mejoras - Escalabilidad y Despliegue en la Nube
Requisitos del ROADMAP:
1. Contenerizacion Docker (parcial)
2. API REST robusta con separacion backend/frontend
3. Health checks y monitoreo integrado
4. Configuracion para VPS deployment
5. Seguridad y logging estructurado
"""

import subprocess
import json
import sys
import os
from pathlib import Path
from typing import Dict, List, Tuple

class Phase3Verification:
    def __init__(self):
        self.workspace = Path("c:/Users/usuario/Documents/2")
        self.results = {}
        self.improvements = []
    
    def check_docker_setup(self) -> Tuple[bool, List[str]]:
        """Verifica que Docker este correctamente configurado."""
        issues = []
        
        dockerfile = self.workspace / "Dockerfile"
        docker_compose = self.workspace / "docker-compose.yml"
        
        if not dockerfile.exists():
            issues.append("[FAIL] Dockerfile no encontrado")
        else:
            print("[OK] Dockerfile existe")
        
        if not docker_compose.exists():
            issues.append("[FAIL] docker-compose.yml no encontrado")
        else:
            print("[OK] docker-compose.yml existe")
        
        # Verificar que Docker esta instalado
        try:
            result = subprocess.run(["docker", "--version"], capture_output=True, text=True)
            print(f"[OK] Docker disponible: {result.stdout.strip()}")
        except FileNotFoundError:
            issues.append("[WARN] Docker no instalado en el sistema")
        
        return len(issues) == 0, issues
    
    def check_api_robustness(self) -> Tuple[bool, List[str]]:
        """Verifica que la API esta separada del frontend."""
        issues = []
        
        main_py = self.workspace / "main.py"
        web_interface = self.workspace / "web_interface.py"
        web_interface_v2 = self.workspace / "web_interface_v2.py"
        
        if not main_py.exists():
            issues.append("[FAIL] main.py no encontrado")
        else:
            try:
                with open(main_py, encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    if "run_server" in content:
                        print("[OK] main.py integra API")
            except Exception:
                print("[WARN] No se pudo leer main.py")
        
        if not web_interface.exists():
            issues.append("[FAIL] web_interface.py no encontrado")
        else:
            print("[OK] web_interface.py existe")
        
        if not web_interface_v2.exists():
            print("[WARN] web_interface_v2.py no existe aun (sera creado en Fase 1)")
        
        return len(issues) == 0, issues
    
    def check_health_monitoring(self) -> Tuple[bool, List[str]]:
        """Verifica que existan health checks y monitoreo."""
        issues = []
        
        prometheus_config = self.workspace / "prometheus.yml"
        if prometheus_config.exists():
            print("[OK] Prometheus configurado")
        else:
            issues.append("[WARN] prometheus.yml no encontrado (opcional)")
        
        # Buscar endpoints de health en main.py
        main_py = self.workspace / "main.py"
        if main_py.exists():
            try:
                with open(main_py, encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    if "/health" in content or "healthcheck" in content.lower():
                        print("[OK] Health checks implementados")
                    else:
                        issues.append("[FAIL] Health checks no implementados en main.py")
            except Exception:
                print("[WARN] No se pudo leer main.py para health checks")
        
        return len(issues) == 0, issues
    
    def check_security(self) -> Tuple[bool, List[str]]:
        """Verifica medidas de seguridad."""
        issues = []
        
        # Verificar Dockerfile: uso de non-root user
        dockerfile = self.workspace / "Dockerfile"
        if dockerfile.exists():
            try:
                with open(dockerfile, encoding='utf-8', errors='ignore') as f:
                    content = f.read()
                    if "useradd" in content:
                        print("[OK] Non-root user en Dockerfile")
                    else:
                        issues.append("[FAIL] Dockerfile debe usar non-root user")
                    
                    if "HEALTHCHECK" in content:
                        print("[OK] Health check en Dockerfile")
                    else:
                        issues.append("[WARN] HEALTHCHECK en Dockerfile recomendado")
            except Exception:
                print("[WARN] No se pudo leer Dockerfile")
        
        # Verificar .env y variables sensibles
        env_example = self.workspace / ".env.example"
        if env_example.exists():
            print("[OK] .env.example existe")
        else:
            issues.append("[WARN] .env.example no existe")
        
        return len(issues) == 0, issues
    
    def run_all_checks(self):
        """Ejecuta todas las verificaciones."""
        print("\n" + "="*80)
        print("[FASE 3] VERIFICACION DE ESCALABILIDAD Y DESPLIEGUE EN LA NUBE")
        print("="*80 + "\n")
        
        print("[1] Verificando Docker Setup...")
        docker_ok, docker_issues = self.check_docker_setup()
        self.results["Docker Setup"] = docker_ok
        if docker_issues:
            for issue in docker_issues:
                print(f"  {issue}")
        
        print("\n[2] Verificando API Robustness...")
        api_ok, api_issues = self.check_api_robustness()
        self.results["API Setup"] = api_ok
        if api_issues:
            for issue in api_issues:
                print(f"  {issue}")
        
        print("\n[3] Verificando Health Monitoring...")
        health_ok, health_issues = self.check_health_monitoring()
        self.results["Health Monitoring"] = health_ok
        if health_issues:
            for issue in health_issues:
                print(f"  {issue}")
        
        print("\n[4] Verificando Security...")
        security_ok, security_issues = self.check_security()
        self.results["Security"] = security_ok
        if security_issues:
            for issue in security_issues:
                print(f"  {issue}")
        
        # Resumen
        print("\n" + "="*80)
        print("RESUMEN DE VERIFICACION")
        print("="*80)
        
        total = len(self.results)
        passed = sum(1 for v in self.results.values() if v)
        
        for area, status in self.results.items():
            status_icon = "[OK]" if status else "[FAIL]"
            print(f"{status_icon} {area}")
        
        print(f"\nResultado: {passed}/{total} areas pasaron")
        
        if passed == total:
            print("\n[OK] FASE 3: Infraestructura lista para mejoras")
        else:
            print("\n[WARN] Hay areas que necesitan mejoras")
        
        return passed == total

if __name__ == "__main__":
    verifier = Phase3Verification()
    success = verifier.run_all_checks()
    sys.exit(0 if success else 1)
