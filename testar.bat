@echo off
chcp 65001 >nul
cd /d "%~dp0"
"venv\Scripts\python.exe" testes_av04.py
if errorlevel 1 goto falha
"venv\Scripts\python.exe" testes_integracao.py
if errorlevel 1 goto falha
echo Os dois grupos de testes foram concluidos.
pause
exit /b 0
:falha
echo Teste falhou. Envie a mensagem para revisao.
pause
exit /b 1
