@echo off
setlocal
title AXON COSMOCORE - INSTALLER

echo ===============================================================================
echo   AXON COSMOCORE v1.0.0 - INSTALACION AUTOMATICA (OFFLINE MODE)
echo ===============================================================================
echo.

:: 1. Verificacion simple de Python
python --version >nul 2>&1
if errorlevel 1 goto NoPython

echo [OK] Python detectado.
echo.

:: 2. Crear entorno virtual (Siempre intentar crear, si existe no pasa nada)
echo [INFO] Configurando entorno virtual...
python -m venv venv
if errorlevel 1 goto ErrorVenv

:: 3. Instalar dependencias (OFFLINE FIRST)
echo.
echo [INFO] Instalando librerias desde 'dependencies' (OFFLINE)...
call venv\Scripts\activate.bat

:: Intenta instalar usando los archivos locales primero
pip install --no-index --find-links=dependencies -r requirements.txt
if errorlevel 1 goto TryOnline

echo [OK] Instalacion Offline completada.
goto Success

:TryOnline
echo [WARN] Instalacion offline fallo o incompleta.
echo [INFO] Intentando descargar desde internet...
pip install -r requirements.txt
if errorlevel 1 goto ErrorPip

:Success
echo.
echo ===============================================================================
echo   INSTALACION COMPLETADA CON EXITO
echo ===============================================================================
echo.
echo   Ya puedes ejecutar 'START_AXON.bat' o usar el acceso directo.
echo.
pause
exit /b 0

:NoPython
echo.
echo [ERROR] No se ha encontrado Python.
echo Por favor, instala Python 3.10 o superior.
echo.
pause
exit /b 1

:ErrorVenv
echo.
echo [ERROR] No se pudo crear el entorno virtual.
echo Verifica que tienes permisos de escritura en esta carpeta.
echo.
pause
exit /b 1

:ErrorPip
echo.
echo [ERROR] Fallo al instalar las dependencias.
echo Verifica que la carpeta 'dependencies' contiene todos los archivos .whl necesarios.
echo.
pause
exit /b 1
