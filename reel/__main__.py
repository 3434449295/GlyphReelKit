"""One CLI for drag/drop, agents and interactive use."""
import argparse
import datetime
import os
from pathlib import Path
import subprocess
import sys

from . import runtime as rt
from .motion import compose
from . import vimax
from .subtitles import export, read_srt, recognize


def run(args):
    mode = args.action
    if mode == 'remix':
        from .remix import create
        return create(args)
    if mode == 'doctor':
        return rt.doctor()
    if mode == 'fetch':
        return rt.fetch()
    if mode == 'voice':
        py = os.getenv('REEL_TTS_PYTHON', sys.executable)
        return subprocess.run([py, '-X', 'utf8', rt.ROOT/'reel/voice.py',
                               args.script, args.ref, args.output], check=True)
    if mode == 'demo':
        args.srt = rt.ROOT/'examples/demo.srt'
        args.motion = True
    if mode == 'drop':
        paths = [Path(x) for x in args.files if x]
        media = [x for x in paths if x.suffix.lower() != '.srt']
        if len(media) != 1 or len(paths) > 2:
            raise ValueError('拖入一个视频或音频，可同时拖入一个校正后的 SRT。')
        args.media = media[0]
        args.srt = next((x for x in paths if x != args.media), None)
        stamp = datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
        args.output = args.media.with_name(args.media.stem+'-字幕-'+stamp)
        args.motion = args.project = False
        args.hint = ''
        args.theme = 'ink'
    if mode == 'vimax':
        rows, shots, lines, args.media = vimax.plan(args.source, args.shot_seconds, args.burn)
    src = args.media.resolve(strict=True) if args.media else None
    video, audio, portrait = rt.probe(src) if src else (False, False, False)
    if mode == 'drop':
        args.burn = video
    if args.burn and not video:
        raise ValueError('--burn requires video')
    if mode != 'vimax' and not args.srt and not audio:
        raise ValueError('Provide audio/video with speech or --srt FILE.')
    out = args.output.resolve()
    if out.exists():
        raise ValueError('Choose a new output directory: '+str(out))
    if mode != 'vimax':
        rows = (read_srt(args.srt.resolve(strict=True)) if args.srt else
                recognize(src, args.hint, 11 if portrait else 14))
    out.mkdir(parents=True)
    if mode == 'vimax':
        vimax.save(out, shots, lines)
    export(rows, out, portrait, args.theme)
    if args.burn:
        rt.burn(src, out, audio)
    if args.motion or args.project:
        compose(out, rows, src if audio else None, args.theme, args.motion,
                shots[-1]['end_ms'] if mode == 'vimax' else 0)
    print(f'{len(rows)} cues: {out}')


def main():
    p = argparse.ArgumentParser(prog='reel')
    sub = p.add_subparsers(dest='action', required=True)
    for task in ('doctor', 'fetch'):
        sub.add_parser(task)
    sub.add_parser('drop').add_argument('files', nargs='*')
    remix = sub.add_parser('remix', help='Video link + idea → original kinetic short')
    remix.add_argument('source', help='URL, local video, or previous analysis directory')
    remix.add_argument('idea')
    remix.add_argument('--script', type=Path, help='Original UTF-8 copy, one line per beat')
    remix.add_argument('--art', type=Path, help='Original stills: 01.jpg, 02.png, ...')
    remix.add_argument('--analyze-only', action='store_true')
    remix.add_argument('-o', '--output', type=Path)
    voice = sub.add_parser('voice', help='Optional Qwen3-TTS; one sentence per line')
    voice.add_argument('script')
    voice.add_argument('--ref', required=True, help='Authorized WAV with a matching .txt')
    voice.add_argument('-o', '--output', required=True)
    for name in ('make', 'demo', 'vimax'):
        cmd = sub.add_parser(name)
        cmd.set_defaults(media=None, burn=False, project=False)
        cmd.add_argument('-o', '--output', type=Path, required=True)
        cmd.add_argument('--theme', choices=['ink', 'mint'], default='ink')
        if name == 'make':
            cmd.add_argument('media', nargs='?', type=Path)
            cmd.add_argument('--srt', type=Path, help='Use existing UTF-8 captions, no ASR')
            cmd.add_argument('--hint', default='', help='ASR context')
        if name == 'vimax':
            cmd.add_argument('source', type=Path, help='ViMax Classic directory or storyboard.json')
            cmd.add_argument('--shot-seconds', type=float, default=3,
                             help='Preview duration for missing clips (default 3)')
        if name in ('make', 'vimax'):
            cmd.add_argument('--burn', action='store_true', help='Subtitle original video')
            cmd.add_argument('--motion', action='store_true', help='Render kinetic text film')
            cmd.add_argument('--project', action='store_true', help='Save editable scene only')
    try:
        run(p.parse_args())
    except (OSError, ValueError, subprocess.SubprocessError, ImportError, RuntimeError) as e:
        p.exit(1, f'GlyphReelKit: {e}\n')


if __name__ == '__main__':
    main()
