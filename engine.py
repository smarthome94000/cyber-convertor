"""FFmpeg command construction and engine discovery — independent of the desktop UI."""
from __future__ import annotations
import json
import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path

VERSION = '0.0.1'
ROOT = Path(sys.executable).parent if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent
AUDIO_FORMATS = {'mp3', 'wav', 'flac', 'm4a', 'ogg'}
FORMATS = {
    'MP4 (H.264)': 'mp4', 'AVI': 'avi', 'WMV': 'wmv', 'MOV (QuickTime)': 'mov',
    'MKV': 'mkv', 'WebM': 'webm', '3GP': '3gp', 'MP3 audio': 'mp3',
    'WAV audio': 'wav', 'FLAC audio': 'flac', 'M4A audio': 'm4a', 'OGG audio': 'ogg',
    'iPhone / iPad': 'mp4', 'Android': 'mp4', 'iPod (legacy)': 'mp4', 'PSP (legacy)': 'mp4',
}
MEDIA_EXTENSIONS = {'.' + ext for ext in FORMATS.values()} | {'.m4v','.mpeg','.mpg','.ts','.m2ts','.vob','.wma','.aac','.opus','.asf','.xvid','.flv','.mts','.mka'}
NO_WINDOW = getattr(subprocess, 'CREATE_NO_WINDOW', 0)


def find_engine(name: str) -> str | None:
    exe = name + ('.exe' if os.name == 'nt' else '')
    roots = [ROOT, ROOT / 'engines', ROOT / 'engines' / 'ffmpeg' / 'bin']
    if os.name == 'nt':
        local = Path(os.environ.get('LOCALAPPDATA', str(Path.home() / 'AppData/Local')))
        roots += [local / 'Microsoft/WinGet/Links', Path(os.environ.get('ProgramData','C:/ProgramData')) / 'chocolatey/bin']
        packages = local / 'Microsoft/WinGet/Packages'
        if packages.is_dir() and name in {'ffmpeg','ffprobe'}:
            for package in packages.glob('Gyan.FFmpeg*'):
                roots.extend(p.parent for p in package.rglob(exe))
        for base in [Path(os.environ.get('ProgramFiles','C:/Program Files')), Path(os.environ.get('ProgramFiles(x86)','C:/Program Files (x86)'))]:
            roots.append(base / 'VideoLAN/VLC')
    for root in roots:
        p = root / exe
        if p.is_file():
            return str(p)
    return shutil.which(name)


def ffmpeg_path() -> str:
    path = find_engine('ffmpeg')
    if not path:
        raise RuntimeError('FFmpeg is not installed. Use Install media engines, then restart CYBER if needed.')
    return path


def probe(path: Path) -> dict:
    ffprobe = find_engine('ffprobe')
    if not ffprobe:
        raise RuntimeError('FFprobe is missing. Install the FFmpeg media engines.')
    result = subprocess.run([ffprobe, '-v','error','-show_format','-show_streams','-of','json',str(path)],
                            capture_output=True, text=True, encoding='utf-8', errors='replace',
                            timeout=30, creationflags=NO_WINDOW)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Could not read media file.')
    return json.loads(result.stdout)


def parse_time(value: str) -> float | None:
    value = value.strip()
    if not value:
        return None
    parts = value.split(':')
    if len(parts) > 3 or any(not p.strip() for p in parts):
        raise ValueError('Use seconds or HH:MM:SS for trim times.')
    try:
        result = sum(float(p) * (60 ** i) for i,p in enumerate(reversed(parts)))
    except ValueError:
        raise ValueError('Use seconds or HH:MM:SS for trim times.') from None
    if not 0 <= result < 1e9 or any(not 0 <= float(p) < 60 for p in parts[1:]):
        raise ValueError('Invalid trim time.')
    return result


@dataclass(frozen=True)
class Options:
    preset: str = 'MP4 (H.264)'
    quality: str = 'Balanced'
    resolution: str = 'Original'
    fps: int | None = None
    bitrate: int | None = None
    audio_bitrate: int = 192
    volume: int = 100
    start: float | None = None
    end: float | None = None
    speed: str = 'Fast'
    crf: int | None = None

    @property
    def extension(self) -> str:
        return FORMATS[self.preset]

    def validate(self) -> None:
        if self.preset not in FORMATS or self.quality not in {'High','Balanced','Small file','Custom'}:
            raise ValueError('Choose a supported format and quality.')
        if self.start is not None and self.start < 0 or self.end is not None and self.end <= (self.start or 0):
            raise ValueError('End time must be after start time.')
        if self.fps is not None and not 1 <= self.fps <= 120:
            raise ValueError('Frame rate must be 1–120 fps.')
        if self.bitrate is not None and not 64 <= self.bitrate <= 100000:
            raise ValueError('Video bitrate must be 64–100000 kbps.')
        if not 32 <= self.audio_bitrate <= 320 or not 0 <= self.volume <= 200:
            raise ValueError('Invalid audio bitrate or volume.')
        if self.crf is not None and not 0 <= self.crf <= 51:
            raise ValueError('Quality CRF must be 0–51.')
        if self.resolution not in {'Original','2160p','1080p','720p','480p','360p','240p'}:
            raise ValueError('Unknown resolution.')


