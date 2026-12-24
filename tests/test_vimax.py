import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from reel import vimax
from reel.__main__ import main


class ViMaxImport(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.board = self.root/'storyboard.json'
        self.shots = [{'idx': 3, 'audio_desc': '[Sound Effect] wind'},
                      {'idx': 1, 'audio_desc': '[Speaker] 林 (低声)：你好！ [Speaker] 韩: 再见。'},
                      {'idx': 2, 'audio_desc': None}]
        self.write()

    def write(self):
        self.board.write_text(json.dumps(self.shots), 'utf-8-sig')

    def test_estimates_keep_silent_shots_and_order(self):
        rows, cuts, lines, film = vimax.plan(self.board, 2)
        self.assertEqual(lines, ['你好！', '再见。'])
        self.assertEqual([r[0][0] for r in rows], [2000, 3000])
        self.assertEqual(cuts[-1]['end_ms'], 6000)
        self.assertEqual(cuts[1]['speakers'], ['林 (低声)', '韩'])
        self.assertIsNone(film)

    def test_burn_rejects_missing_clips(self):
        with self.assertRaisesRegex(ValueError, 'requires all'):
            vimax.plan(self.root, 2, True)

    def test_measured_cuts_and_wrong_final_duration(self):
        for shot in self.shots:
            path = self.root/'shots'/str(shot['idx'])/'video.mp4'
            path.parent.mkdir(parents=True)
            path.touch()
        (self.root/'final_video.mp4').touch()
        with patch('reel.vimax.duration', side_effect=[1600, 2800, 790, 5190]):
            rows, _, _, film = vimax.plan(self.root, 3, True)
            self.assertEqual(rows[0][0][0], 1600)
            self.assertEqual(rows[-1][-1][1], 4400)
            self.assertEqual(film.name, 'final_video.mp4')
        with patch('reel.vimax.duration', return_value=1000):
            with self.assertRaisesRegex(ValueError, 'differs'):
                vimax.plan(self.root, 3, True)

    def test_reject_duplicate_or_path(self):
        for idx in (3, '../', -1, True):
            self.shots[1]['idx'] = idx
            self.write()
            with self.assertRaises(ValueError):
                vimax.plan(self.root, 3)

    def test_no_description_as_speech(self):
        self.shots[1]['audio_desc'] = 'footsteps [Sound Effect] door: open'
        self.write()
        with self.assertRaisesRegex(ValueError, 'No tagged'):
            vimax.plan(self.root, 3)

    def test_long_line_split(self):
        self.shots[1]['audio_desc'] = '[旁白] ' + '灯'*33
        self.write()
        rows, _, lines, _ = vimax.plan(self.root, 3)
        self.assertEqual([len(r) for r in rows], [14, 14, 5])
        self.assertEqual(''.join(lines), '灯'*33)

    def test_cli_writes_plan_without_asr(self):
        out = self.root/'result'
        with patch('sys.argv', ['reel', 'vimax', str(self.root), '-o', str(out)]):
            main()
        self.assertEqual((out/'script.txt').read_text('utf8').splitlines(), ['你好！', '再见。'])
        self.assertIn('estimate', (out/'shots.json').read_text('utf8'))
        self.assertNotIn('wind', (out/'subtitles.srt').read_text('utf-8-sig'))
