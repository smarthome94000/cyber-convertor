# CYBER v0.0.1

Checkpoint: 2026-12-25. Windows desktop beta implementation uploaded to the repository. First Windows installer build requested through GitHub Actions; confirm build/release status before calling installer published. User will test actual native GUI. Android/iPhone remain future work.

## Implemented source

- Original charcoal desktop design, centered CYBER branding, four tabs (Download, Convert, Activity, Play), no ads, Help/social links or paid locks.
- FFmpeg/FFprobe command engine: format-aware codecs for MP4, AVI, WMV, MOV, MKV, WebM, 3GP, MP3, WAV, FLAC, M4A, OGG; legacy/mobile presets; quality/resolution, bitrate, FPS, trim, speed, volume, safe unique output.
- TkinterDnD file drop, batch queues, job cancellation, progress, persisted activity history.
- yt-dlp subprocess for authorized downloads and optional follow-up conversion; no DRM bypass.
- LibVLC playback and folder media listing, transport, seeking, volume, fullscreen.
- PyInstaller/Inno Setup build, engine bootstrap script, Windows GitHub Actions release workflow.

## Validation and open items
- Native Windows interface, installer, downloads and actual VLC playback **not yet tested**.
- First installation may need internet to install FFmpeg and VLC through WinGet; afterward local media operations are offline. Installer is unsigned.
- Confirm Actions build + release link; if setup dependencies are missing, use engine installer or official packages.
- User will test beta; fix reported issues in next versions. Mobile edition later.

Next: verify CI packaging and release status, then receive user feedback. Keep checkpoints approximately every 15 minutes during active work and at major milestones. No background ChatGPT work is running when the conversation is inactive.
