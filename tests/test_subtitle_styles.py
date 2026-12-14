import re
import contextlib
import io
import tempfile
from pathlib import Path
import unittest
from scripts.subtitle_styles import STYLES, bgr, build, parse_srt, main

SRT = '1\n00:00:00,040 --> 00:00:02,400\n你一个月只需要 200 块\n\n2\n00:00:02,400 --> 00:00:03,780\n有一个最核心的概念\n'

def text_only(line):
    return re.sub(r'\{[^}]*\}', '', line.split(',', 9)[9])

class SubtitleStylesTest(unittest.TestCase):
    def test_parse_srt(self):
        self.assertEqual(parse_srt(SRT), [(0.04, 2.4, '你一个月只需要 200 块'), (2.4, 3.78, '有一个最核心的概念')])

    def test_fractional_seconds(self):
        self.assertEqual(parse_srt('00:00:01,5 --> 00:00:02.25\n你好'), [(1.5, 2.25, '你好')])

    def test_invalid_block_is_not_dropped(self):
        for tail in ('bad --> 00:00:02,999\n遗漏', '00:00:04,000 --> 00:00:03,000\n倒序',
                     '00:00:04,000 --> 00:00:04,001\n过短', '00:00:04,000 --> 00:00:05,000'):
            with self.subTest(tail=tail), self.assertRaisesRegex(ValueError, '第 3 块'):
                parse_srt(SRT + '\n3\n' + tail)
        with self.assertRaises(ValueError):
            parse_srt(SRT.replace('\n\n', '\n'))

    def test_invalid_input_and_repeated_export_preserve_files(self):
        with tempfile.TemporaryDirectory() as folder, contextlib.redirect_stderr(io.StringIO()):
            src, dest = Path(folder) / 'input.srt', Path(folder) / 'out.ass'
            args = [str(src), '-o', str(dest)]
            src.write_text(SRT + '\n3\nbad --> 00:00:04,001\nbad', encoding='utf8')
            with self.assertRaises(SystemExit):
                main(args)
            self.assertFalse(dest.exists())
            src.write_text(SRT, encoding='utf8')
            main(args)
            original = dest.read_bytes()
            src.write_text(SRT.replace('200', '300'), encoding='utf8')
            with self.assertRaises(SystemExit):
                main(args)
            self.assertEqual(dest.read_bytes(), original)

    def test_colour_is_bgr(self):
        self.assertEqual(bgr('#FFD400'), '&H0000D4FF')

    def test_every_style_keeps_the_words(self):
        for name in STYLES:
            words = [[['你一个月', .04, .9], ['只需要', .9, 1.5], [' 200 块', 1.5, 2.3]],
                     [['有一个', 2.4, 3.0], ['最核心的概念', 3.0, 3.7]]] if name == 'karaoke' else None
            ass, _, _ = build(parse_srt(SRT), name, highlights={'1': '200 块'}, words=words)
            main = [l for l in ass.splitlines() if l.startswith('Dialogue: 1')]
            self.assertEqual([text_only(l) for l in main], ['你一个月只需要 200 块', '有一个最核心的概念'], name)

    def test_highlight_marks_one_phrase(self):
        ass, warnings, used = build(parse_srt(SRT), 'highlight', highlights={'1': '200 块', '2': '不存在'})
        self.assertEqual(used, 1)
        self.assertIn(r'{\c&H0000D4FF\fscx115\fscy115}200 块', ass)
        self.assertTrue(any('不存在' in w for w in warnings))

    def test_karaoke_checks_each_word_within_screen(self):
        for start, end in [(3, 3.2), (.9, 1.4), (1.8, 1.4), (1.2, 1.2), (1, 1.001),
                           (1, float('inf')), (float('nan'), 2), (True, 2), ('1', 2)]:
            with self.subTest(start=start, end=end), self.assertRaisesRegex(SystemExit, '第 1 屏第 1 个词'):
                build([(1, 2, '你好')], 'karaoke', words=[[['你好', start, end]]])
        with self.assertRaisesRegex(SystemExit, '第 2 个词'):
            build([(1, 2, '你好')], 'karaoke', words=[[['你', 1, 1.6], ['好', 1.5, 2]]])
        ass, _, _ = build([(1, 2, '你好')], 'karaoke', words=[[['你', 1, 1.506], ['好', 1.506, 2]]])
        self.assertIn(r'{\kf51}你{\kf49}好', ass)

    def test_karaoke_needs_real_word_times(self):
        with self.assertRaises(SystemExit):
            build(parse_srt(SRT), 'karaoke')

    def test_karaoke_keeps_pauses_between_words(self):
        srt = '1\n00:00:00,000 --> 00:00:03,000\n你好世界\n'
        ass, _, _ = build(parse_srt(srt), 'karaoke', words=[[['你好', .5, 1.0], ['世界', 2.0, 2.5]]])
        self.assertIn(r'{\k50}{\kf50}你好{\k100}{\kf50}世界', ass)

    def test_karaoke_rejects_words_that_differ_from_srt(self):
        with self.assertRaises(SystemExit):
            build(parse_srt(SRT), 'karaoke', words=[[['你一个月', .04, .9]], [['有一个', 2.4, 3.0]]])

    def test_overlong_line_is_reported_not_shrunk(self):
        long = '1\n00:00:00,000 --> 00:00:02,000\n' + '字' * 30 + '\n'
        ass, warnings, _ = build(parse_srt(long), 'standard')
        self.assertTrue(warnings)
        self.assertNotIn(r'\fscx', ass)

if __name__ == '__main__':
    unittest.main()
