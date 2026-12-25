# CYBER V.0.3 — offline conversion

Checkpoint: 2026-12-25. User provided ffmpeg-9.1.tar.xz and approved an offline Windows setup with FFmpeg included. Preserve the V.0.2 four-tab design and existing conversion formats.

- Verified supplied archive has FFmpeg 9.1 source; SHA-256 1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433.
- Added Windows MSYS2 build recipe to verify matching upstream source, build FFmpeg/FFprobe with codec libraries, copy imported DLLs, package corresponding source archives/config and license notices.
- Installer no longer runs any network-dependent engine download. Bundled engines selected first. Optional VLC or manual repair remain available from the app; VLC itself is not bundled.
- Local conversion smoke tests passed for MP4, AVI, WMV, MOV, MKV, WebM, 3GP, MP3, WAV, FLAC, M4A and OGG. Windows bundled-engine and post-install smoke checks included in CI.
- Build is running in GitHub Actions run 51841027825: https://github.com/smarthome94000/cyber-convertor/actions/runs/51841027825. Toolchain setup succeeded; FFmpeg compile is in progress. The workflow publishes automatically if compilation, packaging and installed-engine checks pass. Installer publication is not yet confirmed. User native GUI testing remains pending. Naming convention CYBER V.0.1, V.0.2, V.0.3, etc.

Next: check build and publication, then receive feedback. Save source and major milestones to this repository.
