@echo off
chcp 65001 >nul
cd /d "%~dp0"
py -m venv venv
if errorlevel 1 goto erro
"venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto erro
echo Ambiente preparado. Abra iniciar_schulz.bat.
pause
exit /b 0
:erro
echo Falha na preparacao. Confira a instalacao do Python e a conexao.
pause
exit /b 1
