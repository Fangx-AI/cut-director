import tempfile
import unittest
from pathlib import Path

from scripts.analyze_audio import (
    build_pause_trimmed_segments,
    compute_adaptive_threshold,
    detect_silences,
    snap_boundary,
)
from scripts.build_motion import compute_slot_box, emit_html_slot, synthesize_sfx
from scripts.render import build_camera_beats_filter
from scripts.transcribe import pack_transcript_markdown


class AnalyzeAndMotionTest(unittest.TestCase):
    def test_adaptive_threshold_and_silence_detection(self):
        # 50 frames of -50 dB silence, 100 frames of -15 dB speech, 80 frames of -50 dB silence
        dbs = [-50.0] * 50 + [-15.0] * 100 + [-50.0] * 80 + [-15.0] * 50
        ac = compute_adaptive_threshold(dbs)
        self.assertFalse(ac["low_snr"])
        self.assertAlmostEqual(ac["noise_floor_db"], -50.0, places=1)
        sils = detect_silences(dbs, ac["silence_threshold_db"], min_dur=0.20)
        self.assertEqual(len(sils), 2)
        keeps = build_pause_trimmed_segments(2.8, sils, pace="natural")
        self.assertEqual(len(keeps), 2)
        self.assertLess(keeps[-1]["output_end"], 2.8)

    def test_snap_boundary_falls_back_to_valley_on_connected_speech(self):
        # All loud speech except a slight dip at frame 10 (-22 dB vs -14 dB)
        dbs = [-14.0] * 25
        dbs[10] = -22.0
        t, risk = snap_boundary(0.12, dbs, threshold_db=-40.0, direction="left")
        self.assertEqual(risk, "high")
        self.assertAlmostEqual(t, 0.10, places=2)

    def test_slot_boxes_never_cover_center_face_in_landscape(self):
        lx, ly, lw, lh = compute_slot_box(2560, 1440, "left")
        rx, ry, rw, rh = compute_slot_box(2560, 1440, "right")
        # Center speaker face sits around x=35%..65% (896..1664)
        self.assertLess(lx + lw, int(2560 * 0.35))
        self.assertGreater(rx, int(2560 * 0.65))

    def test_slot_boxes_stay_clear_of_portrait_bottom_buttons(self):
        _, ty, _, th = compute_slot_box(1080, 1920, "top")
        self.assertLess(ty + th, int(1920 * 0.40))

    def test_sfx_and_html_slot_generation(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp_p = Path(tmp)
            wav = tmp_p / "pop.wav"
            synthesize_sfx("pop", wav)
            self.assertGreater(wav.stat().st_size, 1000)

            res = emit_html_slot(
                {"id": "m01", "template": "browser_typing", "slot": "left", "start": 1.0, "end": 4.0,
                 "data": {"title": "GSC", "url": "https://example.com"}},
                {"width": 1920, "height": 1080, "fps": 30},
                tmp_p,
            )
            self.assertTrue((Path(res["slot_dir"]) / "index.html").exists())
            self.assertTrue((Path(res["slot_dir"]) / "hyperframes.json").exists())

    def test_pack_transcript_markdown_groups_by_pause(self):
        tr = {
            "source": "demo.mp4",
            "engine": "import:word",
            "duration": 5.0,
            "words": [
                {"id": 0, "word": "今天", "start": 0.2, "end": 0.6},
                {"id": 1, "word": "分享", "start": 0.65, "end": 1.0},
                {"id": 2, "word": "重点", "start": 2.1, "end": 2.6},
            ],
        }
        md = pack_transcript_markdown(tr, pause_gap=0.45)
        self.assertIn("_(pause 1.10s)_", md)
        self.assertIn("#0-1 今天分享", md)
        self.assertIn("#2-2 重点", md)

    def test_camera_beats_filter_builds_push_in_and_shifts(self):
        beats = [
            {"start": 0.0, "end": 6.2, "mode": "push_in", "zoom_end": 1.12, "shift": "right"},
            {"start": 6.2, "end": 10.0, "zoom": 1.12, "shift": "left"},
        ]
        parts, out_lbl = build_camera_beats_filter(beats, 2560, 1440, 60.0)
        joined = ";".join(parts)
        self.assertEqual(out_lbl, "[vcam]")
        self.assertIn("zoompan=", joined)
        self.assertIn("crop=iw/1.120:ih/1.120:iw-iw/1.120:", joined)
        self.assertIn("concat=n=2:v=1:a=0[vcam]", joined)


if __name__ == "__main__":
    unittest.main()
