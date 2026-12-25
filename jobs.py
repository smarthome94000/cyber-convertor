"""Single-worker job queue; no UI calls from the worker thread."""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
import json
from pathlib import Path
import os
import queue
import re
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from urllib.parse import urlsplit
from engine import ROOT, Options, NO_WINDOW, ffmpeg_path, probe, command, unique_output

APP_DATA = Path(os.getenv('LOCALAPPDATA') or Path.home() / '.local/share') / 'CYBER'
HISTORY = APP_DATA / 'history.json'
TERMINAL = {'Done','Failed','Cancelled','Interrupted'}


@dataclass
class Job:
    name: str
    kind: str
    detail: str
    id: str = field(default_factory=lambda: uuid.uuid4().hex)
    status: str = 'Queued'
    progress: float = 0
    speed: str = '—'
    eta: str = '—'
    size: str = '—'
    output: str = ''
    error: str = ''


def size_label(n: int) -> str:
    if n < 1024:
        return f'{n} B'
    if n < 1024**2:
        return f'{n/1024:.1f} KB'
    if n < 1024**3:
        return f'{n/1024**2:.1f} MB'
    return f'{n/1024**3:.2f} GB'


def time_label(seconds: float) -> str:
    return time.strftime('%H:%M:%S', time.gmtime(max(0,seconds))) if seconds < 86400 else f'{seconds/3600:.1f} h'


def atomic_publish(temp: Path, target: Path) -> Path:
    """Publish only complete output, never replace an existing file."""
    initial = target
    i = 2
    while True:
        try:
            # Same filesystem: temporary directory is created inside destination.
            os.link(temp, target)
            temp.unlink()
            return target
        except FileExistsError:
            target = initial.with_name(f'{initial.stem}_{i}{initial.suffix}')
            i += 1
        except OSError:
            # FAT/exFAT may not support links; reserve exclusively, copy then clean up.
            import shutil
            try:
                out = target.open('xb')
            except FileExistsError:
                target = initial.with_name(f'{initial.stem}_{i}{initial.suffix}')
                i += 1
                continue
            try:
                with out, temp.open('rb') as src:
                    shutil.copyfileobj(src,out)
            except BaseException:
                target.unlink(missing_ok=True)
                raise
            temp.unlink()
            return target


