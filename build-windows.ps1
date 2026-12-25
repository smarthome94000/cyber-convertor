$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Invoke-Step {
    param([scriptblock]$Action)
    & $Action
    if ($LASTEXITCODE -ne 0) { throw "Build command failed (exit $LASTEXITCODE)" }
}
$engine = Join-Path $PSScriptRoot "engine-bundle"
foreach ($name in @("ffmpeg.exe","ffprobe.exe")) {
    if (-not (Test-Path (Join-Path $engine "bin\$name"))) { throw "Offline FFmpeg bundle is missing. Build it first in MSYS2 UCRT64." }
}
if (-not (Test-Path "release\CYBER-V.0.3-FFmpeg-source.tar")) { throw "Matching FFmpeg source bundle is missing." }
Invoke-Step { python -m pip install -r requirements.txt "pyinstaller>=6,<7" }
Invoke-Step { python -m PyInstaller --noconfirm --clean --onedir --windowed --name CYBER --collect-all customtkinter --collect-all tkinterdnd2 app.py }
Invoke-Step { python -m PyInstaller --noconfirm --clean --onefile --console --name cyber-download --collect-all yt_dlp download_worker.py }
Copy-Item dist\cyber-download.exe dist\CYBER\cyber-download.exe -Force
Copy-Item install-engines.ps1 dist\CYBER\install-engines.ps1 -Force
$target = "dist\CYBER\engines\ffmpeg"
New-Item -ItemType Directory -Force -Path $target | Out-Null
Copy-Item -Path "$engine\*" -Destination $target -Recurse -Force
$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
$path = if ($compiler) { $compiler.Source } else { "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $path)) { throw "Install Inno Setup 6 before running this script." }
Invoke-Step { & $path installer.iss }
$file = "release\CYBER-V.0.3-Setup.exe"
if (-not (Test-Path $file)) { throw "Installer was not produced." }
@("CYBER-V.0.3-Setup.exe","CYBER-V.0.3-FFmpeg-source.tar") | ForEach-Object {
    (Get-FileHash "release\$_" -Algorithm SHA256).Hash.ToLower() + "  $_"
} | Set-Content release\SHA256SUMS.txt -Encoding ascii
Write-Host "Installer created: $file"
