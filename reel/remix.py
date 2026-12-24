"""Idea and reference to an editable, original, silent short."""
from datetime import datetime
import colorsys
from html import escape
import json
import math
from pathlib import Path
import re
import shutil
import subprocess

from . import runtime as rt
from . import reference
from .subtitles import export, split


def draft(idea):
    """Standalone title sequence. A writing agent supplies bespoke copy via --script."""
    subject = idea.strip(' 。！')
    if not subject or re.search(r'[，,。；;！？!?\n]', subject):
        return idea
    promo = re.fullmatch(r'(?:给|为)?(.+?)(?:做|拍|写|制作)?(?:一[支个条部])?(?:宣传片|预告片|广告)', subject)
    if promo:
        return f'今天的主角\n{promo[1]}\n准备好了吗？\n现在登场'
    if len(subject) <= 14:
        return f'日子过得太快\n想把这几秒\n留给\n{subject}'
    return idea


def lines_for(text, portrait):
    # Agent-written lines or standalone copy: never invent claims about the subject.
    limit = 9 if portrait else 14
    lines = []
    for part in re.split(r'[\r\n，,；;。]+|(?<=[！？!?])', text):
        part = ' '.join(part.split())
        if not part:
            continue
        size = math.ceil(len(part)/math.ceil(len(part)/limit))
        lines.extend(part[i:i+size] for i in range(0, len(part), size))
    if not lines or len(lines) > 40:
        raise ValueError('请提供 1–40 句短文案。')
    return lines


def accent(colors):
    # Derive a high-contrast highlight from the most colourful reference swatch.
    swatches = [colorsys.rgb_to_hsv(*(x/255 for x in bytes.fromhex(c[1:])))
                for c in colors if re.fullmatch('#[0-9a-fA-F]{6}', c)]
    h, s, v = max(swatches, key=lambda x: x[1]*x[2], default=(.45, .6, 1))
    rgb = colorsys.hsv_to_rgb(h if s > .08 else .45, .54, 1)
    return '#' + ''.join(f'{round(x*255):02x}' for x in rgb)


def schedule(plan, lines):
    shots = plan['shots']
    start = 0
    rows, cards = [], []
    for i, line in enumerate(lines):
        index = i*len(shots)//len(lines)
        shot = shots[index]
        # Distribute the copy across the whole reference, with readable holds.
        period = shot['ms']
        if len(lines) > len(shots):
            period /= (math.ceil((index+1)*len(lines)/len(shots))
                       - math.ceil(index*len(lines)/len(shots)))
        hold = max(1200, len(line)*195, min(round(period), 4200))
        end = start + hold
        rows.append(split(start, end, line))
        cards.append(dict(text=line, start_ms=start, end_ms=end, shot=index,
                          accent=accent(shot['colors']), camera=shot['camera']))
        start = end
    return rows, cards


def artwork(folder, scene, number):
    if folder is None:
        return ''
    for ext in ('.jpg', '.jpeg', '.png', '.webp'):
        path = folder/f'{number:02}{ext}'
        if path.is_file():
            shutil.copyfile(path, scene/path.name)
            return f'<img src="{path.name}" alt="">'
    raise ValueError(f'Missing artwork for cue {number:02} in {folder}')


def render(out, rows, cards, portrait, art):
    scene = out/'scene'
    scene.mkdir()
    shutil.copyfile(rt.NPM/'gsap/dist/gsap.min.js', scene/'gsap.min.js')
    w, h = (1080, 1920) if portrait else (1920, 1080)
    duration = math.ceil(cards[-1]['end_ms']*30/1000)/30
    cues = []
    for i, (row, card) in enumerate(zip(rows, cards)):
        spans = ''.join(f'<span>{escape(c)}</span>' for _, _, c in row)
        size = min(170, int(.83*w/len(row)))
        still = artwork(art, scene, i+1)
        cues.append(f'<section id="s{i}" class="clip" data-track-index="1" '
                    f'data-start="{card["start_ms"]/1000}" '
                    f'data-duration="{(card["end_ms"]-card["start_ms"])/1000}" '
                    f'style="--accent:{card["accent"]}">{still}'
                    f'<small>{i+1:02}　/　{len(rows):02}</small>'
                    f'<h1 style="font-size:{size}px">{spans}</h1></section>')
    html = (rt.ROOT/'templates/prism.html').read_text('utf8')
    for key, val in [('W', w), ('H', h), ('DUR', duration), ('CUES', '\n'.join(cues))]:
        html = html.replace('@'+key+'@', str(val))
    (scene/'index.html').write_text(html, 'utf8')
    video = out/'motion.mp4'
    rt.hf('render', str(scene), '-o', str(video), '--fps', '30', '-w', '2',
          '--no-browser-gpu', cwd=scene)
    subprocess.run([rt.ffmpeg(), '-v', 'error', '-xerror', '-i', video,
                    '-map', '0:v:0', '-f', 'null', '-'], check=True)


def create(args):
    idea = args.idea.strip()
    if not idea:
        raise ValueError('请提供一句想法。')
    out = (args.output or rt.ROOT/'output'/datetime.now().strftime('remix-%Y%m%d-%H%M%S-%f')).resolve()
    reuse = '://' not in args.source and Path(args.source).is_dir()
    if reuse:
        plan = reference.load_saved(Path(args.source))
    out.mkdir(parents=True, exist_ok=False)
    if not reuse:
        plan = reference.inspect(args.source, out)
    (out/'reference.json').write_text(json.dumps(plan, indent=2), 'utf8')
    (out/'idea.txt').write_text(idea, 'utf8')
    if args.analyze_only:
        print('Reference:', out)
        return
    copy = args.script.read_text('utf-8-sig') if args.script else draft(idea)
    lines = lines_for(copy, plan['portrait'])
    (out/'script.txt').write_text('\n'.join(lines)+'\n', 'utf8')
    rows, cards = schedule(plan, lines)
    (out/'story.json').write_text(json.dumps(cards, ensure_ascii=False, indent=2), 'utf8')
    export(rows, out, plan['portrait'], 'mint')
    render(out, rows, cards, plan['portrait'], args.art)
    print('Video:', out/'motion.mp4')
