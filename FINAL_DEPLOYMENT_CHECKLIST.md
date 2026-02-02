# ✅ LISTA DE VERIFICACIÓN FINAL - DEPLOYMENT

Esta es la última checklist antes de poner el bot en producción.

---

## 📋 FASE 1: PREPARACIÓN DEL SISTEMA

```
[ ] Python 3.8+ instalado
    Verificar: python --version
    Debe ser: 3.8 o superior

[ ] Chrome/Chromium instalado
    Verificar: "C:\Program Files\Google\Chrome\Application\chrome.exe"
    Ubicación: C:\Program Files\Google\Chrome\Application\

[ ] Git instalado (opcional pero recomendado)
    Verificar: git --version

[ ] 4GB+ RAM disponible
    Verificar: 
    $mem = [System.Diagnostics.Process]::GetCurrentProcess().WorkingSet64 / 1MB
    Write-Host $mem

[ ] 2GB+ espacio en disco libre
    Verificar:
    (Get-Volume).SizeRemaining | Where-Object {$_ -gt 2GB}

[ ] Conexión a internet estable
    Verificar: ping 8.8.8.8
```

---

## 📋 FASE 2: INSTALACIÓN Y CONFIGURACIÓN

```
[ ] Virtual Environment Creado
    Comando: python -m venv .venv

[ ] Virtual Environment Activado
    Comando: .\.venv\Scripts\Activate.ps1
    Verificar: Prefijo (.venv) en PowerShell

[ ] Dependencias Instaladas
    Comando: pip install -r requirements.txt
    Verificar: pip list | findstr "playwright pandas numpy"

[ ] Playwright Browsers Instalados
    Comando: playwright install
    Verificar: Carpeta .local/share/ms-playwright existe

[ ] config.json Válido
    Comando: python -c "import json; json.load(open('config.json'))"
    Verificar: Sin errores

[ ] .env Configurado
    Contiene:
    - BROKER_EMAIL
    - BROKER_PASSWORD
    - TELEGRAM_TOKEN (opcional)
    - TELEGRAM_CHAT_ID (opcional)
    Verificar: cat .env

[ ] Logs Directory Exists
    Comando: New-Item -ItemType Directory -Path logs -Force
    Verificar: ls logs/
```

---

## 📋 FASE 3: VERIFICACIÓN DE COMPONENTES

```
[ ] Anti-Bot System Verification
    Comando: python verify_antibot_system.py
    Resultado esperado: Todos los checks en ✅

[ ] System Health Check
    Comando: python system_health_monitor.py
    Resultado esperado: Status "READY"

[ ] Imports Verificados
    python -c "
    from broker_capture import BrokerCapture
    from market_data_service import MarketDataService
    from database import TradingDatabase
    from ml_model import MLTradingModel
    print('✅ All imports successful')
    "

[ ] Database Inicializado
    Se creará automáticamente en primer ciclo
    O crear manualmente:
    python -c "from database import TradingDatabase; db = TradingDatabase()"

[ ] Quick Start Passes All Checks
    Comando: python quick_start.py
    Resultado esperado: Todos los checks en [PASS]
```

---

## 📋 FASE 4: CONFIGURACIÓN DEL BROKER

```
[ ] Credenciales Correctas en .env
    Verificar: BROKER_EMAIL y BROKER_PASSWORD válidas
    Test: python -c "import os; print(os.getenv('BROKER_EMAIL'))"

[ ] Broker Seleccionado Correctamente
    config.json: "broker": "quotex" o "pocketoption"
    Verificar: cat config.json | findstr "broker"

[ ] Activos Disponibles en Broker
    Entrar a https://quotex.com
    Verificar que los activos en config.json existen

[ ] Broker Conectado (Opcional Pre-Test)
    Es normal que falle aquí si Chrome no está corriendo
```

---

## 📋 FASE 5: CONFIGURACIÓN DE NOTIFICACIONES

