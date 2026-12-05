@echo off
title Launching SoloCast HDMI...
cd /d "%~dp0"

:: Check if Python is installed
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not found in your PATH.
    echo Please install Python 3.10+ and make sure to check "Add Python to PATH".
    pause
    exit /b 1
)

:: Check psutil package
python -c "import psutil" >nul 2>&1
if %errorlevel% neq 0 (
    echo [INFO] Installing required dependencies...
    pip install psutil
)

:: Launch with pythonw (no terminal console) or python
start "" pythonw solocast.py
if %errorlevel% neq 0 (
    python solocast.py
)
exit /b 0
