# Installs Eyegor for the current Windows user and makes it start at login.
# Run from the folder that contains Eyegor.exe (the unzipped release, or dist\ after a local build):
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1
$ErrorActionPreference = 'Stop'
$src = @('Eyegor.exe', '..\dist\Eyegor.exe') | ForEach-Object { Join-Path $PSScriptRoot $_ } |
       Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $src) { throw 'Eyegor.exe not found next to this script or in ..\dist' }

$dir = Join-Path $env:LOCALAPPDATA 'Programs\Eyegor'
$exe = Join-Path $dir 'Eyegor.exe'

Get-Process Eyegor -ErrorAction SilentlyContinue | Stop-Process
Start-Sleep -Milliseconds 500
New-Item -ItemType Directory -Force $dir | Out-Null
Copy-Item $src $exe -Force

$shell = New-Object -ComObject WScript.Shell
foreach ($folder in @([Environment]::GetFolderPath('Startup'), [Environment]::GetFolderPath('Programs'))) {
    $lnk = $shell.CreateShortcut((Join-Path $folder 'Eyegor.lnk'))
    $lnk.TargetPath = $exe
    $lnk.WorkingDirectory = $dir
    $lnk.Description = 'Eyegor, the walking-eyeball break buddy by Safa Lab'
    $lnk.Save()
}
Start-Process $exe
Write-Host "Installed to $exe. Eyegor starts now and every time you log in."
