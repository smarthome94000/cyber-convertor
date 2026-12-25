param([switch]$FFmpegOnly, [string]$EngineRoot, [switch]$NonInteractive)
$ErrorActionPreference = "Stop"
if (-not $EngineRoot) { $EngineRoot = Join-Path $env:LOCALAPPDATA "CYBER\engines" }
$bin = Join-Path $EngineRoot "ffmpeg\bin"
$ffmpeg = Join-Path $bin "ffmpeg.exe"
$ffprobe = Join-Path $bin "ffprobe.exe"
$log = Join-Path $env:LOCALAPPDATA "CYBER\engine-install.log"
New-Item -ItemType Directory -Force -Path (Split-Path $log) | Out-Null
function Write-Status([string]$Text) {
    Write-Host $Text
    Add-Content -LiteralPath $log -Value ("{0:u} {1}" -f (Get-Date), $Text) -Encoding UTF8
}
function Test-Pair([string]$Folder) {
    foreach ($name in @("ffmpeg.exe","ffprobe.exe")) {
        $exe = Join-Path $Folder $name
        if (-not (Test-Path -LiteralPath $exe -PathType Leaf)) { return $false }
        & $exe -version *> $null
        if ($LASTEXITCODE -ne 0) { return $false }
    }
    return $true
}
Write-Status "CYBER - FFmpeg setup / repair"
try {
    $builtIn = Join-Path $PSScriptRoot "engines\ffmpeg\bin"
    if (Test-Pair $builtIn) {
        $bin = $builtIn
        Write-Status "Bundled FFmpeg and FFprobe already verified. No FFmpeg download is needed."
    }
    if (-not (Test-Pair $bin)) {
        [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
        $temp = Join-Path ([System.IO.Path]::GetTempPath()) ("cyber-ffmpeg-" + [Guid]::NewGuid().ToString("N"))
        New-Item -ItemType Directory -Path $temp | Out-Null
        try {
            $archive = Join-Path $temp "ffmpeg.zip"
            $checksum = Join-Path $temp "ffmpeg.sha256"
            $uri = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
            $ProgressPreference = "SilentlyContinue"
            Write-Status "Downloading FFmpeg and FFprobe from the Windows build provider (about 113 MB)..."
            Invoke-WebRequest -UseBasicParsing -Uri "$uri.sha256" -OutFile $checksum -TimeoutSec 90
            Invoke-WebRequest -UseBasicParsing -Uri $uri -OutFile $archive -TimeoutSec 600
            $hashText = Get-Content -LiteralPath $checksum -Raw
            $expected = [Regex]::Match($hashText, '(?i)\b[0-9a-f]{64}\b').Value
            if (-not $expected) { throw "The provider's SHA-256 checksum could not be read." }
            $actual = (Get-FileHash -LiteralPath $archive -Algorithm SHA256).Hash
            if ($expected -ne $actual) { throw "The downloaded archive failed SHA-256 verification. Nothing was installed; try again." }
            Write-Status "SHA-256 verified. Extracting media engines..."
            Expand-Archive -LiteralPath $archive -DestinationPath (Join-Path $temp "extract")
            $source = Get-ChildItem -LiteralPath (Join-Path $temp "extract") -Recurse -File -Filter "ffmpeg.exe" | Select-Object -First 1
            if (-not $source) { throw "FFmpeg executable was not found in the archive." }
            if (-not (Test-Pair $source.Directory.FullName)) { throw "The downloaded FFmpeg/FFprobe executables failed their version check." }
            New-Item -ItemType Directory -Force -Path $bin | Out-Null
            Copy-Item -LiteralPath $source.FullName -Destination $ffmpeg -Force
            Copy-Item -LiteralPath (Join-Path $source.Directory.FullName "ffprobe.exe") -Destination $ffprobe -Force
            $license = Join-Path $source.Directory.Parent.FullName "LICENSE"
            if (Test-Path -LiteralPath $license) { Copy-Item -LiteralPath $license -Destination (Join-Path $EngineRoot "ffmpeg\LICENSE") -Force }
        } finally {
            if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Recurse -Force }
        }
    }
    if (-not (Test-Pair $bin)) { throw "FFmpeg and FFprobe could not be started after setup." }
    Write-Status "FFmpeg and FFprobe verified and ready in $bin"
} catch {
    Write-Status ("FFmpeg setup failed: " + $_.Exception.Message)
    Write-Status "You can retry this setup or download FFmpeg from https://www.gyan.dev/ffmpeg/builds/ and choose Locate FFmpeg inside CYBER."
    if (-not $NonInteractive) { Read-Host "Press Enter to close" }
    exit 1
}
# Playback dependency is separate: VLC failure must not undo a successful FFmpeg install.
if (-not $FFmpegOnly) {
    try {
        $vlc = Join-Path $env:ProgramFiles "VideoLAN\VLC\vlc.exe"
        if (Test-Path -LiteralPath $vlc) {
            Write-Status "VLC already installed."
        } elseif (Get-Command winget.exe -ErrorAction SilentlyContinue) {
            Write-Status "Installing optional VLC player..."
            & winget.exe install --id VideoLAN.VLC --exact --source winget --architecture x64 --silent --accept-package-agreements --accept-source-agreements --disable-interactivity
            if ($LASTEXITCODE -ne 0) { Write-Status "VLC installation was not completed; conversion is ready. Install 64-bit VLC separately if needed." }
        } else {
            Write-Status "WinGet unavailable. Conversion is ready; optionally install VLC from https://www.videolan.org/vlc/ for playback."
        }
    } catch {
        Write-Status ("Optional VLC setup could not complete: " + $_.Exception.Message)
    }
}
Write-Status "CYBER conversion engine is ready. No restart or PATH modification is needed."
exit 0
