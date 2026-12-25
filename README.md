# CYBER v0.0.1

Windows 10/11 (64-bit) media converter, downloader and player. First beta, not yet user-tested. Android/iPhone are future editions, not included.

## Install

Download `CYBER-v0.0.1-Setup.exe` from [Releases](https://github.com/smarthome94000/cyber-convertor/releases) when the Windows build completes. The installer is unsigned; verify the SHA-256 hash supplied with the release. It detects existing engines and offers to install FFmpeg and VLC through the Windows WinGet package manager. The initial setup needs the internet if these are not already installed; once installed, local conversion and playback are offline.

The app can be removed using Settings > Apps > Installed apps. FFmpeg and VLC are separately installed packages and may be uninstalled separately. CYBER retains your source media and output files when uninstalled.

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

To package on Windows, install Inno Setup 6 and run `./build-windows.ps1`. The GitHub Actions Windows runner also builds, uploads an artifact and publishes the first prerelease. Workflows publish only if the version does not already exist; later releases require a version bump. Source, output and history are never uploaded by the app.

## Status

This is an early beta. Source syntax checked, but the Windows GUI, native playback, downloads and installer need user validation; third-party engine capabilities vary. See [PROJECT-STATUS.md](PROJECT-STATUS.md) for development checkpoints.
