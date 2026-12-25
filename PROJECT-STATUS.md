# CYBER V.0.2 — FFmpeg repair

Checkpoint: 2026-12-25. User reported v0.0.1 opens but FFmpeg is missing. Implemented a direct, verified FFmpeg/FFprobe setup and stronger engine discovery for Windows 10/11 x64. All four existing sections retained.

- Download FFmpeg directly from Gyan's release essentials ZIP; verify the provider SHA-256, then test both executable versions before installing into %LOCALAPPDATA%/CYBER/engines/ffmpeg/bin.
- FFmpeg conversion no longer requires WinGet or inherited PATH. Detect compatible FFmpeg pairs in existing package folders, refreshed registry PATH, app engine directory, or a manually chosen folder.
- New Locate FFmpeg button, immediate status refresh after successful setup, actionable installation prompt and setup log.
- Optional VLC installation is independent of FFmpeg success. An initial internet connection is necessary to obtain FFmpeg unless manually located.
- Local generated-media conversion smoke test and Windows CI smoke test included. Windows direct engine installation, conversion smoke checks, packaging and release all completed successfully (Actions run 51839490235). Published installer CYBER-V.0.2-Setup.exe (34,537,954 bytes): https://github.com/smarthome94000/cyber-convertor/releases/download/v0.2/CYBER-V.0.2-Setup.exe

Next: user validates the published V.0.2 on their PC; address feedback in CYBER V.0.3. Naming convention from now on: CYBER V.0.1, CYBER V.0.2, CYBER V.0.3, etc. No mobile release yet.
