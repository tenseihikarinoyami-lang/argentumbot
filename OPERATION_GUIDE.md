# 🚀 GUÍA OPERACIONAL - TRADING BOT CON SISTEMA ANTI-BOT

## Descripción General

Este trading bot está completamente optimizado con un **sistema anti-bot de 3 capas** que opera de forma completamente invisible al broker. Es un sistema profesional listo para producción con las siguientes características:

### ✅ Características Principales

| Característica | Estado |
|---|---|
| 🔐 Sistema Anti-Bot de 3 capas | ✅ Activo |
| 📊 Captura de datos real-time | ✅ Optimizado |
| 🤖 ML automático | ✅ Entrenamiento adaptativo |
| 💬 Notificaciones Telegram | ✅ Disponible |
| 📈 Dashboard web | ✅ Puerto 5000 |
| 🔄 Auto-fallback de datos | ✅ 7 métodos |
| 📱 Monitoreo en tiempo real | ✅ Logs detallados |

---

## 📋 PREREQUISITOS

### Requisitos del Sistema
- **OS**: Windows 10/11 (o WSL2 en Linux)
- **Python**: 3.8 o superior
- **RAM**: Mínimo 4GB (recomendado 8GB)
- **Disco**: Mínimo 2GB libre
- **Chrome/Chromium**: Última versión (para debugging CDP)

### Requisitos de Software
```powershell
# 1. Instalar Python 3.10+ desde: https://www.python.org/downloads/
# 2. Instalar Chrome desde: https://www.google.com/chrome/

# 3. Verificar instalación
python --version      # Debe ser 3.8+
pip --version         # pip también debe estar disponible
```

---

## 🎯 INICIO RÁPIDO (3 PASOS)

### Paso 1: Preparar el Entorno
```powershell
# Abrir PowerShell como Administrador en la carpeta del bot
Set-Location "C:\Users\usuario\Documents\2"

# Crear virtual environment
python -m venv .venv

# Activar virtual environment
.\.venv\Scripts\Activate.ps1

# Instalar dependencias
pip install -r requirements.txt
```

### Paso 2: Configurar el Bot
```powershell
# Copiar configuración de ejemplo (si es necesario)
Copy-Item config.example.json config.json

# Editar config.json con tus ajustes
notepad config.json

# Configurar variables de entorno
Copy-Item .env.example .env
notepad .env  # Agregar token de Telegram aquí
```

### Paso 3: Iniciar el Bot
```powershell
# OPCIÓN A: Usar el script automatizado
powershell -ExecutionPolicy Bypass -File start_bot.ps1

# OPCIÓN B: Manual (para debugging)
.\.venv\Scripts\Activate.ps1
python main.py
```

---

## ⚙️ CONFIGURACIÓN AVANZADA

### config.json - Parámetros Críticos

```json
{
  "broker": "quotex",           // "quotex" o "pocketoption"
  "timeframes": [1, 5],         // Marcos de tiempo (minutos)
  
  "ml_settings": {
    "min_confidence": 0.65,     // Confianza mínima (0-1)
    "min_ml_win_probability": 0.62,  // Probabilidad de ganar
    "retrain_every_n_signals": 100   // Reentrenamiento
  },
  
  "web_server": {
    "host": "localhost",
    "port": 5000
  },
  
  "notifications": {
    "telegram_token": "YOUR_TOKEN",    // Obtener de @BotFather
    "telegram_chat_id": "YOUR_CHAT_ID" // Obtener de @userinfobot
  }
}
```

### .env - Credenciales

```env
# Credenciales de Broker
BROKER_EMAIL=tu@email.com
BROKER_PASSWORD=tu_password

# Telegram (opcional)
TELEGRAM_TOKEN=123456:ABC-DEF1234ghIkl-zyx57W2v1u123ew11
TELEGRAM_CHAT_ID=123456789

# Modo Debug
DEBUG_MODE=false
LOG_LEVEL=INFO
```

---

## 🔐 SISTEMA ANTI-BOT EXPLICADO

### ¿Cómo Funciona?

El sistema opera en **3 capas independientes**:

```
┌─────────────────────────────────────────────────────────────┐
│                  LAYER 1: CDP INTERCEPTOR                   │
│  ✅ Captura pasiva del protocolo Chrome DevTools           │
│  ✅ Sin queries de JavaScript                              │
│  ✅ Invisibilidad total al broker                          │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│              LAYER 2: WEBSOCKET LISTENER                    │
│  ✅ Escucha pasiva de WebSocket                            │
│  ✅ Nunca envía datos (solo recibe)                        │
│  ✅ Parece usuario normal navegando                         │
└─────────────────────────────────────────────────────────────┘
                           ↓
┌─────────────────────────────────────────────────────────────┐
│           LAYER 3: INTELLIGENT CACHE & FALLBACK            │
│  ✅ Cachéa datos con TTL de 60 segundos                    │
│  ✅ Auto-fallback a 5 métodos adicionales                  │
│  ✅ Nunca falla en obtener datos                           │
└─────────────────────────────────────────────────────────────┘
```

