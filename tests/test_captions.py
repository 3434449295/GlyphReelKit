import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from reel import subtitles as s
from reel.__main__ import main
from reel.motion import compose


class Captions(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.srt = self.root/'subtitles.srt'
        self.row = [[105, 271, '报'], [271, 900, '措']]
        s.export([self.row], self.root)

    def edit(self, text):
        self.srt.write_text(self.srt.read_text('utf-8-sig').replace('报措', text), 'utf8')
        return s.read_srt(self.srt)[0]

    def test_equal_length_edit_keeps_word_time(self):
        self.assertEqual(self.edit('报错'), [[105, 271, '报'], [271, 900, '错']])

    def test_longer_edit_redistributes_duration(self):
        self.assertEqual(self.edit('新报错'), s.split(105, 900, '新报错'))

    def test_overlap_not_silent(self):
        self.srt.write_text((self.srt.read_text('utf-8-sig')+'\n')*2, 'utf8')
        with self.assertRaises(ValueError):
            s.read_srt(self.srt)

    def test_missing_separator_rejected(self):
        self.srt.write_text(self.srt.read_text('utf-8-sig')*2, 'utf8')
        with self.assertRaises(ValueError):
            s.read_srt(self.srt)

    def test_time_conversion(self):
        self.assertEqual(s.stamp(3599998, True), '1:00:00.00')
        self.assertEqual(s.parse(s.stamp(3600456)), 3600456)

    def test_ass_metacharacters(self):
        s.export([s.split(0, 1000, r'{\b1}')], self.root, True)
        text = (self.root/'follow.ass').read_text('utf-8-sig')
        self.assertNotIn(r'{\b1}', text)
        self.assertIn('PlayResY: 1920', text)

    def test_foreign_timing_ignored(self):
        (self.root/'timing.json').write_text(json.dumps([self.row]))
        self.assertEqual(self.edit('报错'), s.split(105, 900, '报错'))

    def test_project_escapes_html(self):
        source = self.root/'mock/gsap/dist'
        source.mkdir(parents=True)
        (source/'gsap.min.js').touch()
        with patch('reel.motion.NPM', self.root/'mock'):
            compose(self.root, [self.edit('<img>')], None, 'mint', False)
        html = (self.root/'scene/index.html').read_text('utf8')
        self.assertIn('&lt;', html)
        self.assertNotIn('<img>', html)

    def test_srt_only_does_not_recognize(self):
        out = self.root/'out'
        with patch('sys.argv', ['reel', 'make', '--srt', str(self.srt), '-o', str(out)]):
            main()
        self.assertEqual(s.read_srt(out/'subtitles.srt'), [self.row])

    def test_existing_output_not_overwritten(self):
        with patch('sys.argv', ['reel', 'make', '--srt', str(self.srt), '-o', str(self.root)]):
            with self.assertRaises(SystemExit):
                main()
        self.assertEqual(s.read_srt(self.srt), [self.row])
