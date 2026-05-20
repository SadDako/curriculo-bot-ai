@echo off
setlocal
cd /d "%~dp0\.."
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
)
if "%~1"=="" (
    python run.py validate
    echo.
    echo Exemplos:
    echo   SCRIPTS\start.bat linkedin-login
    echo   SCRIPTS\start.bat linkedin-search --keywords "python backend junior remoto" --location "Brazil" --limit 10
    echo   SCRIPTS\start.bat analyze-folder --folder JOBS/pending
    exit /b 0
)
python run.py %*
