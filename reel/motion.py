"""Generate an editable local HyperFrames composition from captions."""
from html import escape
import json
import math
import shutil
import subprocess
import wave

from .runtime import ROOT, NPM, ffmpeg, hf


def compose(out, rows, src, theme, render, minimum_ms=0):
    project = out / 'scene'
    project.mkdir()
    shutil.copyfile(NPM/'gsap/dist/gsap.min.js', project/'gsap.min.js')
    seconds = max(minimum_ms, rows[-1][-1][1])/1000
    nodes, times = [], []
    if src:
        audio = project/'voice.wav'
        subprocess.run([ffmpeg(), '-v', 'error', '-n', '-i', src, '-map', '0:a:0',
                        '-af', 'loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '48000',
                        '-ac', '1', '-c:a', 'pcm_s16le', audio], check=True)
        with wave.open(str(audio)) as f:
            length = f.getnframes()/f.getframerate()
        seconds = max(seconds, length)
        nodes.append(f'<audio id="voice" class="clip" data-track-index="0" '
                     f'data-start="0" data-duration="{length}" src="voice.wav"></audio>')
    for i, row in enumerate(rows):
        start, end = row[0][0]/1000, row[-1][1]/1000
        if len(row) > 30:
            raise ValueError('Split long lines to ≤30 characters in SRT before animating.')
        size = min(185, 1370//len(row)) if theme == 'mint' else min(173, 1060//len(row))
        spans = ''.join(f'<span>{escape(c)}</span>' for _, _, c in row)
        nodes.append(f'<div class="cue clip" id="cue{i}" data-track-index="1" '
                     f'data-start="{start}" data-duration="{round(end-start,3)}">'
                     f'<label>{i+1:02}　/　{len(rows):02}</label>'
                     f'<h1 style="font-size:{size}px">{spans}</h1></div>')
        times.append([a/1000 for a, _, _ in row]+[end])
    bars = ''.join(f'<i style="height:{round(8+70*abs(math.sin(i*.43)*math.cos(i*.14)))}px"></i>'
                   for i in range(93))
    template = 'mint.html' if theme == 'mint' else 'record.html'
    html = (ROOT/'templates'/template).read_text('utf8')
    for name, value in [('THEME', theme), ('DUR', str(math.ceil(seconds*30)/30)),
                        ('BARS', bars), ('TIMES', json.dumps(times)), ('CUES', '\n'.join(nodes))]:
        html = html.replace('@'+name+'@', value)
    (project/'index.html').write_text(html, 'utf8')
    if render:
        hf('render', str(project), '-o', str(out/'motion.mp4'), '--fps', '30',
           '-w', '2', '--no-browser-gpu', cwd=project)
