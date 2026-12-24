"""Rows are lists of [start_ms, end_ms, character]."""
import json
import re
import unicodedata

from .runtime import MODEL


def split(a, b, text):
    n = len(text)
    return [[a + i*(b-a)//n, a + (i+1)*(b-a)//n, c] for i, c in enumerate(text)]


def stamp(ms, ass=False):
    if ass:
        ms = (ms+5)//10*10
    h, ms = divmod(ms, 3600000)
    m, ms = divmod(ms, 60000)
    s, ms = divmod(ms, 1000)
    return (f'{h}:{m:02}:{s:02}.{ms//10:02}' if ass else
            f'{h:02}:{m:02}:{s:02},{ms:03}')


def parse(t):
    match = re.fullmatch(r'(\d+):([0-5]\d):([0-5]\d)[,.](\d{3})', t.strip())
    if not match:
        raise ValueError('Invalid SRT timestamp: ' + t)
    h, m, s, ms = map(int, match.groups())
    return ((h*60+m)*60+s)*1000+ms


def read_srt(path):
    sidecar = path.with_name('timing.json')
    old = {}
    if sidecar.is_file():
        data = json.loads(sidecar.read_text('utf-8-sig'))
        if isinstance(data, dict) and data.get('schema') == 'glyph-ms-1':
            for r in data['rows']:
                if r and all(isinstance(a, int) and isinstance(b, int) and 0 <= a <= b
                             for a, b, _ in r) and all(x[1] == y[0] for x, y in zip(r, r[1:])):
                    old[r[0][0], r[-1][1]] = r
    rows = []
    for block in re.split(r'\n[ \t]*\n+', path.read_text('utf-8-sig').strip()):
        number, interval, *lines = block.splitlines()
        if not number.strip().isdigit() or any('-->' in line for line in lines):
            raise ValueError('Check SRT numbering and blank lines between cues')
        a, b = map(parse, interval.split('-->'))
        text = ' '.join(lines).strip()
        if not text or b-a < 10 or (rows and a < rows[-1][-1][1]):
            raise ValueError('Empty, overlapping or very short cue: ' + number)
        row = old.get((a, b), [])
        rows.append([[x, y, c] for (x, y, _), c in zip(row, text)]
                    if len(row) == len(text) else split(a, b, text))
    return rows


def recognize(src, hint, limit):
    from faster_whisper import WhisperModel
    from opencc import OpenCC
    if not (MODEL/'model.bin').is_file():
        raise ValueError('Missing ASR model. Run reel fetch or set REEL_WHISPER.')
    model = WhisperModel(str(MODEL), device='cpu', compute_type='int8', local_files_only=True)
    cc = OpenCC('t2s')
    rows = []
    cursor = 0
    for seg in model.transcribe(str(src), language='zh', initial_prompt=hint or None,
                                word_timestamps=True, condition_on_previous_text=False)[0]:
        row = []
        for w in seg.words or []:
            text = cc.convert(w.word).translate(str.maketrans('﹐﹒﹗﹖﹔', '，。！？；')).replace('\n', ' ')
            if not text.strip():
                continue
            a = max(cursor, round(w.start*1000))
            b = max(a+10, round(w.end*1000))
            if row and (a-cursor > 480 or len(row)+len(text) > limit or b-row[0][0] > 5000):
                rows.append(row)
                row = []
            if not row:
                text = text.strip()
            else:
                row[-1][1] = a
            row.extend(split(a, b, text))
            cursor = b
            if len(row) >= 5 and text[-1] in '，。！？!?；,':
                rows.append(row)
                row = []
        if row:
            rows.append(row)
    if not rows:
        raise ValueError('No speech detected')
    return rows


def export(rows, out, portrait=False, theme='ink'):
    w, h = (1080, 1920) if portrait else (1920, 1080)
    units = max(sum(1 if unicodedata.east_asian_width(c) in 'WF' else .64
                    for _, _, c in r) for r in rows)
    size = max(20, min(76, int(.83*w/units)))
    color = '&H0058EAFF' if theme == 'ink' else '&H009FFFBC'
    ass = [f"""[Script Info]
ScriptType: v4.00+
PlayResX: {w}
PlayResY: {h}
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Follow,Microsoft YaHei,{size},{color},&H00FFFFFF,&H00191311,&H78000000,-1,0,0,0,100,100,0,0,1,4,1,2,48,48,{int(.13*h)},1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"""]
    srt = []
    for i, row in enumerate(rows, 1):
        a, b = row[0][0], row[-1][1]
        text = ''.join(c for _, _, c in row)
        srt.append(f'{i}\n{stamp(a)} --> {stamp(b)}\n{text}\n')
        sung = ''
        for x, y, c in row:
            duration = (y+5)//10 - (x+5)//10
            sung += r'{\kf' + str(duration) + '}' + c.translate(str.maketrans('{}\\', '（）／'))
        ass.append(f'Dialogue: 0,{stamp(a,True)},{stamp(b,True)},Follow,,0,0,0,,{sung}')
    (out/'subtitles.srt').write_text('\n'.join(srt), 'utf-8-sig')
    (out/'follow.ass').write_text('\n'.join(ass)+'\n', 'utf-8-sig')
    (out/'timing.json').write_text(json.dumps(
        dict(schema='glyph-ms-1', rows=rows), ensure_ascii=False), 'utf8')
