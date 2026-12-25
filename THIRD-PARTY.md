# Third-party components

CYBER uses Python and packages the Python runtime and these Python dependencies with PyInstaller. Their respective licenses apply and are included in the distribution metadata and upstream source projects.

- Python: https://www.python.org/psf/license/
- CustomTkinter (MIT): https://github.com/TomSchimansky/CustomTkinter
- tkinterdnd2 (MIT; includes TkDnD under its own license): https://github.com/Eliav2/tkinterdnd2
- python-vlc (LGPL): https://github.com/oaubert/python-vlc
- yt-dlp (Unlicense and third-party notices): https://github.com/yt-dlp/yt-dlp
- PyInstaller (GPL with distribution exception): https://pyinstaller.org/

The setup obtains the following separately distributed native engines directly from their providers (FFmpeg via checked ZIP download; VLC via Microsoft WinGet when available), rather than redistributing native binary builds:
- FFmpeg and FFprobe: https://ffmpeg.org/ and https://www.gyan.dev/ffmpeg/builds/
- VLC: https://www.videolan.org/vlc/

FFmpeg and VLC are used as external media engines and retain their own upstream licenses. CYBER is not affiliated with these projects.
