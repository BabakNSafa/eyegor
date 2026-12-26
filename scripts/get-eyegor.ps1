# One-line Eyegor install for Windows:
#   irm https://raw.githubusercontent.com/BabakNSafa/eyegor/main/scripts/get-eyegor.ps1 | iex
#
# Downloads the latest release from GitHub, checks it against the SHA-256 checksum that
# GitHub publishes, then runs the normal installer, which asks where to install, whether to
# add a Start-menu entry and whether to start at login. Nothing else is changed.
& {
    $ErrorActionPreference = 'Stop'
    $ProgressPreference = 'SilentlyContinue'
    [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
    $repo = 'BabakNSafa/eyegor'
    $headers = @{ 'User-Agent' = 'Eyegor-installer'; 'Accept' = 'application/vnd.github+json' }

    Write-Host 'Looking up the latest Eyegor release...'
    $rel = Invoke-RestMethod -Headers $headers "https://api.github.com/repos/$repo/releases/latest"
    $asset = $rel.assets | Where-Object { $_.name -eq 'Eyegor-Windows.zip' } | Select-Object -First 1
    if (-not $asset) { throw "Release $($rel.tag_name) has no Windows download." }
    if (-not ($asset.digest -match '^sha256:([0-9a-fA-F]{64})$')) {
        throw 'GitHub did not publish a checksum for this download, so it was not installed.'
    }
    $want = $Matches[1]

    $work = Join-Path ([IO.Path]::GetTempPath()) ('eyegor-' + [guid]::NewGuid().ToString('N'))
    New-Item -ItemType Directory $work | Out-Null
    try {
        $zip = Join-Path $work 'Eyegor-Windows.zip'
        Write-Host "Downloading Eyegor $($rel.tag_name)..."
        Invoke-WebRequest -UseBasicParsing -Headers $headers $asset.browser_download_url -OutFile $zip
        $got = (Get-FileHash $zip -Algorithm SHA256).Hash
        if ($got -ne $want.ToUpper()) { throw 'The download did not match GitHub''s checksum, so it was not installed.' }
        Write-Host 'Checksum OK.'
        Expand-Archive $zip -DestinationPath (Join-Path $work 'app')
        & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $work 'app\install-windows.ps1')
    }
    finally {
        Remove-Item -Recurse -Force $work -ErrorAction SilentlyContinue
    }
}
