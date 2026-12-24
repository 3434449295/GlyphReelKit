import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
from types import SimpleNamespace

from reel import reference, remix


class RemixTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        ref = self.root/'ref'
        ref.mkdir()
        src = dict(fps=25, width=720, height=1280)
        shots = [dict(start=a, end=b, palette=[{'hex': color}], camera={'kind': 'static'})
                 for a, b, color in [(0, 25, '#ff0000'), (25, 75, '#00ff00')]]
        (ref/'measure.json').write_text(json.dumps(dict(version=1, source=src, shots=shots)))
        self.plan = reference.read_plan(ref)

    def test_frames_to_readable_times(self):
        self.assertTrue(self.plan['portrait'])
        rows, cards = remix.schedule(self.plan, ['以为是海', '其实是日落'])
        self.assertEqual([c['end_ms'] for c in cards], [1200, 3200])
        self.assertEqual(rows[0][-1][1], rows[1][0][0])
        self.assertNotEqual(cards[0]['accent'], cards[1]['accent'])

    def test_subdivide(self):
        _, cards = remix.schedule(self.plan, ['一', '二', '三', '四'])
        self.assertEqual([c['shot'] for c in cards], [0, 0, 1, 1])

    def test_copy(self):
        self.assertEqual(remix.lines_for('一，二。三！', False), ['一', '二', '三！'])
        self.assertTrue(all(len(s) <= 9 for s in remix.lines_for('春天'*14, True)))
        with self.assertRaises(ValueError):
            remix.lines_for('，。', True)

    def test_reject_credentials_and_non_http(self):
        for url in ('ftp://example.com/x', 'https://me:pass@example.com/x'):
            with self.assertRaises(ValueError):
                reference.prepare(url, self.root)

    def test_reuse_without_network(self):
        script = self.root/'script.txt'
        script.write_text('第一幕\n第二幕', 'utf8')
        args = SimpleNamespace(source=str(self.root), idea='主题', script=script,
                               output=self.root/'new', art=None, analyze_only=False)
        with patch.object(reference, 'inspect', side_effect=AssertionError), \
                patch.object(remix, 'render') as render:
            remix.create(args)
            render.assert_called_once()
            self.assertTrue(render.call_args.args[3])
            srt = (args.output/'subtitles.srt').read_text('utf-8-sig')
            self.assertIn('第二幕', srt)
            self.assertNotIn('主题', srt)
            with self.assertRaises(FileExistsError):
                remix.create(args)

    def test_title_or_copy(self):
        self.assertIn('字映', remix.draft('给字映做一个宣传片').splitlines())
        self.assertGreater(len(remix.draft('春天').splitlines()), 1)
        self.assertEqual(remix.draft('下雨了，回家吧'), '下雨了，回家吧')

    def test_portable_analysis(self):
        path = self.root/'reference.json'
        path.write_text(json.dumps(self.plan), 'utf8')
        self.assertEqual(reference.load_saved(self.root), self.plan)
        path.write_text('{"portrait":true,"shots":[]}', 'utf8')
        with self.assertRaises(ValueError):
            reference.load_saved(self.root)

    def test_missing_art(self):
        with self.assertRaises(ValueError):
            remix.artwork(self.root, self.root, 1)
