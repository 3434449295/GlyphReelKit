"""Create the public source archive from an explicit allowlist, never the install tree."""
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parent
files = """
.gitattributes .github/workflows/tests.yml .gitignore
Drop.cmd install.cmd reel.cmd LICENSE README.en.md README.md THIRD_PARTY.md
docs/cover.jpg docs/demo.mp4 docs/voice.md examples/demo.srt examples/script.txt
package-lock.json package.json requirements.txt setup_local.py bundle.py
reel/__init__.py reel/__main__.py reel/motion.py reel/runtime.py reel/subtitles.py
reel/voice.py reel_cli.py skills/glyph-reel/SKILL.md templates/record.html
templates/mint.html tests/test_captions.py
reel/vimax.py tests/test_vimax.py examples/storyboard.json
reel/reference.py reel/remix.py templates/prism.html tests/test_remix.py
""".split()


def bundle(target):
    checked = {}
    for name in files:
        path = root / name
        if path.resolve() != path or not path.is_file():
            raise ValueError(name)
        data = path.read_bytes()
        if path.suffix not in {'.mp4', '.jpg'}:
            data.decode('utf-8')
            if any(t in data.lower() for t in (b':/'+b'users/', b':\\users\\', b'voice'+b'tools', b'ghp'+b'_')):
                raise ValueError('Review local paths or tokens: '+name)
        checked[name] = data
    with ZipFile(target, 'x', compression=ZIP_DEFLATED) as archive:
        for name, data in checked.items():
            archive.writestr('GlyphReelKit/'+name, data)
    with ZipFile(target) as archive:
        if archive.testzip():
            raise ValueError('Archive verification failed')
    print(target, len(files), 'files')


if __name__ == '__main__':
    target = root/'GlyphReelKit-source.zip'
    with TemporaryDirectory(dir=root) as stage:
        candidate = Path(stage)/target.name
        bundle(candidate)
        candidate.replace(target)
    print('Updated:', target)
