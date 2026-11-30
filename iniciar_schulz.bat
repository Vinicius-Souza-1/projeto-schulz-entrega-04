@echo off
chcp 65001 >nul
cd /d "%~dp0"
if not exist "venv\Scripts\python.exe" (
 echo Execute preparar_ambiente.bat primeiro.
 pause
 exit /b 1
)
"venv\Scripts\python.exe" "07_gerador_certificado.py"
if errorlevel 1 pause