```
[ ] Telegram Token Obtenido (RECOMENDADO)
    Pasos:
    1. Abrir Telegram
    2. Buscar @BotFather
    3. Comando: /newbot
    4. Nombrar bot
    5. Copiar token
    6. Guardar en .env: TELEGRAM_TOKEN=123456:ABC...

[ ] Telegram Chat ID Obtenido (RECOMENDADO)
    Pasos:
    1. Abrir Telegram
    2. Buscar @userinfobot
    3. Ver ID mostrado
    4. Guardar en .env: TELEGRAM_CHAT_ID=123456789

[ ] Token Verificado
    PowerShell:
    $token = $env:TELEGRAM_TOKEN
    $chatId = $env:TELEGRAM_CHAT_ID
    $url = "https://api.telegram.org/bot$token/sendMessage"
    $body = @{chat_id=$chatId; text="Test"}
    Invoke-RestMethod -Uri $url -Method Post -Body $body

[ ] Notificaciones Funcionan (Con Bot Corriendo)
    Esperar a primer ciclo y verificar notificación
```

---

## 📋 FASE 6: INICIO SEGURO

```
[ ] Chrome Iniciado con Debug Port
    PowerShell (como Administrador):
    "C:\Program Files\Google\Chrome\Application\chrome.exe" `
      --remote-debugging-port=9222 `
      --user-data-dir="C:\temp\chrome_debug"
    
    Verificar:
    netstat -ano | findstr :9222

[ ] Port 5000 Disponible
    Comando: netstat -ano | findstr :5000
    Resultado: Debe estar LIBRE (no mostrar nada)
    Si está ocupado: netstat -ano | findstr :5000 | netsh interface portproxy delete v4tov4
```

---

## 📋 FASE 7: PRIMER INICIO

```
[ ] Botón de START Presionado
    Opción A (Automático):
    powershell -ExecutionPolicy Bypass -File start_bot.ps1
    
    Opción B (Manual):
    .\.venv\Scripts\Activate.ps1
    python main.py

[ ] Primer Ciclo Completado Sin Errores
    Esperado en logs:
    [OK] BOT STARTED SUCCESSFULLY
    [CYCLE] Ciclo #1 - [timestamp]
    [STEALTH] ✅ Data interception: ACTIVE

[ ] Dashboard Accesible
    Abrir: http://localhost:5000
    Ver: Página con estadísticas

[ ] Primer Ciclo Generó Datos
    Buscar en logs:
    [STATS] Estadísticas: X señales | Win Rate: Y%
    Resultado: Debe ser > 0
```

---

## 📋 FASE 8: MONITOREO 24/7

```
[ ] Logs Monitoreados
    PowerShell:
    Get-Content logs/trading_bot_*.log -Tail 20 -Wait

[ ] Estadísticas Visibles
    Dashboard: http://localhost:5000
    O logs: Get-Content logs/trading_bot_*.log | Select-String STATS

[ ] Sin Errores Críticos
    Buscar: Get-Content logs/trading_bot_*.log | Select-String ERROR
    Resultado: Debe estar limpio

[ ] Chrome Permanece Abierto
    Si Chrome cierra:
    1. Reabrirlo con --remote-debugging-port=9222
    2. Bot se reconectará automáticamente
    3. Máximo 45 segundos de reconexión

[ ] Base de Datos Creciendo
    Comando: ls -lah trading_signals.db
    Tamaño debe ir aumentando regularmente
```

---

## 📋 FASE 9: VALIDACIÓN FINAL

```
Ejecutar antes de producción completa:

[ ] python verify_antibot_system.py
    Esperado: ✅ SISTEMA ANTI-BOT VERIFICADO Y FUNCIONAL

[ ] python system_health_monitor.py
    Esperado: Passed: X/Y, errors: 0

[ ] python quick_start.py
    Esperado: Results: X passed, 0 failed

[ ] Revisar primeras 10 señales
    En dashboard o logs
    Verificar que ganancias/pérdidas son realistas

[ ] Revisar consumo de recursos
    CPU: < 50%
    RAM: < 500MB
    Disco: Espacio libre > 1GB
```

---

## ⚠️ PROBLEMAS FRECUENTES EN DEPLOYMENT

### Problema: "Chrome no conecta en primer inicio"

```powershell
# SOLUCIÓN:
# 1. Asegurar Chrome está corriendo
Get-Process chrome

# 2. Si no está, iniciar:
"C:\Program Files\Google\Chrome\Application\chrome.exe" `
  --remote-debugging-port=9222

