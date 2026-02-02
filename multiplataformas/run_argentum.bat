@echo off
REM ============================================================================
REM ARGENTUM Trading Bot - Universal Launcher (Windows)
REM Runs ARGENTUM on Windows (7+, 10, 11) without issues or conflicts
REM ============================================================================

setlocal enabledelayedexpansion

set PROJECT_ROOT=%~dp0..
cd /d "%PROJECT_ROOT%" || goto error

echo.
echo ============================================================================
echo ARGENTUM - Professional Trading Bot - Windows Launcher
echo ============================================================================
echo.

REM Check Python installation
echo [INFO] Checking Python installation...
python --version >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Python is not installed or not in PATH
    echo Please install Python 3.11+ from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation
    pause
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version 2^>^&1') do (
    echo [OK] %%i found
)

REM Create virtual environment if it doesn't exist
if not exist "%PROJECT_ROOT%\venv" (
    echo [INFO] Creating virtual environment...
    python -m venv "%PROJECT_ROOT%\venv"
    echo [OK] Virtual environment created
) else (
    echo [OK] Virtual environment exists
)

REM Activate virtual environment
echo [INFO] Activating virtual environment...
call "%PROJECT_ROOT%\venv\Scripts\activate.bat"
if errorlevel 1 goto error
echo [OK] Virtual environment activated

REM Install/upgrade pip
echo [INFO] Upgrading pip...
python -m pip install --quiet --upgrade pip setuptools wheel
if errorlevel 1 goto error

REM Install requirements
echo [INFO] Installing dependencies...
if exist "%PROJECT_ROOT%\requirements.txt" (
    python -m pip install --quiet -r "%PROJECT_ROOT%\requirements.txt"
    if errorlevel 1 goto error
    echo [OK] Dependencies installed
) else (
    echo [ERROR] requirements.txt not found
    pause
    exit /b 1
)

REM Verify integration
echo [INFO] Verifying system integration...
python "%PROJECT_ROOT%\quick_integration_check.py" >nul 2>&1
if errorlevel 1 (
    echo [ERROR] Integration check failed
    echo Running full check...
    python "%PROJECT_ROOT%\quick_integration_check.py"
    pause
    exit /b 1
)
echo [OK] All modules integrated correctly

REM Check port availability
netstat -ano | find ":5000" >nul 2>&1
if errorlevel 0 (
    echo [WARNING] Port 5000 is already in use
    echo This may indicate another instance of ARGENTUM is running
    echo You can change the port in config.json
    set /p choice="Continue anyway? (y/n): "
    if /i not "!choice!"=="y" exit /b 1
)

REM Display instructions
echo.
echo ============================================================================
echo ARGENTUM READY TO START
echo ============================================================================
echo.
echo Dashboard URL:  http://localhost:5000
echo Bot Status:     READY
echo Mode:           MONITOR (default)
echo.
echo Press CTRL+C to stop the bot
echo.

REM Start the bot
echo [INFO] Starting ARGENTUM...
echo.
python run_argentum.py
goto end

:error
echo.
echo [ERROR] An error occurred during startup
pause
exit /b 1

:end
echo.
echo Bot stopped.
pause
endlocal
