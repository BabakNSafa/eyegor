# Removes Eyegor, its shortcuts and its settings. Your research facts file in Documents\Eyegor is kept.
Get-Process Eyegor -ErrorAction SilentlyContinue | Stop-Process
foreach ($folder in @([Environment]::GetFolderPath('Startup'), [Environment]::GetFolderPath('Programs'))) {
    Remove-Item (Join-Path $folder 'Eyegor.lnk') -ErrorAction SilentlyContinue
}
Start-Sleep -Milliseconds 500
Remove-Item (Join-Path $env:LOCALAPPDATA 'Programs\Eyegor') -Recurse -Force -ErrorAction SilentlyContinue
Write-Host 'Eyegor removed. (Documents\Eyegor\eyegor_facts.json was kept.)'
