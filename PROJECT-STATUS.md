# CYBER v0.0.1

Checkpoint: 2026-12-25. Design requirements captured; implementation, installer, testing and publication pending.

Windows 10/11 installable beta first; Android/iPhone later. User will test the beta.

Centered CYBER header, solid charcoal background, white text, blue buttons. No Help, Facebook Share, ads or paid locks. Four tabs inspired by supplied YTD screenshots:
- Download: authorized URLs, paste, quality, destination, optional automatic conversion.
- Convert: batch files, MP4, AVI, WMV, MOV, MKV, WebM, 3GP, MP3, WAV, FLAC; legacy device and Android presets; manual resolution, bitrate, frame rate, quality, trim, volume 0–200%; preserve originals and avoid overwrites.
- Activity: progress, speed, status, ETA, cancellation and history.
- Play: folder browser, media list, playback, seeking, volume, fullscreen.

Architecture: Python CustomTkinter, subprocess FFmpeg/FFprobe, format-specific codecs, yt-dlp, LibVLC, PyInstaller. Windows build environment required for installer. Target installer CYBER-v0.0.1-Setup.exe.

Next: implement application, package Windows beta and publish for user testing. Save checkpoints approximately every 15 minutes during active work and at major milestones. No background build currently running.
