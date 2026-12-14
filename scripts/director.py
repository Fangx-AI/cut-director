#!/usr/bin/env python3
"""Compile a single-camera edit in source milliseconds. Render only on request."""
import argparse
import json
import subprocess
from pathlib import Path


def require(ok, message):
    if not ok:
        raise ValueError(message)


def fields(obj, required, optional=()):
    require(isinstance(obj, dict), "expected a JSON object")
    missing = set(required) - obj.keys()
    extra = obj.keys() - set(required) - set(optional)
    require(not missing and not extra, f"missing {sorted(missing)}, unknown {sorted(extra)}")


def integers(values, count):
    require(isinstance(values, list) and len(values) == count and
            all(type(v) is int and v >= 0 for v in values), f"expected {count} nonnegative integers")
    return values


def span(values):
    a, b = integers(values, 2)
    require(a < b, f"empty or reversed range {values}")
    return a, b


def asset(name):
    require(isinstance(name, str) and name.strip() and not Path(name).anchor and
            ':' not in name and '..' not in Path(name).parts, "expected project-relative file")
    return name


def compile_plan(project):
    fields(project, ['source', 'size', 'fps', 'keep'], ['effects', 'captions', 'music', 'music_gain'])
    asset(project['source'])
    w, h = integers(project['size'], 2)
    fps = project['fps']
    require(min(w, h) >= 64 and max(w, h) <= 8192 and w % 2 == h % 2 == 0, "invalid even size")
    require(type(fps) is int and 12 <= fps <= 60, "fps must be an integer from 12 to 60")
    for key in ('keep', 'effects', 'captions'):
        require(isinstance(project.get(key, []), list), f"{key} must be an array")
    if 'music' in project:
        asset(project['music'])
    if 'music_gain' in project:
        gain = project['music_gain']
        require('music' in project and type(gain) in (float, int) and 0 <= gain <= 1,
                "music_gain needs music and a linear gain from 0 to 1")

    def frame(ms):
        return (ms * fps + 500) // 1000

    cuts, effects, captions = [], [], []
    end = previous = 0
    for item in project['keep']:
        a, b = span(item)
        require(a >= previous and b - a >= 100, f"out of order or too short: {item}")
        start, end = end, end + b - a
        cuts.append(dict(source=item, output=[start, end], first=frame(a),
                         frames=frame(end) - frame(start)))
        previous = b
    require(cuts, "keep cannot be empty")

    def locate(interval):
        a, b = span(interval)
        for cut in cuts:
            left, right = cut['source']
            if left <= a and b <= right:
                shift = cut['output'][0] - left
                return [a + shift, b + shift]
        raise ValueError(f"anchor {interval} missing or crosses a cut; review the edit")

    for cue in project.get('captions', []):
        fields(cue, ['at', 'text'])
        output = locate(cue['at'])
        require(not captions or output[0] >= captions[-1]['output'][1], "captions overlap")
        text = cue['text']
        require(isinstance(text, str) and text.strip() and '\n' not in text and '\r' not in text,
                "expected one line of caption text")
        captions.append(dict(cue, output=output))

    for cue in project.get('effects', []):
        kind = cue.get('kind') if isinstance(cue, dict) else None
        require(kind in ('focus', 'punch', 'insert'), f"unknown effect {kind}")
        fields(cue, ['at', 'kind', 'box', 'why'] + (['file'] if kind == 'insert' else []),
               ['offset', 'enter'] if kind == 'insert' else [])
        require(isinstance(cue['why'], str) and cue['why'].strip(), "missing editorial reason")
        x, y, bw, bh = integers(cue['box'], 4)
        require(min(bw, bh) >= 16 and x + bw <= w and y + bh <= h and
                all(v % 2 == 0 for v in cue['box']), "box outside canvas or odd dimensions")
        if kind == 'punch':
            require(bw * h == bh * w, "punch must preserve aspect ratio")
        if kind == 'insert':
            asset(cue['file'])
            integers([cue.get('offset', 0)], 1)
            require(cue.get('enter', 'cut') in ('cut', 'fade', 'rise'), "invalid entrance")
        output = locate(cue['at'])
        first, last = map(frame, output)
        require(last > first, "effect shorter than one frame")
        effects.append(dict(cue, output=output, frames=[first, last]))
    return dict(cuts=cuts, effects=effects, captions=captions, duration_ms=end, frames=frame(end))


def timestamp(ms):
    seconds, ms = divmod(ms, 1000)
    minutes, seconds = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    return f'{hours:02}:{minutes:02}:{seconds:02},{ms:03}'


def srt(plan):
    return '\n'.join(f"{i}\n{timestamp(a)} --> {timestamp(b)}\n{cue['text']}\n"
                     for i, cue in enumerate(plan['captions'], 1) for a, b in [cue['output']])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('project', type=Path)
    parser.add_argument('out', type=Path, help="new directory")
    parser.add_argument('--render', action='store_true')
    args = parser.parse_args()
    try:
        project = json.loads(args.project.read_text(encoding='utf-8-sig'))
        plan = compile_plan(project)
        args.out.mkdir(parents=True, exist_ok=False)
        (args.out / 'plan.json').write_text(json.dumps(plan, ensure_ascii=False, indent=2),
                                            encoding='utf8')
        if plan['captions']:
            (args.out / 'captions.srt').write_text(srt(plan), encoding='utf8')
        if args.render:
            from director_render import render
            render(project, plan, args.project.resolve().parent, args.out)
        print(f"{plan['duration_ms']} ms, {plan['frames']} frames -> {args.out}")
    except (OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
