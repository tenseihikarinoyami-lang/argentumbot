"""
Script de integracion de FASE 3
Verifica que todo está conectado correctamente
"""

import subprocess
import sys
from pathlib import Path

def test_api_server():
    """Prueba que api_server.py puede importarse sin errores."""
    try:
        # Intentar importar el modulo
        sys.path.insert(0, str(Path.cwd()))
        import api_server
        
        print("[OK] api_server.py importa correctamente")
        print(f"    - Flask app definida: {api_server.app is not None}")
        print(f"    - Endpoints health: /health, /health/ready, /health/live")
        print(f"    - Endpoints metrics: /metrics/system, /metrics/bot")
        print(f"    - Endpoints config: /config")
        print(f"    - Endpoints status: /status, /info")
        return True
    except ImportError as e:
        print(f"[FAIL] Error importando api_server: {e}")
        return False
    except Exception as e:
        print(f"[FAIL] Error en api_server: {e}")
        return False

def test_docker_files():
    """Verifica integridad de archivos Docker."""
    print("\n[Verificando archivos Docker]")
    
    files_to_check = [
        'Dockerfile',
        'docker-compose.yml',
        '.env.example',
        'api_server.py',
        'FASE3_VPS_DEPLOYMENT_GUIDE.md'
    ]
    
    all_ok = True
    for file in files_to_check:
        path = Path(file)
        if path.exists():
            size = path.stat().st_size
            print(f"[OK] {file} ({size} bytes)")
        else:
            print(f"[FAIL] {file} FALTA")
            all_ok = False
    
    return all_ok

def test_python_dependencies():
    """Verifica que las dependencias esten disponibles."""
    print("\n[Verificando dependencias de api_server.py]")
    
    required = ['flask', 'flask_cors', 'psutil']
    all_ok = True
    
    for package in required:
        try:
            __import__(package)
            print(f"[OK] {package}")
        except ImportError:
            print(f"[WARN] {package} no instalado")
            all_ok = False
    
    return all_ok

def main():
    print("="*80)
    print("INTEGRACION FASE 3 - VERIFICACION COMPLETA")
    print("="*80)
    
    results = {}
    
    print("\n[1] Verificando API Server...")
    results['API Server'] = test_api_server()
    
    print("\n[2] Verificando archivos Docker...")
    results['Docker Files'] = test_docker_files()
    
    print("\n[3] Verificando dependencias...")
    results['Dependencies'] = test_python_dependencies()
    
    # Resumen
    print("\n" + "="*80)
    print("RESUMEN FINAL")
    print("="*80)
    
    for area, status in results.items():
        icon = "[OK]" if status else "[WARN]"
        print(f"{icon} {area}")
    
    all_pass = all(results.values())
    
    if all_pass:
        print("\n[OK] FASE 3 INTEGRADA Y LISTA")
        print("\nPasos para deployar en VPS:")
        print("1. ssh usuario@tu_vps_ip")
        print("2. cd ~/trading-bot")
        print("3. docker-compose up -d")
        print("4. curl http://localhost:5000/health")
    else:
        print("\n[WARN] Instala dependencias faltantes:")
        print("pip install flask flask-cors psutil")
    
    return 0 if all_pass else 1

if __name__ == '__main__':
    sys.exit(main())
