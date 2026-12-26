# Installs Eyegor for the current Windows user. It asks you:
#   - where to put Eyegor.exe
#   - whether to add it to the Start menu
#   - whether to start it automatically when you log in
#
# Run it from the folder that contains Eyegor.exe (the unzipped release, or the repo after a local build):
#   powershell -NoProfile -ExecutionPolicy Bypass -File .\install-windows.ps1
#
# To skip the questions, pass your choices, for example:
#   .\install-windows.ps1 -InstallDir "D:\Apps\Eyegor" -StartMenu yes -StartAtLogin no
# Eyegor.exe also runs fine without installing: just double-click it.
param(
    [string]$InstallDir,
    [ValidateSet('yes', 'no', '')][string]$StartMenu = '',
    [ValidateSet('yes', 'no', '')][string]$StartAtLogin = ''
)
$ErrorActionPreference = 'Stop'

function Ask-YesNo([string]$question, [bool]$default) {
    $hint = if ($default) { 'Y/n' } else { 'y/N' }
    $answer = Read-Host "$question [$hint]"
    if ([string]::IsNullOrWhiteSpace($answer)) { return $default }
    return $answer.Trim().ToLower().StartsWith('y')
}

$src = @('Eyegor.exe', '..\dist\Eyegor.exe') | ForEach-Object { Join-Path $PSScriptRoot $_ } |
       Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $src) { throw 'Eyegor.exe not found next to this script or in ..\dist' }

$suggested = Join-Path $env:LOCALAPPDATA 'Programs\Eyegor'
if (-not $InstallDir) {
    Write-Host "Where should Eyegor be installed?"
    Write-Host "  Press Enter for the usual per-user apps folder: $suggested"
    $InstallDir = Read-Host '  or type another folder'
    if ([string]::IsNullOrWhiteSpace($InstallDir)) { $InstallDir = $suggested }
}
$InstallDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($InstallDir.Trim('"', ' '))
$addMenu  = if ($StartMenu)    { $StartMenu -eq 'yes' }    else { Ask-YesNo 'Add Eyegor to the Start menu?' $true }
$atLogin  = if ($StartAtLogin) { $StartAtLogin -eq 'yes' } else { Ask-YesNo 'Start Eyegor automatically when you log in?' $false }

$exe = Join-Path $InstallDir 'Eyegor.exe'
Get-Process Eyegor -ErrorAction SilentlyContinue | Stop-Process
Start-Sleep -Milliseconds 500
New-Item -ItemType Directory -Force $InstallDir | Out-Null
Copy-Item $src $exe -Force

$shell = New-Object -ComObject WScript.Shell
function Set-Shortcut([string]$folder, [bool]$wanted) {
    $path = Join-Path $folder 'Eyegor.lnk'
    if (-not $wanted) { Remove-Item $path -ErrorAction SilentlyContinue; return }
    $lnk = $shell.CreateShortcut($path)
    $lnk.TargetPath = $exe
    $lnk.WorkingDirectory = $InstallDir
    $lnk.Description = 'Eyegor, the walking-eyeball break buddy'
    $lnk.Save()
}
Set-Shortcut ([Environment]::GetFolderPath('Programs')) $addMenu
Set-Shortcut ([Environment]::GetFolderPath('Startup')) $atLogin

Start-Process $exe
Write-Host ""
Write-Host "Eyegor is installed in: $InstallDir"
Write-Host ("Start menu entry: " + $(if ($addMenu) { 'yes' } else { 'no' }))
Write-Host ("Starts at login:  " + $(if ($atLogin) { 'yes' } else { 'no' }) + "   (change any time: right-click Eyegor > Settings)")
