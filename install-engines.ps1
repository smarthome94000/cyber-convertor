$ErrorActionPreference = "Stop"
Write-Host "CYBER — setup media engines"
Write-Host "A one-time internet connection is required to install FFmpeg and VLC from WinGet."
if (-not (Get-Command winget.exe -ErrorAction SilentlyContinue)) {
    Write-Host "WinGet is unavailable. Install or update App Installer from the Microsoft Store, then run this setup again." -ForegroundColor Yellow
    Write-Host "Official engine downloads: https://www.ffmpeg.org/ and https://www.videolan.org/vlc/"
    Read-Host "Press Enter to exit"
    exit 1
}
$failed = @()
foreach ($id in @("Gyan.FFmpeg", "VideoLAN.VLC")) {
    Write-Host "Checking $id..."
    & winget.exe list --id $id --exact --accept-source-agreements --disable-interactivity | Out-Host
    if ($LASTEXITCODE -eq 0) { continue }
    Write-Host "Installing $id..."
    & winget.exe install --id $id --exact --source winget --architecture x64 --silent --accept-package-agreements --accept-source-agreements --disable-interactivity
    if ($LASTEXITCODE -ne 0) { $failed += $id }
}
if ($failed.Count -gt 0) {
    Write-Host "Could not install: $($failed -join ', '). Try again from CYBER, or install these engines from their official websites." -ForegroundColor Yellow
    Read-Host "Press Enter to exit"
    exit 1
}
Write-Host "Media engines ready. Restart CYBER if it does not detect them immediately."
