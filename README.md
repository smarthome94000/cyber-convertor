# CYBER V.0.3

Windows 10/11 (64-bit) media converter, downloader and player. Offline-conversion beta. Android/iPhone are future editions, not included.

## Install

Download `CYBER-V.0.3-Setup.exe` from [Releases](https://github.com/smarthome94000/cyber-convertor/releases) when the Windows build completes. The installer is unsigned; verify the SHA-256 hash supplied with the release. The installer contains compiled FFmpeg 9.1, FFprobe and the necessary codec DLLs. Windows setup and local conversion require no internet, WinGet, separate FFmpeg installation, or PATH changes. The source archive and checksums are available beside the installer. VLC remains a separate optional dependency for playback, and the Download section requires internet. The Install media engines button is optional for VLC or repair; Locate FFmpeg remains a fallback.

The app can be removed using Settings > Apps > Installed apps. The built-in FFmpeg engine is removed with the app. Any earlier separately downloaded engine under %LOCALAPPDATA%\CYBER\engines is retained. VLC is a separately installed package. CYBER retains your source media and output files when uninstalled.

## Four tabs

- **Download:** authorized HTTP(S) media URLs, quality limit, save location, optional conversion. yt-dlp supports many public sources; no guarantees for any particular provider, DRM, or private content.
- **Convert:** drag/drop or browse, batch queue, MP4, AVI/Xvid, WMV, MOV, MKV, WebM, 3GP, MP3, WAV, FLAC, M4A, OGG; iPhone/iPad, Android, iPod and PSP presets. High, Balanced, Small file and Custom quality. Adjust size, encoding speed, frame rate, bitrate, volume and trim times. Device presets impose compatible size limits; old hardware compatibility is not guaranteed. Files are transcoded, not simply renamed. Sources are preserved; output collisions get numbered suffixes.
- **Activity:** sequential background jobs, progress, speed, time estimate, cancellation, completed and failed job history, open output and preview.
- **Play:** local VLC playback, file and folder picker, media listing, volume, seek, stop and fullscreen (Esc exits).

The download component does not circumvent DRM/access restrictions. Only save materials you own or have permission to download.

## Development

Python 3.12, CustomTkinter, tkinterdnd2, python-vlc, yt-dlp and FFmpeg/FFprobe. VLC's native 64-bit library is required for embedded playback on Windows.

```powershell
python -m pip install -r requirements.txt
.\install-engines.ps1
python app.py
```

To package on Windows, run `build-ffmpeg-windows.sh` inside an MSYS2 UCRT64 shell (dependencies listed in the Windows Actions workflow). The recipe verifies the exact FFmpeg 9.1 source hash from the supplied archive, compiles both executables, gathers required DLLs and matching sources. Install Inno Setup 6 and run `./build-windows.ps1`. The GitHub Actions Windows runner also builds, installs the result in a disposable folder, checks engines without MSYS2 on PATH, uploads artifacts and publishes the prerelease. Workflows publish only if the version does not already exist; later releases require a version bump. Source, output and history are never uploaded by the app.

## Status

This is an early beta. Conversion engine smoke checks included; Windows GUI, playback and downloads still need user validation; third-party engine capabilities vary. See [PROJECT-STATUS.md](PROJECT-STATUS.md) for development checkpoints.
