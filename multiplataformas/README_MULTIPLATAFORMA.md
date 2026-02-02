# ARGENTUM - Soluciones Multiplataforma

## 📦 Contenidos

```
multiplataformas/
├── run_argentum.bat                    # Launcher para Windows
├── run_argentum.sh                     # Launcher para Linux/macOS  
├── start_argentum.py                   # Universal launcher (auto-detección)
├── Dockerfile.universal                # Imagen Docker optimizada
├── docker-compose.universal.yml        # Docker Compose multiplataforma
├── INSTALACION_MULTIPLATAFORMA.txt     # Guía de instalación
└── README_MULTIPLATAFORMA.md          # Este archivo
```

## 🚀 Inicio Rápido

### Windows
```batch
multiplataformas\run_argentum.bat
```

### Linux/macOS
```bash
bash multiplataformas/run_argentum.sh
```

### Cualquier plataforma
```bash
python multiplataformas/start_argentum.py
```

### Docker (Todas las plataformas)
```bash
cd multiplataformas
docker-compose -f docker-compose.universal.yml up -d
```

## ✅ Características

- **Auto-detección**: Detecta automáticamente tu sistema operativo
- **Virtual Environment**: Crea e instala dependencias automáticamente
- **Sin conflictos**: Aislado de otras aplicaciones Python
- **Docker-ready**: Soporte completo para Docker
- **Multi-arquitectura**: Funciona en x86, x64, ARM (Raspberry Pi)
- **Cross-platform**: Windows, Linux, macOS con el mismo código

## 📋 Requisitos

### Instalación Directa
- Python 3.11+ 
- pip/pip3
- ~500 MB disco para dependencias

### Docker
- Docker Desktop (Windows/macOS)
- Docker Engine (Linux)
- ~1 GB para imagen

## 🎯 Scripts Explicados

### `start_argentum.py` (Recomendado)
Launcher universal que:
1. Detecta tu SO (Windows/Linux/macOS)
2. Verifica Python 3.11+
3. Crea virtual environment
4. Instala dependencias
5. Verifica integración
6. Ofrece Docker si está disponible
7. Inicia ARGENTUM

**Uso:**
```bash
python multiplataformas/start_argentum.py
```

### `run_argentum.bat` (Windows)
Script batch optimizado para Windows que:
- Detecta Python automáticamente
- Crea venv si no existe
- Instala/actualiza dependencias
- Verifica integración
- Inicia el bot

**Uso:**
```batch
multiplataformas\run_argentum.bat
```

### `run_argentum.sh` (Linux/macOS)
Script shell para sistemas Unix-like que:
- Detecta Python 3
- Crea venv si no existe
- Instala/actualiza dependencias
- Verifica integración
- Inicia el bot

**Uso:**
```bash
bash multiplataformas/run_argentum.sh
# O si está en PATH:
./multiplataformas/run_argentum.sh
```

### `Dockerfile.universal`
Imagen Docker optimizada que:
- Usa Python 3.11 slim
- Instala dependencias optimizadas
- Soporta múltiples arquitecturas
- Incluye health checks
- Minimal ~500MB

### `docker-compose.universal.yml`
Compose file que:
- Define servicio ARGENTUM
- Mapea puertos y volúmenes
- Configura health checks
- Logging automático
- Variables de entorno

## 🌍 Compatibilidad

| SO | Versión | Python | Estado | 
|---|---------|--------|--------|
| Windows | 10/11 | 3.11+ | ✅ Soportado |
| Windows | 7/8 | 3.11+ | ⚠️ Limitado |
| Ubuntu | 20.04+ | 3.11+ | ✅ Soportado |
| Debian | 11+ | 3.11+ | ✅ Soportado |
| CentOS | 8+ | 3.11+ | ✅ Soportado |
| Fedora | 37+ | 3.11+ | ✅ Soportado |
| macOS | 12+ (Intel) | 3.11+ | ✅ Soportado |
| macOS | 11+ (Apple Silicon) | 3.11+ | ✅ Soportado |
| Docker | Cualquiera | 3.11 | ✅ Soportado |

## 📚 Arquitecturas Soportadas

- **x86_64** (Intel/AMD 64-bit)
- **arm64** (Apple Silicon, ARM servers)
- **armv7** (Raspberry Pi 3/4)

Docker construye automáticamente para tu arquitectura.

## 🔧 Troubleshooting

### "Python not found"
```bash
# Windows
python --version
# Si no funciona, reinstala desde https://www.python.org/downloads/

# Linux (Ubuntu/Debian)
sudo apt-get install python3.11 python3-pip

# macOS
brew install python@3.11
```