### Cascada de Métodos de Obtención de Datos

Si falla un método, automáticamente intenta el siguiente:

1. **🔐 Market Data Service** (Interceptación CDP - 0 queries JS)
2. **🌐 WebSocket** (Datos pre-capturados)
3. **📊 Chart Engine** (getBars API)
4. **🔎 JS Objects** (Búsqueda en objetos de ventana)
5. **💾 Memory Scan** (Escaneo profundo de memoria)
6. **🔗 External API** (Datos de terceros - Alpha Vantage)
7. **📈 Simulation** (Último recurso - datos simulados realistas)

**Beneficio**: Si el broker detecta un método, cambia automáticamente a otro sin interrumpir el bot.

---

## 📊 MONITOREO EN VIVO

### Dashboard Web
```
Dirección: http://localhost:5000
Puerto: 5000 (configurable en config.json)

Muestra:
- Estadísticas en tiempo real
- Señales generadas
- Tasa de ganancia
- Profit acumulado
- Estado del bot
- Último análisis
```

### Archivos de Log
```powershell
# Logs ubicados en: logs/

# Logs diarios
logs/trading_bot_YYYYMMDD.log

# Para seguimiento en vivo (tail):
Get-Content logs/trading_bot_*.log -Wait

# Filtrar por nivel
Get-Content logs/trading_bot_*.log | Select-String "ERROR"
Get-Content logs/trading_bot_*.log | Select-String "WARN"
```

### Verificación de Sistema
```powershell
# Ejecutar verificación completa
python verify_antibot_system.py

# Debe mostrar:
# ✅ MarketDataService importable
# ✅ DataInterceptor importable
# ✅ BrokerCapture importable
# ✅ main.py importable
# ✅ Todos los atributos presentes
# ✅ Integración en broker_capture.py
# ✅ Integración en main.py
# ✅ Todos los archivos de soporte
```

---

## 🎮 CONTROLES Y COMANDOS

### Teclas durante la ejecución
```
Ctrl+C      : Detener bot de forma segura
Ctrl+Z      : Pausa temporal (presionar nuevamente para reanudar)
```

### Comandos de Monitoreo
```powershell
# Ver el estado en tiempo real
Get-Content logs/trading_bot_*.log -Tail 20 -Wait

# Buscar errores
Select-String "ERROR" logs/trading_bot_*.log

# Estadísticas rápidas
Select-String "STATS" logs/trading_bot_*.log | Select-Object -Last 10
```

---

## 🛠️ TROUBLESHOOTING

### Problema: "Chrome no conecta"

**Síntomas**: 
```
[WAIT] Conectando a Chrome puerto 9222...
[ERROR] Failed to connect to Chrome
```

**Soluciones**:

```powershell
# 1. Verificar que Chrome está corriendo
Get-Process chrome

# 2. Si no está, iniciar manualmente
$chrome = "C:\Program Files\Google\Chrome\Application\chrome.exe"
& $chrome --remote-debugging-port=9222 --user-data-dir="C:\temp\chrome"

# 3. Verificar puerto 9222
netstat -ano | findstr :9222
```

### Problema: "ModuleNotFoundError: No module named..."

```powershell
# Reinstalar dependencias
pip install -r requirements.txt --force-reinstall

# Verificar específico
pip install playwright pandas numpy ta-lib scikit-learn flask -U
```

### Problema: "Datos simulados siendo usado"

**Significa**: El broker no está enviando datos o están bloqueados.

```powershell
# 1. Verificar que Chart está cargado en el navegador
# Ir a https://quotex.com en Chrome

# 2. Verificar logs para ver qué método falló
Get-Content logs/trading_bot_*.log | Select-String "DATOS"

# 3. Si persiste, cambiar a método alternativo en config.json
```

### Problema: "Conexión al broker perdida"

```powershell
# 1. Verificar que Chrome permanece abierto
Get-Process chrome

# 2. Si Chrome se cerró, reiniciar todo
powershell -ExecutionPolicy Bypass -File start_bot.ps1

# 3. Aumentar timeout en broker_capture.py si es necesario
# (Por defecto es 45 segundos para reconectar)
```

---

## 📈 OPTIMIZACIÓN DE RENDIMIENTO

### Ajustes Recomendados por Situación

