import array
import json
import math
import shutil
import subprocess as sp
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from director import compile_plan, srt


def example():
    return json.loads((ROOT / 'examples/director.json').read_text(encoding='utf8'))


class PlanTests(unittest.TestCase):
    def test_coast_preview_continues_in_full_screen(self):
        project = json.loads((ROOT / 'examples/coast.json').read_text(encoding='utf8'))
        plan = compile_plan(project)
        self.assertEqual((plan['duration_ms'], plan['frames']), (7200, 180))
        self.assertEqual([(e['kind'], e['output'][0]) for e in plan['effects']],
                         [('focus', 400), ('punch', 1800), ('insert', 3200), ('insert', 4800)])
        window, full = plan['effects'][-2:]
        self.assertEqual(window['file'], full['file'])
        self.assertEqual(window['output'][1], full['output'][0])
        self.assertEqual(full['offset'], window['output'][1] - window['output'][0])

    def test_readme_demo_and_recut(self):
        project = example()
        plan = compile_plan(project)
        self.assertEqual((plan['duration_ms'], plan['frames']), (8000, 200))
        self.assertEqual([(e['kind'], e['output'][0]) for e in plan['effects']],
                         [('focus', 600), ('punch', 2400), ('insert', 3840), ('insert', 5520)])
        project['keep'][0][1] = 2200
        recut = compile_plan(project)
        self.assertEqual(recut['duration_ms'], 7800)
        self.assertEqual(recut['effects'][2]['output'][0], 3640)

    def test_follow_recut(self):
        p = example()
        p['captions'] = [{'at': [3410, 4010], 'text': '看这里'}]
        p['keep'][0][1] -= 100
        plan = compile_plan(p)
        self.assertEqual(plan['effects'][1]['output'], [2300, 3740])
        self.assertIn("00:00:02,510 --> 00:00:03,110\n看这里", srt(plan))

    def test_invalid_edits(self):
        for key, val in [
            ('keep', []), ('keep', [[0, 500], [401, 4000]]), ('fps', True),
            ('source', '../main.mp4'), ('size', [511, 512]), ('keep', [[0, 200], [3200, 8800]]),
            ('captions', [dict(at=[2200, 3500], text='跨切点')]),
            ('captions', [dict(at=[500, 800], text='一'), dict(at=[700, 900], text='二')]),
            ('extra', 1), ('music_gain', -1), ('music_gain', True)
        ]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                compile_plan({**example(), key: val})

    def test_bad_effects(self):
        for index, field, value in [(0, 'box', [400, 0, 1200, 80]), (1, 'box', [0, 0, 90, 90]),
                                    (2, 'offset', -1), (2, 'why', ''), (2, 'enter', 'other'),
                                    (2, 'file', 'https://test'), (2, 'at', [5000, 5001])]:
            p = example()
            p['effects'][index][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                compile_plan(p)

    def test_no_rounding_drift(self):
        cuts = [[n, n+221] for n in range(0, 100000, 1000)]
        plan = compile_plan(dict(example(), keep=cuts, effects=[]))
        self.assertEqual(sum(c['frames'] for c in plan['cuts']), 553)
        self.assertEqual(plan['duration_ms'], 22100)


@unittest.skipUnless(shutil.which('ffmpeg') and shutil.which('ffprobe'), 'needs FFmpeg')
class RenderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        for name, color, freq in [('screen', 'white', 440), ('result', 'red', 880)]:
            sp.run(['ffmpeg', '-v', 'error', '-f', 'lavfi', '-i',
                    f'color=c={color}:s=320x180:r=25:d=9,drawbox=20:40:20:20:blue:t=fill',
                    '-f', 'lavfi', '-i', f'sine=f={freq}:d=9', '-c:v', 'libx264',
                    str(self.root / (name + '.mp4'))], check=True)

    def run_job(self, project, folder='out', ok=True):
        job = self.root / 'project.json'
        job.write_text(json.dumps(project), encoding='utf8')
        cmd = [sys.executable, str(ROOT / 'scripts/director.py'), str(job),
               str(self.root / folder), '--render']
        proc = sp.run(cmd, capture_output=True)
        self.assertEqual(proc.returncode == 0, ok, proc.stderr.decode(errors='replace')[:1000])
        return self.root / folder / 'preview.mp4'

    def test_visual_boundaries_and_audio(self):
        p = example()
        p['music'] = 'result.mp4'
        p['effects'][1]['box'] = [80, 158, 960, 540]
        p['effects'][2]['box'] = [768, 174, 448, 252]
        video = self.run_job(p)
        raw = sp.check_output(['ffmpeg', '-v', 'error', '-i', str(video), '-vf', 'scale=160:90',
                               '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'])
        self.assertEqual(len(raw), 160*90*3*200)

        def rgb(n, x, y):
            pos = (n*160*90+y*160+x)*3
            return tuple(raw[pos:pos+3])

        self.assertGreater(rgb(14, 5, 5)[0], 220)
        self.assertLess(rgb(15, 5, 5)[0], 160)
        self.assertGreater(rgb(15, 80, 40)[0], 220)
        self.assertGreater(rgb(49, 5, 5)[0], 220)
        self.assertLess(rgb(60, 6, 6)[0], 60)  # punch moves blue square
        self.assertGreater(rgb(98, 6, 6)[0], 220)
        self.assertLess(rgb(120, 120, 40)[1], 40)  # red insert
        self.assertGreater(rgb(137, 50, 40)[1], 220)
        self.assertLess(rgb(138, 50, 40)[1], 40)
        self.run_job(p, ok=False)
        self.assertTrue(video.exists())

    def test_music_ducks_under_voice(self):
        # A silent first second followed by a tone, with a different pitch for music.
        sp.run(['ffmpeg', '-v', 'error', '-i', str(self.root / 'screen.mp4'),
                '-af', "volume=enable='lt(t,1)':volume=0,volume=3", '-c:v', 'copy',
                str(self.root / 'voice.mp4')], check=True)
        p = dict(example(), source='voice.mp4', music='result.mp4', music_gain=0.15,
                 size=[320, 180],
                 keep=[[0, 2600]], effects=[])
        video = self.run_job(p)
        data = sp.check_output(['ffmpeg', '-v', 'error', '-i', str(video), '-vn',
                                '-ar', '8000', '-ac', '1', '-f', 'f32le', '-'])
        samples = array.array('f', data)

        def level(freq, start):
            part = samples[start:start+3200]
            angle = math.tau * freq / 8000
            return math.hypot(*(sum(v * f(i*angle) for i, v in enumerate(part))
                                for f in (math.sin, math.cos)))

        self.assertGreater(level(440, 12000), 100)
        self.assertGreater(level(880, 3200), 5)
        self.assertLess(level(880, 12000), level(880, 3200) * 0.6)

    def test_short_input_and_single_cut(self):
        p = dict(example(), keep=[[33, 2055]], effects=[])
        del p['music']
        del p['music_gain']
        self.assertTrue(self.run_job(p).exists())
        p['keep'] = [[0, 9600]]
        self.assertFalse(self.run_job(p, 'bad', False).exists())