### "Port 5000 in use"
```bash
# Opción 1: Cambiar puerto en config.json
"port": 5001

# Opción 2: Encontrar proceso que usa el puerto
# Windows
netstat -ano | findstr :5000

# Linux/macOS
lsof -i :5000
kill -9 <PID>
```

### "ModuleNotFoundError"
```bash
# Windows
python -m pip install -r requirements.txt

# Linux/macOS
pip3 install -r requirements.txt

# O activar venv primero:
source venv/bin/activate  # Linux/macOS
venv\Scripts\activate     # Windows
pip install -r requirements.txt
```

### "Docker daemon not running"
```bash
# Windows/macOS: Abre Docker Desktop

# Linux
sudo systemctl start docker
docker ps  # Verifica que funciona
```

## 📝 Configuración

Edita `../config.json` para personalizar:

```json
{
  "bot_name": "ARGENTUM",
  "web_server": {
    "host": "localhost",
    "port": 5000
  },
  "operation_modes": {
    "default_mode": "MONITOR",
    "hybrid_confidence_threshold": 0.70
  },
  "risk_management": {
    "total_capital": 10000,
    "max_risk_per_trade": 0.02,
    "max_daily_loss": 0.05
  }
}
```

## 🐳 Uso Docker Avanzado

### Construir imagen
```bash
cd multiplataformas
docker build -f Dockerfile.universal -t argentum:latest .
```

### Ejecutar sin compose
```bash
docker run -d \
  --name argentum \
  -p 5000:5000 \
  -v $(pwd)/bot_models:/app/bot_models \
  -v $(pwd)/logs:/app/logs \
  -v $(pwd)/config.json:/app/config.json \
  argentum:latest
```

### Ver logs
```bash
docker logs -f argentum
```

### Acceso remoto (no seguro)
```bash
docker run -d \
  --name argentum \
  -p 0.0.0.0:5000:5000 \
  -v $(pwd)/bot_models:/app/bot_models \
  -v $(pwd)/logs:/app/logs \
  -v $(pwd)/config.json:/app/config.json \
  argentum:latest
```

## 🔐 Producción

Para producción:

1. **Usa Docker** para consistencia cross-platform
2. **Configura reverse proxy** (nginx, Apache)
3. **Activa SSL/TLS** (Let's Encrypt)
4. **Limita acceso por IP** (firewall)
5. **Monitorea logs** regularmente
6. **Haz backups** de `bot_models/`

## 📊 Performance

| Componente | Windows | Linux | macOS |
|-----------|---------|-------|-------|
| Tiempo inicio | 10-15s | 8-12s | 12-18s |
| CPU (idle) | ~2% | ~1% | ~1% |
| Memoria | 150-200MB | 120-150MB | 150-180MB |
| Interfaz web | <100ms | <50ms | <100ms |

Docker típicamente es 5-10% más lento pero más estable.

## 🎯 Selecciona tu método

| Caso | Recomendación | Razón |
|------|---|---|
| Desarrollo local | `start_argentum.py` | Fácil de actualizar |
| Testing | Cualquiera | Todos funcionan igual |
| Producción Windows | Docker | Consistencia |
| Producción Linux | Docker | Escalabilidad |
| Cloud (AWS/Azure) | Docker | Deployment automático |
| Raspberry Pi | Native + Python | Docker muy lento |
| Multi-server | Docker | Replicación fácil |

## ❓ Preguntas Frecuentes

**P: ¿Funciona en Raspberry Pi?**
R: Sí, pero RL/LSTM serán lentos. Recomendamos Python nativo, no Docker.

**P: ¿Puedo ejecutar dos instancias?**
R: Sí, en puertos diferentes. Edita config.json de cada una.

**P: ¿Es seguro para producción?**
R: Sí si usas Docker + reverse proxy + firewall + SSL.

**P: ¿Cómo hago deploy en cloud?**
R: Publica Dockerfile a ECR/DockerHub, deploya en ECS/AKS/GKE.

**P: ¿Actualizo desde GUI?**
R: No aún, pero puedes actualizar código y reiniciar.

## 📞 Soporte

Lee primero: `INSTALACION_MULTIPLATAFORMA.txt`

Ver logs:
```bash
tail -f ../logs/argentum.log        # Linux/macOS
type ..\logs\argentum.log          # Windows
docker logs -f argentum             # Docker
```

Verifica integración:
```bash
python ../quick_integration_check.py
python ../test_argentum_complete.py
```

---

**ARGENTUM está listo para cualquier plataforma** 🚀
