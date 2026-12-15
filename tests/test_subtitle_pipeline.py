import re
import unittest
from scripts.subtitle_pipeline import (
    STYLES,
    align_words_to_proofread_text,
    bgr,
    build,
    escape_ffmpeg_filter_path,
    est_width,
    map_words_to_output,
    parse_srt,
)

SRT = "1\n00:00:00,040 --> 00:00:02,400\n你一个月只需要 200 块\n\n2\n00:00:02,400 --> 00:00:03,780\n有一个最核心的概念\n"


def text_only(line: str) -> str:
    return re.sub(r"\{[^}]*\}", "", line.split(",", 9)[9])


class SubtitlePipelineTest(unittest.TestCase):
    def test_landscape_sizing_uses_short_side_and_allows_bottom_092(self):
        # 1920x1080 landscape should NOT produce 106px giant font or fail at bottom=0.92
        ass, _, _ = build(parse_srt(SRT), "standard", width=1920, height=1080)
        style_line = next(l for l in ass.splitlines() if l.startswith("Style: Main,"))
        font_size = int(style_line.split(",")[2])
        self.assertGreaterEqual(font_size, 50)
        self.assertLessEqual(font_size, 65)

    def test_portrait_rejects_bottom_into_platform_buttons(self):
        with self.assertRaises(ValueError):
            build(parse_srt(SRT), "standard", width=1080, height=1920, bottom=0.90)

    def test_karaoke_auto_aligns_after_proofreading_numbers_and_typos(self):
        # Raw ASR had "二零二六年" & typo "网粘", proofread SRT has "2026 年" & "网址"
        srt = "1\n00:00:00,000 --> 00:00:03,000\n2026 年把首页网址粘贴到顶部\n"
        raw_words = [
            ["二零二六年", 0.0, 0.9],
            ["把", 0.9, 1.1],
            ["首页", 1.1, 1.5],
            ["网粘", 1.5, 1.9],
            ["粘贴到", 1.9, 2.5],
            ["顶部", 2.5, 3.0],
        ]
        ass, warnings, _ = build(parse_srt(srt), "karaoke", width=1920, height=1080, words=[raw_words])
        main = [l for l in ass.splitlines() if l.startswith("Dialogue: 1")]
        self.assertEqual(text_only(main[0]), "2026 年把首页网址粘贴到顶部")
        self.assertTrue(any("自动重对齐" in w for w in warnings))

    def test_highlight_scale_included_in_width_estimation(self):
        base_w = est_width("这是一句测试高亮词宽度的话", 60)
        hl_w = est_width("这是一句测试高亮词宽度的话", 60, highlight_sub="高亮词宽度", hl_scale=125)
        self.assertGreater(hl_w, base_w)

    def test_map_words_to_output(self):
        words = [
            {"id": 0, "word": "你好", "start": 1.0, "end": 1.4},
            {"id": 1, "word": "呃", "start": 2.0, "end": 2.3},
            {"id": 2, "word": "世界", "start": 4.0, "end": 4.5},
        ]
        keeps = [
            {"id": "seg_01", "source_start": 0.8, "source_end": 1.6, "output_start": 0.0, "output_end": 0.8},
            {"id": "seg_02", "source_start": 3.8, "source_end": 4.8, "output_start": 0.8, "output_end": 1.8},
        ]
        mapped = map_words_to_output(words, keeps)
        self.assertEqual([w["word"] for w in mapped], ["你好", "世界"])
        self.assertAlmostEqual(mapped[0]["start"], 0.2, places=2)
        self.assertAlmostEqual(mapped[1]["start"], 1.0, places=2)

    def test_windows_filter_path_escaping(self):
        escaped = escape_ffmpeg_filter_path("D:/demo/work/styled.ass")
        self.assertNotIn("\\styled", escaped)
        if ":" in escaped:
            self.assertIn(r"\:", escaped)

    def test_align_helper_exact_concat(self):
        aligned = align_words_to_proofread_text([("首页", 0.0, 0.5), ("网粘", 0.5, 1.0)], "首页网址", 0.0, 1.0)
        self.assertEqual("".join(x[0] for x in aligned), "首页网址")


if __name__ == "__main__":
    unittest.main()
