@echo off
setlocal
cd /d "%~dp0\.."
if exist .venv\Scripts\activate.bat (
    call .venv\Scripts\activate.bat
)
python -m playwright install chromium
if errorlevel 1 exit /b 1
python run.py validate-playwright
if errorlevel 1 exit /b 1
echo Playwright Chromium instalado e runtime validado.
