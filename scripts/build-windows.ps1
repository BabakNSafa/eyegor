# Builds dist\Eyegor.exe. Needs Python 3.10+ with tkinter.
$ErrorActionPreference = 'Stop'
Set-Location (Join-Path $PSScriptRoot '..')
python -m pip install --upgrade pyinstaller pillow
python -m PyInstaller --noconfirm --clean --onefile --noconsole --name Eyegor `
    --icon assets\eyegor.ico --add-data "assets;assets" eyegor.pyw
Write-Host 'Built dist\Eyegor.exe'
