@echo off
setlocal
cd /d "%~dp0\.."
if not exist .venv (
    where py >nul 2>nul
    if errorlevel 1 (
        python -m venv .venv
    ) else (
        py -m venv .venv
    )
    if errorlevel 1 exit /b 1
)
call .venv\Scripts\activate.bat
python -m pip install --upgrade pip
if errorlevel 1 exit /b 1
pip install -r requirements.txt
if errorlevel 1 exit /b 1
python run.py validate
if errorlevel 1 exit /b 1
echo.
echo JobAgent instalado e estrutura validada. Rode SCRIPTS\install_playwright.bat para instalar os browsers.
