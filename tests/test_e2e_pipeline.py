import json
import shutil
import subprocess
import tempfile
import unittest
import xml.etree.ElementTree as ET
from pathlib import Path

from scripts.analyze_audio import main as analyze_main
from scripts.build_motion import build_all
from scripts.qa_check import run_qa
from scripts.render import render_video
from scripts.subtitle_pipeline import build as build_ass, map_words_to_output, write_srt


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "ffmpeg/ffprobe required")
class EndToEndPipelineTest(unittest.TestCase):
    def test_full_talking_head_whiteboard_subtitle_qa_pipeline(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            src = root / "raw_talk.mp4"
            work = root / "cut_director_work"
            work.mkdir()

            # Synthesize a real 4.0s 1280x720 video with speech-like tone (0-1.3s), 1.2s silence (1.3-2.5s), tone (2.5-4.0s)
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-f", "lavfi", "-i", "color=c=#2a313d:s=1280x720:r=30:d=4.0",
                    "-f", "lavfi", "-i", "sine=f=440:r=48000:d=1.3",
                    "-f", "lavfi", "-i", "anullsrc=r=48000:cl=mono:d=1.2",
                    "-f", "lavfi", "-i", "sine=f=520:r=48000:d=1.5",
                    "-filter_complex", "[1:a][2:a][3:a]concat=n=3:v=0:a=1[a]",
                    "-map", "0:v", "-map", "[a]",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac",
                    str(src),
                ],
                check=True,
            )

            # 1. Acoustic probe + silence-trimmed EDL
            rc = analyze_main([str(src), "--work-dir", str(work), "--pace", "natural"])
            self.assertEqual(rc, 0)
            edl_path = work / "edl.json"
            probe_path = work / "probe.json"
            edl = json.loads(edl_path.read_text(encoding="utf-8"))
            self.assertEqual(len(edl["keep_segments"]), 2)
            self.assertLess(edl["total_output_duration"], 3.5)

            # 2. Map words & build ASS subtitles
            transcript_words = [
                {"id": 0, "word": "今天", "start": 0.1, "end": 0.5},
                {"id": 1, "word": "分享", "start": 0.5, "end": 1.0},
                {"id": 2, "word": "白板动效", "start": 2.6, "end": 3.5},
            ]
            mapped = map_words_to_output(transcript_words, edl["keep_segments"])
            self.assertEqual(len(mapped), 3)
            screens = [
                (mapped[0]["start"], mapped[1]["end"], "今天分享核心技巧"),
                (mapped[2]["start"], min(edl["total_output_duration"], mapped[2]["end"]), "自动生成炫酷白板动效"),
            ]
            srt_path = work / "master.srt"
            ass_path = work / "styled.ass"
            write_srt(screens, srt_path)
            ass_text, _, _ = build_ass(screens, style="highlight", width=1280, height=720, highlights={"2": "白板动效"})
            ass_path.write_text(ass_text, encoding="utf-8-sig")

            # 3. Build whiteboard motion overlay + subtle SFX
            plan_path = work / "motion_plan.json"
            plan_path.write_text(
                json.dumps({
                    "version": 1,
                    "canvas": {"width": 1280, "height": 720, "fps": 30},
                    "sfx": True,
                    "overlays": [
                        {
                            "id": "m01",
                            "template": "browser_typing",
                            "slot": "left",
                            "start": 0.2,
                            "end": 1.6,
                            "data": {"title": "Google Search Console", "url": "https://example.com", "lines": ["自动白板测试"]},
                        }
                    ],
                }, ensure_ascii=False),
                encoding="utf-8",
            )
            motion_dir = work / "motion_assets"
            manifest = build_all(plan_path, motion_dir, backend="auto")
            manifest_path = motion_dir / "motion_manifest.json"
            self.assertTrue(manifest_path.exists())
            self.assertEqual(len(manifest["overlays"]), 1)

            # 4. Single-pass render + FCPXML export
            final_mp4 = work / "final.mp4"
            fcpxml = work / "cut.fcpxml"
            render_video(
                edl_path=edl_path,
                out_path=final_mp4,
                probe_path=probe_path,
                motion_manifest_path=manifest_path,
                ass_path=ass_path,
                fcpxml_out=fcpxml,
            )
            self.assertTrue(final_mp4.exists())
            self.assertGreater(final_mp4.stat().st_size, 5000)
            # Validate FCPXML is well-formed XML
            tree = ET.parse(fcpxml)
            self.assertEqual(tree.getroot().tag, "fcpxml")

            # 5. Numerical + Contact-Sheet QA
            qa_report = run_qa(final_mp4, edl_path, work / "qa", motion_manifest_path=manifest_path)
            self.assertEqual(qa_report["verdict"]["numerical"], "PASS")
            self.assertEqual(qa_report["verdict"]["human_listening"], "UNVERIFIED")
            self.assertTrue(Path(qa_report["artifacts"]["contact_sheet"]).exists())
            self.assertTrue(Path(qa_report["artifacts"]["motion_sub_check"]).exists())


if __name__ == "__main__":
    unittest.main()
