# 📇 TARJETA DE REFERENCIA RÁPIDA

Imprime o guarda esta página para acceso rápido.

---

## 🚀 INICIO RÁPIDO (30 segundos)

```powershell
# Terminal 1: Iniciar Chrome
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222

# Terminal 2: Iniciar Bot (esperar 5 segundos después de Chrome)
Set-Location "C:\Users\usuario\Documents\2"
.\.venv\Scripts\Activate.ps1
python main.py

# O usar script automatizado:
powershell -ExecutionPolicy Bypass -File start_bot.ps1

# Abrir Dashboard
# http://localhost:5000
```

---

## 🔧 COMANDOS ESENCIALES

```powershell
# Monitoreo
Get-Content logs/trading_bot_*.log -Tail 20 -Wait

# Verificar Sistema
python system_health_monitor.py
python verify_antibot_system.py

# Buscar Errores
Get-Content logs/trading_bot_*.log | Select-String "ERROR"

# Estadísticas
Get-Content logs/trading_bot_*.log | Select-String "STATS" | Select-Object -Last 5

# Reiniciar Virtual Environment
.\.venv\Scripts\Activate.ps1

# Instalar Dependencias
pip install -r requirements.txt

# Detener Bot
# Presionar Ctrl+C en la terminal del bot

# Detener Chrome
Get-Process chrome | Stop-Process -Force
```

---

## ⚙️ ARCHIVOS DE CONFIGURACIÓN

```json
// config.json - Configuración principal
{
  "broker": "quotex",
  "timeframes": [1, 5],
  "assets": ["EUR/USD", "GBP/USD"],
  "ml_settings": {
    "min_confidence": 0.65
  },
  "web_server": {
    "port": 5000
  }
}

// .env - Credenciales
BROKER_EMAIL=tu@email.com
BROKER_PASSWORD=password
TELEGRAM_TOKEN=123456:ABC...
TELEGRAM_CHAT_ID=123456789
```

---

## 🌐 ACCESO A SERVICIOS

| Servicio | URL | Descripción |
|----------|-----|------------|
| Dashboard | http://localhost:5000 | Panel de control |
| Chrome Debug | http://localhost:9222 | Protocolo CDP |
| Bot API | http://localhost:5000/api | Endpoints REST |

---

## 📊 LOGS Y MONITOREO

```powershell
# Archivo principal
logs/trading_bot_YYYYMMDD.log

# Ver en vivo (últimas 20 líneas + nuevo contenido)
Get-Content logs/trading_bot_*.log -Tail 20 -Wait

# Buscar específico
Select-String "STEALTH" logs/trading_bot_*.log
Select-String "ERROR" logs/trading_bot_*.log
Select-String "STATS" logs/trading_bot_*.log
Select-String "PLAN" logs/trading_bot_*.log

# Exportar para análisis
Get-Content logs/trading_bot_*.log | Out-File analysis.txt
```

---

## 🔍 VERIFICACIÓN DE ESTADO

### Quick Check (< 10 segundos)
```powershell
# 1. ¿Chrome está corriendo?
Get-Process chrome

# 2. ¿Bot está corriendo?
Get-Process python

# 3. ¿Puerto 5000 está abierto?
netstat -ano | findstr :5000

# 4. ¿Puerto 9222 abierto?
netstat -ano | findstr :9222
```

### Full Check (< 1 minuto)
```powershell
python system_health_monitor.py
```

### Detailed Check (< 2 minutos)
```powershell
python verify_antibot_system.py
python quick_start.py
```

---

## 🛑 TROUBLESHOOTING EXPRESS

| Problema | Solución |
|----------|----------|
| Chrome no conecta | Iniciar: `chrome.exe --remote-debugging-port=9222` |
| ModuleNotFoundError | `pip install -r requirements.txt --force-reinstall` |
| Port 5000 in use | `netstat -ano \| findstr :5000` y Stop-Process |
| Bot lento | Reducir activos en config.json |
| Datos simulados | Esperar a que cargue chart, verificar logs |
| Errores de BD | `Remove-Item trading_signals.db` (se recrea) |
| Chrome se cierra | Reabrirlo, bot se reconecta automáticamente |
| ML no entrena | Esperar 50 ciclos de datos |

---

## 📈 ESTRUCTURA DEL PROYECTO

```
c:\Users\usuario\Documents\2\
├── main.py                          ← Punto de entrada
├── broker_capture.py                ← Captura de datos
├── market_data_service.py           ← Servicio anti-bot
├── data_interceptor.py              ← Interceptor CDP
├── database.py                      ← Base de datos
├── ml_model.py                      ← Modelo ML
├── indicators.py                    ← Indicadores técnicos
├── signal_generator.py              ← Generador de señales
├── config.json                      ← Configuración
├── .env                             ← Variables de entorno
├── requirements.txt                 ← Dependencias
├── start_bot.ps1                    ← Script de inicio
├── verify_antibot_system.py         ← Verificador
├── system_health_monitor.py         ← Monitor de salud
├── OPERATION_GUIDE.md               ← Guía operacional
├── ADVANCED_TROUBLESHOOTING.md      ← Troubleshooting
├── OPTIMAL_CONFIG_TEMPLATES.md      ← Plantillas config
├── FINAL_DEPLOYMENT_CHECKLIST.md    ← Checklist
├── logs/                            ← Archivos de log
└── .venv/                           ← Virtual environment
```

