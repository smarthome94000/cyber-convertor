# CYBER V.0.3 — offline conversion

Checkpoint: 2026-12-25. User provided ffmpeg-9.1.tar.xz and approved an offline Windows setup with FFmpeg included. Preserve the V.0.2 four-tab design and existing conversion formats.

- Verified supplied archive has FFmpeg 9.1 source; SHA-256 1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433.
- Added Windows MSYS2 build recipe to verify matching upstream source, build FFmpeg/FFprobe with codec libraries, copy imported DLLs, package corresponding source archives/config and license notices.
- Installer no longer runs any network-dependent engine download. Bundled engines selected first. Optional VLC or manual repair remain available from the app; VLC itself is not bundled.
- Local conversion smoke tests passed for MP4, AVI, WMV, MOV, MKV, WebM, 3GP, MP3, WAV, FLAC, M4A and OGG. Windows bundled-engine and post-install smoke checks included in CI.
- Build is running in GitHub Actions run 51841027825: https://github.com/smarthome94000/cyber-convertor/actions/runs/51841027825. Completed successfully: source compilation, bundled-engine smoke tests with MSYS2 removed from PATH, Windows packaging, silent install and installed-engine smoke tests, and prerelease publication. Installer: https://github.com/smarthome94000/cyber-convertor/releases/download/v0.3/CYBER-V.0.3-Setup.exe (58,116,955 bytes; SHA256 eb5d497138922e6e9d1cc741966818a6464f660481b21cb3f06d9bf0212498d8). Corresponding source archive and SHA256SUMS.txt are published alongside. User native GUI testing remains pending. Naming convention CYBER V.0.1, V.0.2, V.0.3, etc.

Next: receive feedback on the published V.0.3 installer, diagnose any issue reported on the user's Windows PC. Save source and major milestones to this repository.