def command(source: Path, output: Path, opts: Options, info: dict, executable: str | None = None) -> tuple[list[str], float]:
    opts.validate()
    streams = info.get('streams', [])
    has_video = any(s.get('codec_type') == 'video' and not s.get('disposition',{}).get('attached_pic') for s in streams)
    has_audio = any(s.get('codec_type') == 'audio' for s in streams)
    ext = opts.extension
    if ext in AUDIO_FORMATS and not has_audio:
        raise ValueError('This file has no audio track.')
    if ext not in AUDIO_FORMATS and not has_video:
        raise ValueError('This file has no video track. Choose an audio output format.')
    try:
        total = float(info.get('format',{}).get('duration',0))
    except (ValueError,TypeError):
        total = 0
    start = opts.start or 0
    if total > 0 and (start >= total or (opts.end is not None and opts.end > total + 0.1)):
        raise ValueError('Trim times are outside the duration of this file.')
    duration = (opts.end - start) if opts.end is not None else max(0,total-start)
    args = [executable or ffmpeg_path(),'-hide_banner','-nostdin','-n','-loglevel','error','-progress','pipe:1','-nostats']
    if start:
        args += ['-ss',str(start)]
    args += ['-i',str(source)]
    if opts.end is not None:
        args += ['-t',str(duration)]
    quality_crf = {'High':18,'Balanced':23,'Small file':29,'Custom':23}[opts.quality]
    crf = opts.crf if opts.quality == 'Custom' and opts.crf is not None else quality_crf
    qscale = {'High':2,'Balanced':4,'Small file':8,'Custom':4}[opts.quality]
    video_rate = opts.bitrate if opts.quality == 'Custom' else None
    audio_rate = opts.audio_bitrate
    if opts.quality == 'Small file' and audio_rate == 192:
        audio_rate = 128
    if ext in AUDIO_FORMATS:
        args += ['-vn','-map','0:a:0']
        codec = {'mp3':'libmp3lame','wav':'pcm_s16le','flac':'flac','m4a':'aac','ogg':'libvorbis'}[ext]
        args += ['-c:a',codec]
        if ext not in {'wav','flac'}:
            args += ['-b:a',f'{audio_rate}k']
    else:
        args += ['-map','0:V:0','-map','0:a:0?','-sn','-dn']
        if ext in {'mp4','mov','mkv'}:
            args += ['-c:v','libx264','-preset',{'Fast':'fast','Balanced':'medium','Smallest':'slow'}.get(opts.speed,'fast'), '-pix_fmt','yuv420p']
            args += ['-b:v',f'{video_rate}k'] if video_rate else ['-crf',str(crf)]
            if opts.preset in {'PSP (legacy)','iPod (legacy)'}:
                args += ['-profile:v','baseline','-level:v','3.0']
            args += ['-c:a','aac','-b:a',f'{min(audio_rate,160) if opts.preset in {"PSP (legacy)","iPod (legacy)"} else audio_rate}k']
            if ext in {'mp4','mov'}:
                args += ['-movflags','+faststart']
        elif ext == 'avi':
            args += ['-c:v','mpeg4','-vtag','XVID','-pix_fmt','yuv420p']
            args += ['-b:v',f'{video_rate}k'] if video_rate else ['-q:v',str(qscale)]
            args += ['-c:a','libmp3lame','-b:a',f'{audio_rate}k']
        elif ext == 'wmv':
            args += ['-c:v','wmv2','-pix_fmt','yuv420p','-b:v',f'{video_rate or {"High":4500,"Balanced":2000,"Small file":900,"Custom":2000}[opts.quality]}k','-c:a','wmav2','-b:a',f'{audio_rate}k']
        elif ext == 'webm':
            args += ['-c:v','libvpx-vp9','-pix_fmt','yuv420p','-deadline','good','-cpu-used','4']
            args += ['-b:v',f'{video_rate}k'] if video_rate else ['-crf',str(min(63,crf+8)),'-b:v','0']
            args += ['-c:a','libopus','-b:a',f'{audio_rate}k']
        elif ext == '3gp':
            args += ['-c:v','mpeg4','-pix_fmt','yuv420p','-b:v',f'{min(video_rate or 500,1000)}k','-c:a','aac','-b:a','64k','-ar','22050','-ac','1']
        # Always produce even dimensions; device presets fit within a compatible box.
        limits = {'3GP':(352,288),'PSP (legacy)':(480,272),'iPod (legacy)':(640,480),'iPhone / iPad':(1920,1080),'Android':(1920,1080)}
        if opts.preset in limits:
            w,h = limits[opts.preset]
            if opts.resolution != 'Original':
                h = min(h,int(opts.resolution[:-1]))
            args += ['-vf',f"scale=w='min(iw,{w})':h='min(ih,{h})':force_original_aspect_ratio=decrease:force_divisible_by=2"]
        elif opts.resolution != 'Original':
            h = int(opts.resolution[:-1]); args += ['-vf',f"scale=w=-2:h='min(ih,{h})'"]
        else:
            args += ['-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2']
        if opts.fps or opts.preset in {'PSP (legacy)','iPod (legacy)','3GP'}:
            fps = opts.fps or (15 if ext=='3gp' else 30)
            args += ['-r',str(min(fps,30) if opts.preset in {'PSP (legacy)','iPod (legacy)','3GP'} else fps)]
    if has_audio and opts.volume != 100:
        args += ['-af',f'volume={opts.volume/100:.2f}']
    args += [str(output)]
    return args,duration


def unique_output(source: Path, directory: Path, extension: str) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    candidate = directory / f'{source.stem}_converted.{extension}'
    i = 2
    while candidate.exists() or candidate.resolve() == source.resolve():
        candidate = directory / f'{source.stem}_converted_{i}.{extension}'
        i += 1
    return candidate