---

## 🎯 WORKFLOW TÍPICO

### Día 1: Setup
```
1. pip install -r requirements.txt
2. Editar config.json y .env
3. python quick_start.py (verificar)
4. python start_bot.ps1 (o inicio manual)
5. Monitorear primeros ciclos
```

### Día 2+: Operación
```
1. Iniciar Chrome con --remote-debugging-port=9222
2. Iniciar bot (python main.py)
3. Monitorear dashboard (http://localhost:5000)
4. Revisar logs regularmente
5. Recibir notificaciones de Telegram
```

### Problemas: Diagnosticar
```
1. python system_health_monitor.py
2. Ver últimas líneas de logs
3. Buscar pattern específico en ADVANCED_TROUBLESHOOTING.md
4. Aplicar fix
5. Verificar con python verify_antibot_system.py
```

---

## 🔐 SISTEMA ANTI-BOT VERIFICACIÓN

```powershell
# Verificar que todo está en su lugar
python verify_antibot_system.py

# Expected output:
# ✅ MarketDataService importable
# ✅ DataInterceptor importable
# ✅ BrokerCapture importable
# ✅ MarketDataService tiene todos los atributos
# ✅ BrokerCapture tiene integración
# ✅ main.py tiene integración
# ✅ Todos los archivos de soporte existen
```

---

## 💾 BACKUPS IMPORTANTES

```powershell
# Hacer backup regularmente
Copy-Item config.json config.json.backup
Copy-Item .env .env.backup
Copy-Item trading_signals.db trading_signals.db.backup

# Carpeta de backups
New-Item -ItemType Directory -Path backups -Force
Copy-Item *.backup backups/
```

---

## 📞 NÚMEROS IMPORTANTES

```
Puerto Broker Debug:     9222 (Chrome)
Puerto Dashboard:        5000 (Flask)
Ciclo Estándar:          45 segundos
TTL Cache:               60 segundos
Timeout Reconexión:      45 segundos
Max Reconexiones:        10 intentos
Reentrenamiento ML:      Cada 100 señales (default)
Notificaciones:          Cada ciclo (si hay señal)
```

---

## ✨ ESTADO ESPERADO

```
✅ Chrome: Abierto con debugging
✅ Bot: Ejecutándose sin errores
✅ Logs: Generándose cada ciclo
✅ Dashboard: Accesible en localhost:5000
✅ CPU: < 50%
✅ RAM: < 500MB
✅ Sin errores en logs
✅ Sistema anti-bot: ACTIVO
✅ Datos reales: SIENDO CAPTURADOS
✅ ML: FUNCIONANDO
✅ Notificaciones: ENVIÁNDOSE
```

---

## 🚨 EMERGENCIA

```powershell
# Si todo se rompe:

# 1. Detener
Get-Process chrome -ErrorAction SilentlyContinue | Stop-Process -Force
Get-Process python -ErrorAction SilentlyContinue | Stop-Process -Force

# 2. Limpiar
Remove-Item trading_signals.db
Remove-Item logs\* 

# 3. Reinstalar
pip install -r requirements.txt --force-reinstall

# 4. Reiniciar
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222
.\.venv\Scripts\Activate.ps1
python main.py
```

---

## 📚 DOCUMENTACIÓN COMPLETA

| Documento | Contenido |
|-----------|----------|
| OPERATION_GUIDE.md | Guía completa de operación |
| ADVANCED_TROUBLESHOOTING.md | Solución de problemas complejos |
| OPTIMAL_CONFIG_TEMPLATES.md | 6 configuraciones optimizadas |
| FINAL_DEPLOYMENT_CHECKLIST.md | Checklist pre-producción |
| QUICK_REFERENCE_CARD.md | Esta tarjeta (imprimible) |

---

## 🎓 TIPS PROFESIONALES

```
1. Siempre mantener Chrome abierto durante operación
2. Monitorear logs al menos una vez por hora
3. Revisar estadísticas cada ciclo
4. No cambiar config.json mientras bot está corriendo
5. Hacer backups de config.json periódicamente
6. Usar Telegram para notificaciones en mobile
7. No ejecutar múltiples instancias simultáneamente
8. Dejar bot 48 horas para que ML se entrene bien
9. Ajustar parámetros gradualmente, no drásticamente
10. Ver logs completos si algo falla: no solo últimas líneas
```

---

## 🎯 RESUMEN EN 3 LÍNEAS

```
1. Iniciar Chrome: chrome.exe --remote-debugging-port=9222
2. Iniciar Bot: python main.py
3. Monitorear: http://localhost:5000 o logs/
```

---

**Imprime esta página y guárdala junto a tu monitor para referencia rápida! 🖨️**