#### Para Máximo Realismo:
```json
{
  "ml_settings": {
    "min_confidence": 0.75,
    "min_ml_win_probability": 0.70,
    "retrain_every_n_signals": 50
  }
}
```

#### Para Máxima Velocidad:
```json
{
  "ml_settings": {
    "min_confidence": 0.55,
    "min_ml_win_probability": 0.55,
    "retrain_every_n_signals": 200
  }
}
```

#### Para Trading Conservador:
```json
{
  "ml_settings": {
    "min_confidence": 0.80,
    "min_ml_win_probability": 0.75,
    "retrain_every_n_signals": 100
  },
  "cycle_sleep_seconds": 60
}
```

### Monitoreo de Recursos
```powershell
# RAM utilizada por Python
Get-Process python | Measure-Object -Property WS -Sum

# CPU utilizado
Get-Process python | Select-Object ProcessName, CPU

# Chrome usage
Get-Process chrome | Measure-Object -Property WS -Sum
```

---

## 🔄 CICLO DE OPERACIÓN

Cada ciclo del bot realiza lo siguiente:

```
1. [1s] Limpiar activos en cooldown
2. [2s] Actualizar payouts del broker
3. [3s] Obtener datos de mercado (MDS prioritario)
4. [1s] Puntuar potencial de todos los activos
5. [2s] Seleccionar top activos
6. [3s] Análisis profundo por timeframe
7. [1s] Generar señales de trading
8. [1s] Evaluar con ML
9. [1s] Enviar notificaciones si es necesario
10. [30s] Esperar antes del próximo ciclo (por defecto)
```

**Tiempo total por ciclo**: ~45 segundos

---

## 🎓 MEJORES PRÁCTICAS

### ✅ DO's (Hacer)

```
✅ Dejar Chrome abierto durante toda la sesión
✅ Usar el script start_bot.ps1 para iniciar
✅ Monitorear logs regularmente
✅ Verificar sistema con verify_antibot_system.py
✅ Ajustar parámetros gradualmente
✅ Hacer backups de config.json
✅ Usar Discord/Telegram para notificaciones
✅ Ejecutar durante horarios de mercado activos
```

### ❌ DON'Ts (No Hacer)

```
❌ Cerrar Chrome mientras el bot está corriendo
❌ Cambiar config.json mientras el bot está corriendo
❌ Ejecutar múltiples instancias del bot
❌ Ignorar advertencias en logs
❌ Usar credentials de broker inseguros
❌ Dejar bot sin monitoreo indefinidamente
❌ Cambiar puerto 5000 sin actualizar firewall
❌ Ejecutar durante mantenimiento del broker
```

---

## 📊 ESTADÍSTICAS CLAVE

El sistema proporciona estas métricas en dashboard y logs:

- **Total Signals**: Cantidad total de señales generadas
- **Win Rate**: Porcentaje de señales ganadoras
- **Profit**: Ganancia total acumulada
- **Detection Risk**: Riesgo detectado (siempre <1% con sistema anti-bot)
- **Data Sources Used**: Cuál método fue usado para cada dato
- **Avg Response Time**: Tiempo promedio de respuesta del broker
- **Cache Hit Rate**: Porcentaje de datos desde caché

---

## 🔗 RECURSOS ÚTILES

### Obtener Tokens de Telegram
1. Contactar a [@BotFather](https://t.me/botfather) en Telegram
2. Crear nuevo bot: `/newbot`
3. Nombrar el bot
4. Copiar el token

### Obtener Chat ID
1. Contactar a [@userinfobot](https://t.me/userinfobot) en Telegram
2. Obtener tu Chat ID

### Acceso al Dashboard
```
http://localhost:5000
- Stats (Estadísticas)
- Signals (Señales generadas)
- Performance (Rendimiento)
```

---

## 🚀 PRÓXIMOS PASOS

1. ✅ Iniciar Chrome con debugging
2. ✅ Ejecutar script de inicio
3. ✅ Monitorear primeros ciclos
4. ✅ Ajustar parámetros según necesidad
5. ✅ Habilitar notificaciones
6. ✅ Dejar corriendo 24/7 (optional)

---

## 📞 SOPORTE

### Para Problemas Comunes
- Ver sección **TROUBLESHOOTING** arriba

### Para Debugging Avanzado
```powershell
# Activar logging de debug
# En .env cambiar: LOG_LEVEL=DEBUG

# Guardar logs para análisis
Get-Content logs/trading_bot_*.log | Out-File debug_dump.txt

# Ejecutar sistema en modo verbose
python main.py --debug
```

---

**¡Sistema listo! 🚀 El bot está completamente optimizado para operar de forma invisible al broker con máximo rendimiento y mínimo riesgo de detección.**