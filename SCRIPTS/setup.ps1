$ErrorActionPreference = "Stop"
$Root = Resolve-Path (Join-Path $PSScriptRoot "..")
Set-Location $Root

if (-not (Test-Path ".venv")) {
    $PythonLauncher = Get-Command py -ErrorAction SilentlyContinue
    if ($PythonLauncher) {
        py -m venv .venv
    } else {
        python -m venv .venv
    }
}

& ".\.venv\Scripts\python.exe" -m pip install --upgrade pip
& ".\.venv\Scripts\pip.exe" install -r requirements.txt
& ".\.venv\Scripts\python.exe" -m playwright install chromium
& ".\.venv\Scripts\python.exe" run.py validate
& ".\.venv\Scripts\python.exe" run.py validate-playwright

Write-Host "JobAgent pronto para uso real. Proximo passo: python run.py linkedin-login" -ForegroundColor Green
