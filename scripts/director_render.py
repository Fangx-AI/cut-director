"""Local SDR preview backend for director.py. No network or third-party Python packages."""
import json
import subprocess

LOCAL = ['-protocol_whitelist', 'file', '-format_whitelist',
         'mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,wav,mp3,flac,ogg,aac']


def probe(path, track, minimum_ms=0):
    cmd = ['ffprobe', '-v', 'error', *LOCAL, '-select_streams', track + ':0',
           '-show_entries', 'stream=duration,start_time,width,height,color_transfer:format=duration',
           '-of', 'json', str(path)]
    info = json.loads(subprocess.check_output(cmd))
    if not info.get('streams'):
        raise ValueError(f"{path.name}: missing {track} track")
    stream = info['streams'][0]
    if stream.get('color_transfer') in ('smpte2084', 'arib-std-b67'):
        raise ValueError(f"{path.name}: tone-map HDR separately")
    duration = float(stream.get('duration', info.get('format', {}).get('duration', 0)))
    if 1000 * duration + 1 < minimum_ms:
        raise ValueError(f"{path.name}: {track} too short for {minimum_ms} ms")
    return duration, stream


def render(project, plan, root, out):
    args = ['ffmpeg', '-v', 'error', '-nostdin', '-n']

    def add(name, track, minimum_ms):
        path = (root / name).resolve(strict=True)
        if not path.is_relative_to(root) or not path.is_file():
            raise ValueError(f"outside project: {name}")
        _, stream = probe(path, track, minimum_ms)
        args.extend([*LOCAL, '-i', str(path)])
        return path, float(stream.get('start_time', 0))

    w, h = project['size']
    fps = project['fps']
    cuts = plan['cuts']
    end = cuts[-1]['source'][1]
    source, start = add(project['source'], 'v', end)
    _, voice = probe(source, 'a', end)
    if abs(float(voice.get('start_time', 0)) - start) > 0.03:
        raise ValueError("align source track starts before rendering")
    count = len(cuts)
    fit = (f"scale={w}:{h}:force_original_aspect_ratio=decrease:force_divisible_by=2,"
           f"pad={w}:{h}:(ow-iw)/2:(oh-ih)/2,setsar=1")
    audio = "asetpts=PTS-STARTPTS,aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo"
    video = f"setpts=PTS-STARTPTS,fps={fps},tpad=stop_mode=clone:stop=1"
    graph = [
        f"[0:v:0]{video},split={count}" + ''.join(f'[v{i}]' for i in range(count)),
        f"[0:a:0]{audio},asplit={count}" + ''.join(f'[a{i}]' for i in range(count)),
    ]
    for i, cut in enumerate(cuts):
        a, b = cut['source']
        first = cut['first']
        graph.append(f"[v{i}]trim=start_frame={first}:end_frame={first+cut['frames']},"
                     f"setpts=PTS-STARTPTS[vt{i}]")
        graph.append(f"[a{i}]atrim=start_sample={a*48}:end_sample={b*48},asetpts=PTS-STARTPTS,"
                     f"afade=t=in:d=0.025,afade=t=out:st={(b-a-25)/1000}:d=0.025[at{i}]")
    graph.append(''.join(f'[vt{i}]' for i in range(count)) +
                 f"concat=n={count}:v=1:a=0,setpts=N/{fps}/TB,{fit},format=yuv420p[base0]")
    graph.append(''.join(f'[at{i}]' for i in range(count)) + f"concat=n={count}:v=0:a=1[voice]")

    index = 1
    for i, effect in enumerate(plan['effects']):
        x, y, bw, bh = effect['box']
        first, last = effect['frames']
        enable = f"enable='between(n,{first},{last-1})'"
        base, result = f"[base{i}]", f"[base{i+1}]"
        if effect['kind'] == 'focus':
            masks = [(0, 0, w, y), (0, y+bh, w, h-y-bh), (0, y, x, bh), (x+bw, y, w-x-bw, bh)]
            boxes = [f"drawbox={l}:{t}:{width}:{height}:black@0.52:fill:{enable}"
                     for l, t, width, height in masks if width and height]
            boxes.append(f"drawbox={x}:{y}:{bw}:{bh}:0xFFE566:3:{enable}")
            graph.append(base + ','.join(boxes) + result)
        elif effect['kind'] == 'punch':
            graph.append(f"{base}split[normal{i}][detail{i}]")
            graph.append(f"[detail{i}]crop={bw}:{bh}:{x}:{y},scale={w}:{h},setsar=1[zoom{i}]")
            graph.append(f"[normal{i}][zoom{i}]overlay={enable}{result}")
        else:
            offset = effect.get('offset', 0)
            length = last - first
            add(effect['file'], 'v', offset + round(length*1000/fps))
            entrance = effect.get('enter', 'cut')
            ramp = min(0.24, length / (fps * 3))
            fade = f",fade=in:d={ramp}:alpha=1" if entrance != 'cut' else ''
            start = first / fps
            pos = str(y)
            if entrance == 'rise':
                pos += f"+{round(bh*0.1)}*pow(max(0,1-(t-{start})/{ramp}),3)"
            graph.append(f"[{index}:v:0]setpts=PTS-STARTPTS,trim=start={offset/1000},"
                         f"setpts=PTS-STARTPTS,fps={fps},tpad=stop_mode=clone:stop=1,"
                         f"trim=end_frame={length},scale={bw}:{bh}:force_original_aspect_ratio=decrease:"
                         f"force_divisible_by=2,pad={bw}:{bh}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
                         f"format=yuva420p{fade},setpts=PTS+{first}[layer{i}]")
            graph.append(f"{base}[layer{i}]overlay=x={x}:y='{pos}':eof_action=pass:"
                         f"repeatlast=0:{enable}{result}")
            index += 1

    sound = '[voice]'
    duration = plan['duration_ms'] / 1000
    if 'music' in project:
        add(project['music'], 'a', plan['duration_ms'])
        graph.extend([
            f"[{index}:a:0]{audio},atrim=end={duration},volume={project.get('music_gain', 0.15)},afade=in:d=0.1,"
            f"afade=out:st={max(0,duration-0.4)}:d={min(duration,0.4)}[bed]",
            "[voice]asplit[lead][key]",
            "[bed][key]sidechaincompress=threshold=0.035:ratio=6:attack=12:release=280[duck]",
            "[lead][duck]amix=inputs=2:duration=first:normalize=0,"
            "alimiter=limit=0.94:level=false:latency=true[mix]",
        ])
        sound = '[mix]'

    draft = out / 'preview.partial.mp4'
    graph_path = out / 'filters.txt'
    graph_path.write_text(';\n'.join(graph), encoding='ascii')
    # File input also avoids the Windows command line length limit for many cuts.
    version = subprocess.check_output(['ffmpeg', '-version'], text=True).split()[2]
    major = version.lstrip('n').split('.')[0]
    if major.isdigit() and int(major) >= 7:
        args += ['-/filter_complex', str(graph_path)]
    elif major.isdigit():
        args += ['-filter_complex_script', str(graph_path)]
    else:
        args += ['-filter_complex', ';'.join(graph)]
    args += ['-map', f"[base{len(plan['effects'])}]",
             '-map', sound, '-c:v', 'libx264', '-crf', '18', '-pix_fmt', 'yuv420p', '-r', str(fps),
             '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', str(draft)]
    subprocess.run(args, check=True)
    vd, stream = probe(draft, 'v')
    ad, _ = probe(draft, 'a')
    if ([stream['width'], stream['height']] != [w, h] or abs(vd * fps - plan['frames']) > 0.5
            or abs(ad - duration) > 0.05 or abs(ad - vd) > 0.1):
        raise ValueError(f"check failed: video {vd}s, audio {ad}s, expected {duration}s")
    draft.rename(out / 'preview.mp4')
