$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot
function Invoke-Step {
    param([scriptblock]$Action)
    & $Action
    if ($LASTEXITCODE -ne 0) { throw "Build command failed (exit $LASTEXITCODE)" }
}
Invoke-Step { python -m pip install -r requirements.txt "pyinstaller>=6,<7" }
Invoke-Step { python -m PyInstaller --noconfirm --clean --onedir --windowed --name CYBER --collect-all customtkinter --collect-all tkinterdnd2 app.py }
Invoke-Step { python -m PyInstaller --noconfirm --clean --onefile --console --name cyber-download --collect-all yt_dlp download_worker.py }
Copy-Item dist\cyber-download.exe dist\CYBER\cyber-download.exe -Force
Copy-Item install-engines.ps1 dist\CYBER\install-engines.ps1 -Force
$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
$path = if ($compiler) { $compiler.Source } else { "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
if (-not (Test-Path $path)) { throw "Install Inno Setup 6 before running this script." }
Invoke-Step { & $path installer.iss }
$file = "release\CYBER-v0.0.1-Setup.exe"
if (-not (Test-Path $file)) { throw "Installer was not produced." }
(Get-FileHash $file -Algorithm SHA256).Hash.ToLower() + "  CYBER-v0.0.1-Setup.exe" | Set-Content release\SHA256SUMS.txt -Encoding ascii
Write-Host "Installer created: $file"
