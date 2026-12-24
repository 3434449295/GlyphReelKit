"""Offline dialogue drafts for ViMax Classic storyboards."""
import json
import math
import re
import subprocess

from .runtime import PROBE
from .subtitles import split


def duration(path):
    data = json.loads(subprocess.check_output([
        PROBE, '-v', 'error', '-select_streams', 'V:0', '-show_entries',
        'stream=index:format=duration', '-of', 'json', path]))
    seconds = float(data.get('format', {}).get('duration', 'nan'))
    if not data.get('streams') or not math.isfinite(seconds) or seconds < .01:
        raise ValueError(f'Invalid video: {path}')
    return round(seconds*1000)


def dialogue(audio):
    for tag, body in re.findall(r'\[([^\]\n]+)\][ \t]*([^\[\n]*)', audio):
        speaker = None
        if tag.lower() in ('speaker', '说话人', '对白'):
            match = re.match(r'[^:：]+[:：]\s*(.+)', body)
            if not match:
                continue
            speaker = re.split('[:：]', body, maxsplit=1)[0].strip()
            body = match.group(1)
        elif tag.lower() not in ('narration', 'narrator', '旁白'):
            continue
        body = body.strip()
        if '-->' in body:
            raise ValueError('Invalid SRT text in audio_desc')
        for pos in range(0, len(body), 14):
            chunk = body[pos:pos+14].strip()
            if chunk:
                yield speaker, chunk


def plan(source, shot_seconds=3, burn=False):
    board = (source/'storyboard.json' if source.is_dir() else source).resolve(strict=True)
    shots = json.loads(board.read_text('utf-8-sig'))
    if not isinstance(shots, list) or not shots or not .1 <= shot_seconds <= 600:
        raise ValueError('Expected a storyboard array and --shot-seconds 0.1..600')
    seen = set()
    for shot in shots:
        idx = shot.get('idx') if isinstance(shot, dict) else None
        if type(idx) is not int or idx < 0 or idx in seen:
            raise ValueError('Expected unique nonnegative shot indices')
        seen.add(idx)
    root = board.parent
    film = root/'final_video.mp4'
    rows, cuts, lines = [], [], []
    start = 0
    for shot in shots:
        idx = shot['idx']
        clip = root/'shots'/str(idx)/'video.mp4'
        if not clip.resolve().is_relative_to(root):
            raise ValueError('Shot clip outside project')
        measured = clip.is_file()
        if burn and not measured:
            raise ValueError('--burn requires all shot clips and final_video.mp4')
        length = duration(clip) if measured else round(shot_seconds*1000)
        audio = shot.get('audio_desc')
        if audio is not None and not isinstance(audio, str):
            raise ValueError(f'Shot {idx}: invalid audio_desc')
        spoken = list(dialogue(audio or ''))
        parts = [text for _, text in spoken]
        total = sum(map(len, parts))
        if total*10 > length:
            raise ValueError(f'Shot {idx}: too much dialogue for duration')
        cuts.append(dict(idx=idx, start_ms=start, end_ms=start+length,
                         timing='measured' if measured else 'estimate',
                         lines=parts, speakers=[who for who, _ in spoken], shot=shot))
        used = 0
        for text in parts:
            a = start + used*length//total
            used += len(text)
            rows.append(split(a, start + used*length//total, text))
        lines.extend(parts)
        start += length
    if not rows:
        raise ValueError('No tagged dialogue in audio_desc')
    if burn:
        if not film.is_file() or not film.resolve().is_relative_to(root):
            raise ValueError('--burn requires all shot clips and final_video.mp4')
        if abs(duration(film)-start) > 250:
            raise ValueError('Final video duration differs from sum of shots by >250 ms')
    return rows, cuts, lines, film if burn else None


def save(out, shots, lines):
    (out/'script.txt').write_text('\n'.join(lines)+'\n', 'utf8')
    (out/'shots.json').write_text(json.dumps(shots, ensure_ascii=False, indent=2), 'utf8')
    print('Estimated shot durations:', sum(s['timing']=='estimate' for s in shots),
          '| Dialogue timing within each shot is approximate.')