# 3. Esperar 5 segundos
Start-Sleep -Seconds 5

# 4. Verificar puerto abierto
netstat -ano | findstr :9222

# 5. Intentar bot nuevamente
.\.venv\Scripts\Activate.ps1
python main.py

# NOTA: Los primeros 2-3 intentos pueden fallar. Es normal.
# El bot reintentará automáticamente.
```

### Problema: "ModuleNotFoundError en primer inicio"

```powershell
# SOLUCIÓN:
# Reinstalar dependencias
pip install -r requirements.txt --force-reinstall --no-cache-dir

# Si el problema persiste, reinstalar ta-lib específicamente
pip install ta-lib --force-reinstall
```

### Problema: "Port 5000 already in use"

```powershell
# SOLUCIÓN:
# Opción 1: Liberar puerto
netstat -ano | findstr :5000
# Copiar el PID y:
Stop-Process -Id <PID> -Force

# Opción 2: Usar puerto diferente
# En config.json, cambiar:
"web_server": {
  "port": 5001
}
```

### Problema: "Bot se detiene después de pocos ciclos"

```
Causas posibles:
1. Chrome se cerró → Reabrirlo con --remote-debugging-port=9222
2. Error de memoria → Reducir número de activos en config.json
3. Error de base de datos → Eliminar trading_signals.db
4. Error en ML → Esperar 50 ciclos para entrenamiento

Ver logs para diagnóstico exacto:
Get-Content logs/trading_bot_*.log | Select-String "ERROR" | Select-Object -Last 5
```

---

## 🎯 RESUMEN RÁPIDO DE DEPLOYMENT

```powershell
# 1. PREPARACIÓN (Una sola vez)
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
playwright install

# 2. CONFIGURACIÓN (Una sola vez)
Copy-Item config.example.json config.json
Copy-Item .env.example .env
# Editar config.json y .env con tus valores

# 3. VERIFICACIÓN (Opcional pero recomendado)
python verify_antibot_system.py
python system_health_monitor.py
python quick_start.py

# 4. INICIO DEL BOT (Cada vez que quieras correr)
# En una terminal: Iniciar Chrome
"C:\Program Files\Google\Chrome\Application\chrome.exe" --remote-debugging-port=9222

# En otra terminal: Iniciar bot
.\.venv\Scripts\Activate.ps1
python main.py

# O usar script automatizado:
powershell -ExecutionPolicy Bypass -File start_bot.ps1

# 5. MONITOREO
# En terminal aparte
Get-Content logs/trading_bot_*.log -Tail 20 -Wait

# 6. ACCESO A DASHBOARD
# Abrir en navegador:
http://localhost:5000
```

---

## 📞 RECURSOS DE SOPORTE

### Si algo falla:

1. **Verificación Rápida**: `python system_health_monitor.py`
2. **Logs Detallados**: `Get-Content logs/trading_bot_*.log`
3. **Guía de Troubleshooting**: Ver `ADVANCED_TROUBLESHOOTING.md`
4. **Guía Operacional**: Ver `OPERATION_GUIDE.md`
5. **Templates de Config**: Ver `OPTIMAL_CONFIG_TEMPLATES.md`

### Estado esperado cuando está corriendo:

```
✅ Chrome abierto con --remote-debugging-port=9222
✅ Terminal ejecutando python main.py
✅ Logs generándose cada 45 segundos
✅ Dashboard accesible en http://localhost:5000
✅ Notificaciones llegando a Telegram (si configurado)
✅ CPU < 50%
✅ RAM < 500MB
✅ Sin errores en logs
```

---

## ✨ ¡LISTO PARA PRODUCCIÓN!

Una vez que todos los checks pasen, tu bot está listo para:
- ✅ Operar 24/7 (mientras Chrome permanezca abierto)
- ✅ Generar señales de trading automáticamente
- ✅ Recibir notificaciones vía Telegram
- ✅ Acceder a dashboard web en tiempo real
- ✅ Recuperarse automáticamente de fallos
- ✅ Operar invisible al broker (sistema anti-bot activo)

**¡El sistema está completamente operativo! 🚀**