@echo off
rem Instala dependencias, corre las pruebas y genera dist\GeneradorQR.exe
cd /d "%~dp0"

if not exist .venv\Scripts\python.exe py -3.12 -m venv .venv
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m pytest -q test_qr_logic.py
if errorlevel 1 goto :error
.venv\Scripts\python.exe -m PyInstaller --noconfirm --clean --onefile --windowed --name GeneradorQR app.py
if errorlevel 1 goto :error

echo.
echo Listo: dist\GeneradorQR.exe
exit /b 0

:error
echo.
echo ERROR: no se pudo generar el .exe
exit /b 1
