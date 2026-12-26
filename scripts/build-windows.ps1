# Builds dist\Eyegor.exe. Needs Python 3.10+ with tkinter.
# Build tools go into a private virtual environment (.venv-build), so your own Python packages are not changed.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
if (-not (Test-Path '.venv-build\Scripts\python.exe')) { python -m venv .venv-build }
$py = '.venv-build\Scripts\python.exe'
& $py -m pip install --quiet --upgrade pip pyinstaller pillow certifi
& $py -m PyInstaller --noconfirm --clean --onefile --noconsole --name Eyegor `
    --icon assets\eyegor.ico --add-data "assets;assets" eyegor.pyw
Write-Host 'Built dist\Eyegor.exe'
