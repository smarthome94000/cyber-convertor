"""Verify both engines and four core formats using generated test footage only."""
import os
from pathlib import Path
import subprocess
import tempfile

from engine import Options, command, ffmpeg_path, find_engine, probe, NO_WINDOW


def run(args):
    r = subprocess.run(args, capture_output=True, text=True, encoding='utf-8', errors='replace', creationflags=NO_WINDOW, timeout=120)
    if r.returncode:
        raise RuntimeError(f'{args[0]} exited with {r.returncode}: {r.stderr[-2000:]}')
    return r.stdout


def main():
    ff = ffmpeg_path()
    fp = find_engine('ffprobe')
    assert fp
    if os.environ.get('CYBER_EXPECT_FFMPEG_DIR'):
        expected = Path(os.environ['CYBER_EXPECT_FFMPEG_DIR']).resolve()
        assert Path(ff).resolve().parent == expected, (ff, expected)
        assert Path(fp).resolve().parent == expected, (fp, expected)
    print('FFmpeg:', ff, flush=True)
    print('FFprobe:', fp, flush=True)
    run([ff,'-version'])
    run([fp,'-version'])
    with tempfile.TemporaryDirectory(prefix='cyber-smoke-') as temp:
        root = Path(temp)
        source = root/'source.mp4'
        # Synthetic color chart and silence. No external media needed.
        run([ff,'-v','error','-f','lavfi','-i','testsrc2=size=320x240:rate=24',
             '-f','lavfi','-i','anullsrc=r=44100:cl=stereo','-t','1','-c:v','libx264',
             '-pix_fmt','yuv420p','-c:a','aac',str(source)])
        info = probe(source)
        for preset in ['AVI','WMV','MOV (QuickTime)','MP4 (H.264)','MKV','WebM','3GP','MP3 audio','WAV audio','FLAC audio','M4A audio','OGG audio']:
            opt = Options(preset=preset)
            output = root/('output-'+opt.extension+'.'+opt.extension)
            args,_ = command(source,output,opt,info)
            run(args)
            result = probe(output)
            assert output.stat().st_size > 0
            assert any(s['codec_type'] == ('audio' if opt.extension in {'mp3','wav','flac','m4a','ogg'} else 'video') for s in result['streams'])
            print('PASS', preset, flush=True)


if __name__ == '__main__':
    main()
