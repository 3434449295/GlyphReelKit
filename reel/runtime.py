"""Resolve runtime dependencies without changing the user's PATH."""
import json
import os
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
NPM = ROOT / 'node_modules'
PROBE = NPM / '@ffprobe-installer/win32-x64/ffprobe.exe'
CLI = NPM / 'hyperframes/bin/hyperframes.mjs'
MODEL = Path(os.getenv('REEL_WHISPER', ROOT / 'models/whisper-small')).resolve()
MODEL_FILES = ['config.json', 'model.bin', 'tokenizer.json', 'vocabulary.txt']


def ffmpeg():
    if os.getenv('REEL_FFMPEG'):
        return str(Path(os.environ['REEL_FFMPEG']).resolve(strict=True))
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()


def probe(src):
    data = json.loads(subprocess.check_output([
        PROBE, '-v', 'error', '-show_streams', '-show_format', '-of', 'json', src]))
    streams = data['streams']
    video = next((s for s in streams if s['codec_type'] == 'video'
                  and not s['disposition'].get('attached_pic')), None)
    audio = any(s['codec_type'] == 'audio' for s in streams)
    portrait = False
    if video:
        w, h = video['width'], video['height']
        if any(side.get('rotation', 0) % 180 for side in video.get('side_data_list', [])):
            w, h = h, w
        portrait = h > w
    return bool(video), audio, portrait


def hf(*args, cwd=ROOT):
    env = dict(os.environ, HYPERFRAMES_FFMPEG_PATH=ffmpeg(),
               HYPERFRAMES_FFPROBE_PATH=str(PROBE), HYPERFRAMES_NO_TELEMETRY='1',
               HYPERFRAMES_NO_UPDATE_CHECK='1', DO_NOT_TRACK='1')
    browser = env.get('REEL_BROWSER') or env.get('HYPERFRAMES_BROWSER_PATH')
    if not browser:
        for base in ('PROGRAMFILES', 'PROGRAMFILES(X86)', 'LOCALAPPDATA'):
            for name in ('Google/Chrome/Application/chrome.exe',
                         'Microsoft/Edge/Application/msedge.exe'):
                if base in env and (path := Path(env[base]) / name).is_file():
                    browser = str(path)
                    break
            if browser:
                break
    if not browser:
        raise ValueError('Install Chrome or Edge, or set REEL_BROWSER')
    env.update(HYPERFRAMES_BROWSER_PATH=browser, PUPPETEER_EXECUTABLE_PATH=browser)
    subprocess.run([shutil.which('node') or 'node', CLI, *args], cwd=cwd, env=env, check=True)


def fetch():
    from huggingface_hub import snapshot_download
    snapshot_download('Systran/faster-whisper-small', local_dir=MODEL,
                      allow_patterns=MODEL_FILES)
    print('Whisper:', MODEL)


def doctor():
    from importlib.metadata import version
    for pkg in ('faster-whisper', 'av', 'opencc-python-reimplemented'):
        print(pkg, version(pkg))
    filters = subprocess.check_output([ffmpeg(), '-hide_banner', '-filters'])
    if b' ass ' not in filters or b' loudnorm ' not in filters:
        raise ValueError('Set REEL_FFMPEG to a build with libass and loudnorm')
    print('Whisper:', 'ready' if all((MODEL / f).is_file() for f in MODEL_FILES)
          else 'optional model missing; run reel fetch')
    print('Voice:', 'configured' if os.getenv('REEL_QWEN') else 'optional, not configured')
    hf('doctor', '--json')


def burn(src, out, audio):
    tracks = ['-map', '0:a:0', '-c:a', 'aac', '-b:a', '192k'] if audio else ['-an']
    subprocess.run([ffmpeg(), '-v', 'error', '-n', '-i', src, '-map', '0:V:0',
                    *tracks, '-vf', 'ass=follow.ass,pad=ceil(iw/2)*2:ceil(ih/2)*2',
                    '-c:v', 'libx264', '-pix_fmt', 'yuv420p', '-crf', '17',
                    '-movflags', '+faststart', 'captioned.mp4'], cwd=out, check=True)
