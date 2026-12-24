"""Read a short visual reference without using hosted Popost services."""
import json
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import urlsplit

from . import runtime as rt

LIMIT = 200 * 1024**2


def download(url, folder):
    from yt_dlp import YoutubeDL
    from yt_dlp.utils import DownloadError

    def limit(progress):
        if progress.get('downloaded_bytes', 0) > LIMIT:
            raise ValueError('Reference exceeds 200 MiB.')

    def single(info, *, incomplete=False):
        if info.get('_type') in ('playlist', 'multi_video') or info.get('is_live'):
            return 'A single, non-live video is required.'

    opts = dict(outtmpl=str(folder/'source.%(ext)s'), quiet=True, no_warnings=True, noprogress=True,
                noplaylist=True, playlistend=1, socket_timeout=15, retries=1,
                fragment_retries=1, max_filesize=LIMIT, progress_hooks=[limit],
                match_filter=single, cachedir=False, fixup='never',
                format='bestvideo[height<=1080]/best[height<=1080]/bestvideo/best')
    try:
        with YoutubeDL(opts) as dl:
            dl.download([url])
    except DownloadError:
        raise ValueError('链接解析失败，请换可公开读取的单条视频链接或本地视频。') from None
    files = [p for p in folder.glob('source.*') if p.is_file()]
    if len(files) != 1 or not 0 < files[0].stat().st_size <= LIMIT:
        raise ValueError('需要单个非直播视频，下载上限 200 MiB。')
    return files[0]


def prepare(source, folder):
    if '://' in source:
        url = urlsplit(source)
        if url.scheme not in ('http', 'https') or not url.hostname or url.username is not None:
            raise ValueError('Expected an HTTP(S) video URL without credentials.')
        src = download(source, folder)
    else:
        src = Path(source).resolve(strict=True)
        if not src.is_file():
            raise ValueError('Expected a local video file.')
    video = folder/'visual.mp4'
    subprocess.run([rt.ffmpeg(), '-v', 'error', '-nostdin', '-protocol_whitelist', 'file',
                    '-i', src, '-map', '0:V:0', '-an', '-sn', '-dn', '-map_metadata', '-1',
                    '-t', '60', '-vf', "scale='min(960,iw)':'min(960,ih)':"
                    'force_original_aspect_ratio=decrease:force_divisible_by=2,setsar=1',
                    '-c:v', 'libx264', '-preset', 'veryfast', '-pix_fmt', 'yuv420p',
                    video], check=True, timeout=150)
    return video


def inspect(source, out):
    cli = rt.NPM/'popost/dist/cli.js'
    if not cli.is_file():
        raise ValueError('Install Popost with install.cmd --skip-model first.')
    ref = out/'ref'
    with tempfile.TemporaryDirectory() as tmp:
        video = prepare(source, Path(tmp))
        env = {k: v for k, v in os.environ.items() if not k.upper().startswith('POPOST_')}
        env.update(POPOST_FFMPEG=rt.ffmpeg())
        subprocess.run(['node', cli, 'video', 'describe', video, '--out', ref,
                        '--no-speech', '--no-sound-analysis'], env=env, cwd=tmp,
                       stdout=subprocess.DEVNULL, check=True, timeout=300)
    return read_plan(ref)


def read_plan(ref):
    data = json.loads((ref/'measure.json').read_text('utf8'))
    src = data['source']
    fps = float(src['fps'])
    if data['version'] != 1 or not 0 < fps <= 1000 or not data['shots']:
        raise ValueError('Unsupported or empty Popost analysis.')
    shots = []
    for shot in data['shots']:
        shots.append(dict(ms=max(1, round((shot['end']-shot['start'])*1000/fps)),
                          colors=[item['hex'] for item in shot['palette']],
                          camera=shot['camera']['kind']))
    return dict(portrait=src['height'] > src['width'], shots=shots)


def load_saved(folder):
    path = folder/'reference.json'
    if not path.exists() and (folder/'ref/measure.json').is_file():
        return read_plan(folder/'ref')
    plan = json.loads(path.read_text('utf8'))
    if (not isinstance(plan, dict) or not isinstance(plan.get('portrait'), bool)
            or not isinstance(plan.get('shots'), list) or not plan['shots']):
        raise ValueError('Invalid reference.json')
    for shot in plan['shots']:
        if (not isinstance(shot, dict) or type(shot.get('ms')) is not int
                or not 0 < shot['ms'] <= 61000 or not isinstance(shot.get('camera'), str)
                or not isinstance(shot.get('colors'), list)
                or not all(isinstance(c, str) for c in shot['colors'])):
            raise ValueError('Invalid reference shot')
    return plan
