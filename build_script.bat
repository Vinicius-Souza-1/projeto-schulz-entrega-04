@echo off
setlocal
cd /d "%~dp0"

set "SAIDA=%LOCALAPPDATA%\SchulzBuild\%RANDOM%_%RANDOM%"

if not exist "venv\Scripts\python.exe" (
    echo Ambiente Python nao encontrado.
    echo Execute preparar_ambiente.bat primeiro.
    pause
    exit /b 1
)

mkdir "%SAIDA%"
if errorlevel 1 (
    echo Nao foi possivel criar a pasta de trabalho.
    pause
    exit /b 1
)

echo Gerando o executavel. Aguarde...
echo Pasta: %SAIDA%

"venv\Scripts\python.exe" -m PyInstaller ^
    --onedir ^
    --windowed ^
    --add-data "%~dp0fontes;fontes" ^
    --name Schulz_Calibracao ^
    --workpath "%SAIDA%\build" ^
    --distpath "%SAIDA%\dist" ^
    --specpath "%SAIDA%" ^
    "%~dp007_gerador_certificado.py" > "%SAIDA%\build_windows.log" 2>&1

if errorlevel 1 (
    echo.
    echo Falha na geracao:
    type "%SAIDA%\build_windows.log"
    pause
    exit /b 1
)

"venv\Scripts\python.exe" -m pip freeze > "%SAIDA%\versoes_build.txt"

echo.
echo Build concluido!
echo Executavel:
echo %SAIDA%\dist\Schulz_Calibracao\Schulz_Calibracao.exe
echo.
echo Mantenha toda a pasta Schulz_Calibracao, incluindo _internal.

start "" explorer.exe "%SAIDA%"
pause
endlocal