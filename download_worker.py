"""Packaged as a dedicated console subprocess, so the activity queue can stop it."""
from yt_dlp import main
if __name__ == '__main__':
    main()
