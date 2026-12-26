# Removes Eyegor and its shortcuts. It finds the install folder from the shortcuts,
# or you can pass it:  .\uninstall-windows.ps1 -InstallDir "D:\Apps\Eyegor"
# Your research facts file (Documents\Eyegor\eyegor_facts.json) is kept.
param([string]$InstallDir)

Get-Process Eyegor -ErrorAction SilentlyContinue | Stop-Process
Start-Sleep -Milliseconds 500

$shell = New-Object -ComObject WScript.Shell
foreach ($folder in @([Environment]::GetFolderPath('Startup'), [Environment]::GetFolderPath('Programs'))) {
    $path = Join-Path $folder 'Eyegor.lnk'
    if (Test-Path $path) {
        if (-not $InstallDir) { $InstallDir = Split-Path $shell.CreateShortcut($path).TargetPath }
        Remove-Item $path
    }
}

if ($InstallDir -and (Test-Path (Join-Path $InstallDir 'Eyegor.exe'))) {
    Remove-Item (Join-Path $InstallDir 'Eyegor.exe') -Force
    Remove-Item (Join-Path $InstallDir 'eyegor_data.json') -Force -ErrorAction SilentlyContinue
    if (-not (Get-ChildItem $InstallDir -Force)) { Remove-Item $InstallDir }
    Write-Host "Eyegor removed from $InstallDir."
} else {
    Write-Host 'Shortcuts removed. Could not find Eyegor.exe; pass -InstallDir "<folder>" to remove it too.'
}
Write-Host 'Your research facts file in Documents\Eyegor was kept.'
