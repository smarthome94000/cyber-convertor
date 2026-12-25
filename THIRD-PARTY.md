# Third-party components

CYBER uses Python and packages the Python runtime and these Python dependencies with PyInstaller. Their respective licenses apply and are included in the distribution metadata and upstream source projects.

- Python: https://www.python.org/psf/license/
- CustomTkinter (MIT): https://github.com/TomSchimansky/CustomTkinter
- tkinterdnd2 (MIT; includes TkDnD under its own license): https://github.com/Eliav2/tkinterdnd2
- python-vlc (LGPL): https://github.com/oaubert/python-vlc
- yt-dlp (Unlicense and third-party notices): https://github.com/yt-dlp/yt-dlp
- PyInstaller (GPL with distribution exception): https://pyinstaller.org/

## Bundled native FFmpeg (V.0.3)

FFmpeg 9.1 and FFprobe are separate executables invoked through subprocesses, built with GPL-compatible codec libraries under the GPLv3-or-later configuration. They are distributed with their license notices in the installed `engines/ffmpeg/licenses` folder. The exact source archive, FFmpeg build configuration and script, linked-package manifest, MSYS2 matching source-only archives and licenses are provided as `CYBER-V.0.3-FFmpeg-source.tar` next to the installer at https://github.com/smarthome94000/cyber-convertor/releases/tag/v0.3. Source SHA-256 for FFmpeg 9.1: `1a4d394ae63d190a526cd052eb4415c156b5c5e2df37efab41a7de0b8fde2433`.

- FFmpeg and FFprobe: https://ffmpeg.org/
- MSYS2 UCRT64 codec libraries: https://packages.msys2.org/
- Optional VLC: https://www.videolan.org/vlc/ (separate installation, not bundled)

CYBER uses external media engines and is not affiliated with these projects.
