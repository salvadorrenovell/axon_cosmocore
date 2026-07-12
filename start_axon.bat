@echo off
setlocal enabledelayedexpansion
title AXON COSMOCORE - LAUNCHER

:: 1. Verificar si existe la carpeta venv
if not exist "venv" (
    echo.
    echo [ERROR CRITICO] No se encuentra la carpeta 'venv'.
    echo.
    echo El programa no puede arrancar porque no esta instalado.
    echo Por favor, ejecuta primero el archivo 'setup_windows.bat'.
    echo.
    pause
    exit /b 1
)

:: 2. Verificar si existe el activador
if not exist "venv\Scripts\activate.bat" (
    echo.
    echo [ERROR CRITICO] El entorno virtual 'venv' esta corrupto o incompleto.
    echo Falta el archivo 'activate.bat'.
    echo.
    echo Por favor, borra la carpeta 'venv' y ejecuta 'setup_windows.bat' de nuevo.
    echo.
    pause
    exit /b 1
)

:: 3. Intentar arrancar
echo [INFO] Iniciando Axon Cosmocore...
call venv\Scripts\activate.bat

:: Ejecutar Python directamente (sin start /B) para ver errores en caso de fallo
python run_gui.py

:: Si python falla, mostrar error
if %errorlevel% neq 0 (
    echo.
    echo ==========================================================
    echo [ERROR] El programa se ha cerrado inesperadamente.
    echo Codigo de error: %errorlevel%
    echo ==========================================================
    echo.
    echo Posibles causas:
    echo 1. Faltan librerias (ejecuta setup_windows.bat de nuevo).
    echo 2. Error en el codigo Python (revisa el mensaje de arriba).
    echo.
    pause
)

exit /b 0