class JobQueue:
    def __init__(self):
        self.jobs: dict[str,Job] = {}
        self.lock = threading.RLock()
        self.events = queue.Queue()
        self.pending = queue.Queue()
        self.cancelled: set[str] = set()
        self.processes: dict[str,subprocess.Popen] = {}
        self._load()
        threading.Thread(target=self._run, daemon=True).start()

    def _load(self):
        try:
            for row in json.loads(HISTORY.read_text(encoding='utf-8')):
                j = Job(**row)
                if j.status not in TERMINAL:
                    j.status = 'Interrupted'
                self.jobs[j.id] = j
        except (OSError,ValueError,TypeError):
            pass

    def _save(self):
        try:
            APP_DATA.mkdir(parents=True,exist_ok=True)
            temp = HISTORY.with_suffix('.tmp')
            temp.write_text(json.dumps([asdict(j) for j in list(self.jobs.values())[-500:]],ensure_ascii=False,indent=2),encoding='utf-8')
            os.replace(temp,HISTORY)
        except OSError:
            pass

    def update(self,j: Job, **values):
        with self.lock:
            for k,v in values.items():
                setattr(j,k,v)
            if 'status' in values:
                self._save()
            self.events.put(j.id)

    def snapshots(self):
        with self.lock:
            return [Job(**asdict(j)) for j in self.jobs.values()]

    def _submit(self,j,fn,*args):
        with self.lock:
            self.jobs[j.id] = j
            self._save()
            self.events.put(j.id)
        self.pending.put((j,fn,args))

    def convert(self,source: Path,destination: Path,options: Options):
        j = Job(source.name,'Convert',options.preset)
        self._submit(j,self._convert,source,destination,options)

    def download(self,url: str,destination: Path,quality: str,auto: Options | None):
        parsed = urlsplit(url)
        if parsed.scheme not in {'http','https'} or not parsed.hostname or parsed.username or parsed.password:
            raise ValueError('Enter a valid HTTP or HTTPS media URL.')
        j = Job(parsed.hostname,'Download',quality)
        self._submit(j,self._download,url,destination,quality,auto)

    def active(self):
        return any(j.status not in TERMINAL for j in self.snapshots())

    def cancel(self,jid):
        with self.lock:
            j = self.jobs.get(jid)
            if not j or j.status in TERMINAL:
                return
            self.cancelled.add(jid)
            proc = self.processes.get(jid)
            self.update(j,status='Cancelling' if proc else 'Cancelled')
        if proc:
            threading.Thread(target=self._terminate,args=(proc,),daemon=True).start()

    def _terminate(self,proc):
        if proc.poll() is not None:
            return
        try:
            if os.name == 'nt':
                subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,creationflags=NO_WINDOW,timeout=10)
            else:
                proc.terminate()
        except (OSError,subprocess.TimeoutExpired):
            try: proc.kill()
            except OSError: pass

    def clear(self):
        with self.lock:
            self.jobs = {i:j for i,j in self.jobs.items() if j.status not in TERMINAL}
            self._save()
            self.events.put('clear')

    def _run(self):
        while True:
            j,fn,args = self.pending.get()
            try:
                with self.lock:
                    if j.id in self.cancelled:
                        continue
                    self.update(j,status='Running')
                fn(j,*args)
                if j.id in self.cancelled:
                    self.update(j,status='Cancelled',speed='—',eta='—')
                else:
                    self.update(j,status='Done',progress=1,eta='—',speed='—')
            except Exception as exc:
                self.update(j,status='Cancelled' if j.id in self.cancelled else 'Failed',error=str(exc),speed='—',eta='—')
            finally:
                self.cancelled.discard(j.id)
                self.pending.task_done()

    def _stream(self,j,args,callback):
        with self.lock:
            if j.id in self.cancelled:
                raise RuntimeError('Cancelled')
            proc = subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                    text=True,encoding='utf-8',errors='replace',bufsize=1,
                                    stdin=subprocess.DEVNULL,creationflags=NO_WINDOW)
            self.processes[j.id] = proc
        tail = []
        try:
            assert proc.stdout
            for line in proc.stdout:
                line = line.strip()
                if line:
                    tail.append(line); tail = tail[-10:]
                    callback(line)
            code = proc.wait()
            if j.id in self.cancelled:
                raise RuntimeError('Cancelled')
            if code != 0:
                raise RuntimeError('\n'.join(tail) or f'Process exited with code {code}.')
        finally:
            if proc.poll() is None:
                self._terminate(proc)
                proc.wait()
            with self.lock:
                self.processes.pop(j.id,None)

    def _convert(self,j,source,destination,options):
        if not source.is_file():
            raise ValueError('Input file no longer exists.')
        destination.mkdir(parents=True,exist_ok=True)
        info = probe(source)
        with tempfile.TemporaryDirectory(prefix='.cyber-',dir=destination) as td:
            final = unique_output(source,destination,options.extension)
            temp = Path(td) / ('output.' + options.extension)
            args,duration = command(source,temp,options,info)
            values = {}
            def progress(line):
                if '=' not in line: return
                k,v = line.split('=',1)
                values[k] = v
                if k == 'progress':
                    try: elapsed = float(values.get('out_time_us','0'))/1e6
                    except ValueError: elapsed = 0
                    speed = values.get('speed','—').strip()
                    try: factor = float(speed.rstrip('x'))
                    except ValueError: factor = 0
                    eta = time_label((duration-elapsed)/factor) if duration and factor>0 else '—'
                    try: size = size_label(int(values.get('total_size','0')))
                    except ValueError: size = '—'
                    self.update(j,progress=min(.99,max(0,elapsed/duration)) if duration else 0,speed=speed,eta=eta,size=size)
            self._stream(j,args,progress)
            if j.id in self.cancelled:
                return
            result = atomic_publish(temp,final)
            self.update(j,output=str(result),size=size_label(result.stat().st_size))

    def _download(self,j,url,destination,quality,auto):
        destination.mkdir(parents=True,exist_ok=True)
        exe = ROOT / ('cyber-download.exe' if os.name == 'nt' else 'cyber-download')
        prefix = [str(exe)] if exe.is_file() else [sys.executable,'-m','yt_dlp']
        if getattr(sys,'frozen',False) and not exe.is_file():
            raise RuntimeError('The packaged download component is missing. Reinstall CYBER.')
        with tempfile.TemporaryDirectory(prefix='.cyber-',dir=destination) as td:
            directory = Path(td)
            cap = {'1080p':1080,'720p':720,'480p':480}.get(quality)
            fmt = f'bv*[height<={cap}]+ba/b[height<={cap}]/ba' if cap else 'bv*+ba/b'
            args = prefix + ['--ignore-config','--no-playlist','--no-overwrites','--no-mtime','--newline','--windows-filenames',
                '--ffmpeg-location',str(Path(ffmpeg_path()).parent),'-f',fmt,'--merge-output-format','mkv','--match-filter','!is_live',
                '--progress-template','download:CYBER_PROGRESS:%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s|%(progress._total_bytes_str)s',
                '--print','after_move:CYBER_FILE:%(filepath)s','--no-simulate','--progress','-o',str(directory/'%(title).150B [%(id)s].%(ext)s'),'--',url]
            files = []
            def progress(line):
                if line.startswith('CYBER_PROGRESS:'):
                    parts=line.removeprefix('CYBER_PROGRESS:').split('|')
                    if len(parts)==4:
                        m=re.search(r'[\d.]+',parts[0])
                        self.update(j,progress=min(.99,float(m.group())/100) if m else 0,speed=parts[1].strip(),eta=parts[2].strip(),size=parts[3].strip())
                elif line.startswith('CYBER_FILE:'):
                    files.append(Path(line.removeprefix('CYBER_FILE:')))
            self._stream(j,args,progress)
            if j.id in self.cancelled: return
            candidates = [p for p in files if p.is_file() and p.resolve().parent == directory.resolve()]
            if not candidates:
                raise RuntimeError('Download finished without an output file.')
            for file in candidates:
                result = atomic_publish(file,destination/file.name)
                self.update(j,name=result.name,output=str(result),size=size_label(result.stat().st_size))
                if auto:
                    self.convert(result,destination,auto)
