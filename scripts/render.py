#!/usr/bin/env python3
"""Single-pass deterministic renderer for CutDirector.

Pipeline (absorbs video-use + tenfoldmarc + MakeMyClip best practices):
  1. Per-segment extract: enforce CFR (-fps_mode cfr), auto HDR->SDR tonemap,
     bake 25ms audio fades (afade in/out) to eliminate pops.
  2. Lossless -c copy concat into base.mp4 (using bare filenames in concat.txt for Windows safety).
  3. Single final composite pass:
     - Overlay all transparent whiteboard motion assets with PTS shift (setpts=PTS-STARTPTS+T/TB)
     - Mix subtle UI SFX (-14 dB under speech) when present
     - Burn styled ASS subtitles LAST on top of everything (Windows-escaped filter path)
     - Optional EBU R128 loudness normalization (--loudnorm -14)
  4. Optional --preview (720p fast review) and --fcpxml (FCPXML 1.10 handoff to Resolve/FCP).
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from subtitle_pipeline import escape_ffmpeg_filter_path  # noqa: E402


def _run(cmd: list[str]) -> None:
    subprocess.run(cmd, check=True)


def write_fcpxml(edl: dict, probe: dict, out_path: Path) -> None:
    """Export rough-cut keep_segments as FCPXML 1.10 for DaVinci Resolve / Final Cut Pro."""
    fps = int(round(float(probe.get("fps", 30))))
    fps = max(24, fps)
    w, h = int(probe.get("width", 1920)), int(probe.get("height", 1080))
    total_dur = float(edl.get("total_output_duration", 0.0))
    src_dur = float(probe.get("duration", total_dur))
    src_uri = Path(edl["source"]).resolve().as_uri()

    def frac(sec: float) -> str:
        frames = int(round(sec * fps))
        return f"{frames}/{fps}s"

    root = ET.Element("fcpxml", version="1.10")
    res = ET.SubElement(root, "resources")
    ET.SubElement(res, "format", id="r1", frameDuration=f"1/{fps}s", width=str(w), height=str(h))
    asset = ET.SubElement(
        res, "asset", id="r2", name=Path(edl["source"]).name,
        start="0s", duration=frac(src_dur), hasVideo="1", hasAudio="1", format="r1",
    )
    ET.SubElement(asset, "media-rep", kind="original-media", src=src_uri)

    lib = ET.SubElement(root, "library")
    ev = ET.SubElement(lib, "event", name="CutDirector")
    proj = ET.SubElement(ev, "project", name="CutDirector_RoughCut")
    seq = ET.SubElement(proj, "sequence", format="r1", duration=frac(total_dur))
    spine = ET.SubElement(seq, "spine")
    for seg in edl.get("keep_segments", []):
        dur = float(seg["source_end"]) - float(seg["source_start"])
        ET.SubElement(
            spine, "asset-clip",
            name=seg.get("id", "clip"), ref="r2",
            offset=frac(float(seg["output_start"])),
            start=frac(float(seg["source_start"])),
            duration=frac(dur),
        )
    tree = ET.ElementTree(root)
    ET.indent(tree, space="  ")
    tree.write(out_path, encoding="utf-8", xml_declaration=True)


def build_camera_beats_filter(
    beats: list[dict],
    out_w: int,
    out_h: int,
    fps: float,
    in_label: str = "[0:v]",
) -> tuple[list[str], str]:
    """Build FFmpeg filtergraph segments for 4:6 speaker shifts, punch-ins, and smooth push-in."""
    n = len(beats)
    if n == 0:
        return [], in_label
    parts: list[str] = []
    splits = "".join(f"[cs{i}]" for i in range(n))
    parts.append(f"{in_label}split={n}{splits}")
    out_labels = []
    for i, b in enumerate(beats):
        s = float(b["start"])
        e = float(b["end"])
        zoom = float(b.get("zoom", 1.12))
        shift = str(b.get("shift", "center"))  # 'left' (speaker left for right board), 'right', 'center'
        mode = str(b.get("mode", "cut"))
        if mode == "push_in":
            z_end = float(b.get("zoom_end", zoom))
            ramp_frames = max(1, int(round(float(b.get("ramp_sec", 3.5)) * fps)))
            z_delta = max(0.01, z_end - 1.0)
            pan_px = 200 if shift == "right" else (-200 if shift == "left" else 0)
            x_expr = f"max(0,min(iw-iw/zoom,iw/2-(iw/zoom/2)-min(1,in/{ramp_frames})*{pan_px}))"
            parts.append(
                f"[cs{i}]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS,"
                f"zoompan=z='min({z_end:.3f},1+{z_delta:.3f}*min(1,in/{ramp_frames}))':"
                f"x='{x_expr}':y='ih/2-(ih/zoom/2)':d=1:s={out_w}x{out_h}:fps={fps:.3f},setsar=1[cb{i}]"
            )
        else:
            if shift == "right":
                x_crop = "0"
            elif shift == "left":
                x_crop = f"iw-iw/{zoom:.3f}"
            else:
                x_crop = f"(iw-iw/{zoom:.3f})/2"
            parts.append(
                f"[cs{i}]trim={s:.3f}:{e:.3f},setpts=PTS-STARTPTS,"
                f"crop=iw/{zoom:.3f}:ih/{zoom:.3f}:{x_crop}:(ih-ih/{zoom:.3f})/2,"
                f"scale={out_w}:{out_h}:flags=lanczos,setsar=1[cb{i}]"
            )
        out_labels.append(f"[cb{i}]")
    parts.append(f"{''.join(out_labels)}concat=n={n}:v=1:a=0[vcam]")
    return parts, "[vcam]"


def render_video(
    edl_path: Path,
    out_path: Path,
    probe_path: Path | None = None,
    motion_manifest_path: Path | None = None,
    ass_path: Path | None = None,
    fonts_dir: Path | None = None,
    preview: bool = False,
    loudnorm: float | None = None,
    fcpxml_out: Path | None = None,
    grade: str | None = None,
    voice_polish: bool = False,
    camera_beats_path: Path | None = None,
    bgm_path: Path | None = None,
    bgm_volume: float = 0.14,
    sfx_plan_path: Path | None = None,
    output_size: tuple[int, int] | None = None,
) -> Path:
    edl = json.loads(edl_path.read_text(encoding="utf-8"))
    source = Path(edl["source"])
    work_dir = edl_path.parent
    probe = json.loads(probe_path.read_text(encoding="utf-8")) if (probe_path and probe_path.exists()) else {}

    fps = float(probe.get("fps", 30.0))
    is_hdr = bool(probe.get("is_hdr", False))
    fade_s = float(edl.get("fade_ms", 25)) / 1000.0
    keeps = edl.get("keep_segments", [])
    if not keeps:
        raise SystemExit("edl.json 中没有保留段 keep_segments")

    if fcpxml_out:
        write_fcpxml(edl, probe, fcpxml_out)

    seg_dir = work_dir / "clips"
    seg_dir.mkdir(parents=True, exist_ok=True)
    concat_lines = []

    hdr_vf = (
        "zscale=t=linear:npl=100,format=gbrpf32le,tonemap=hable,"
        "zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
    )
    crf = "26" if preview else "18"
    preset = "veryfast" if preview else "medium"

    # Step 1: Per-segment extract with CFR + HDR tonemap + 25ms audio fades
    for seg in keeps:
        sid = seg["id"]
        s = float(seg["source_start"])
        e = float(seg["source_end"])
        dur = max(0.05, e - s)
        seg_file = seg_dir / f"{sid}.mp4"
        vf_parts = []
        if is_hdr:
            vf_parts.append(hdr_vf)
        if preview:
            vf_parts.append("scale='if(gte(iw,ih),1280,-2)':'if(gte(iw,ih),-2,1280)'")
        vf_parts.append("format=yuv420p")

        f_d = min(fade_s, dur / 3.0)
        af = f"afade=t=in:st=0:d={f_d:.3f},afade=t=out:st={max(0.0, dur - f_d):.3f}:d={f_d:.3f}"

        cmd = [
            "ffmpeg", "-v", "error", "-y",
            "-ss", f"{s:.3f}", "-to", f"{e:.3f}", "-i", str(source),
            "-vf", ",".join(vf_parts),
            "-af", af,
            "-fps_mode", "cfr", "-r", f"{fps:.3f}",
            "-c:v", "libx264", "-crf", crf, "-preset", preset,
            "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
            str(seg_file),
        ]
        _run(cmd)
        # Bare filename inside seg_dir avoids Windows drive-colon concat issues.
        concat_lines.append(f"file '{seg_file.name}'")

    concat_txt = seg_dir / "concat.txt"
    concat_txt.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    base_mp4 = work_dir / "base.mp4"
    _run([
        "ffmpeg", "-v", "error", "-y",
        "-f", "concat", "-safe", "0",
        "-i", str(concat_txt),
        "-c", "copy",
        str(base_mp4),
    ])

    # Load overlays, SFX, camera beats & BGM
    overlays = []
    sfx_list = []
    if motion_manifest_path and motion_manifest_path.exists():
        mm = json.loads(motion_manifest_path.read_text(encoding="utf-8"))
        overlays = [o for o in mm.get("overlays", []) if o.get("file") and Path(o["file"]).exists()]
        sfx_list = [s for s in mm.get("sfx", []) if s.get("file") and Path(s["file"]).exists()]
    if sfx_plan_path and sfx_plan_path.exists():
        sp = json.loads(sfx_plan_path.read_text(encoding="utf-8"))
        for item in sp if isinstance(sp, list) else sp.get("sfx", []):
            if item.get("file") and Path(item["file"]).exists():
                sfx_list.append(item)

    camera_beats = []
    if camera_beats_path and camera_beats_path.exists():
        cb_raw = json.loads(camera_beats_path.read_text(encoding="utf-8"))
        camera_beats = cb_raw if isinstance(cb_raw, list) else cb_raw.get("beats", [])

    has_bgm = bool(bgm_path and bgm_path.exists())
    has_ass = bool(ass_path and ass_path.exists())
    if (
        not overlays and not sfx_list and not has_ass and loudnorm is None
        and not grade and not voice_polish and not camera_beats and not has_bgm
    ):
        out_path.write_bytes(base_mp4.read_bytes())
        return out_path

    # Step 3: Single composite pass (camera beats -> grade -> overlays -> subtitles LAST + sidechain BGM & SFX)
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", str(base_mp4)]
    for ov in overlays:
        cmd.extend(["-i", str(ov["file"])])
    bgm_idx = None
    if has_bgm:
        bgm_idx = 1 + len(overlays)
        cmd.extend(["-i", str(bgm_path)])
    sfx_base_idx = 1 + len(overlays) + (1 if has_bgm else 0)
    for sx in sfx_list:
        cmd.extend(["-i", str(sx["file"])])

    out_w = output_size[0] if output_size else int(probe.get("width", 1920))
    out_h = output_size[1] if output_size else int(probe.get("height", 1080))
    fc_parts = []
    v_label = "[0:v]"
    if camera_beats:
        cb_parts, v_label = build_camera_beats_filter(camera_beats, out_w, out_h, fps, v_label)
        fc_parts.extend(cb_parts)
    if grade == "neutral_punch":
        fc_parts.append(f"{v_label}eq=contrast=1.06:brightness=0.015:saturation=1.07,vignette=angle=PI/7[vgrade]")
        v_label = "[vgrade]"
    elif grade:
        fc_parts.append(f"{v_label}{grade}[vgrade]")
        v_label = "[vgrade]"

    for idx, ov in enumerate(overlays, 1):
        st = float(ov.get("start", 0.0))
        ox, oy = int(ov.get("x", 0)), int(ov.get("y", 0))
        if ov.get("full_canvas"):
            fc_parts.append(f"[{idx}:v]scale={out_w}:{out_h}:flags=lanczos,setpts=PTS-STARTPTS+{st:.3f}/TB[ov{idx}]")
            ox, oy = 0, 0
        elif preview and probe.get("width"):
            pw = 1280 if int(probe["width"]) >= int(probe["height"]) else int(round(1280 * probe["width"] / probe["height"]))
            ratio = pw / float(probe["width"])
            ox, oy = int(round(ox * ratio)), int(round(oy * ratio))
            ow = max(2, int(round(int(ov["width"]) * ratio)) // 2 * 2)
            oh = max(2, int(round(int(ov["height"]) * ratio)) // 2 * 2)
            fc_parts.append(f"[{idx}:v]scale={ow}:{oh},setpts=PTS-STARTPTS+{st:.3f}/TB[ov{idx}]")
        else:
            fc_parts.append(f"[{idx}:v]setpts=PTS-STARTPTS+{st:.3f}/TB[ov{idx}]")
        nxt = f"[v{idx}]"
        fc_parts.append(f"{v_label}[ov{idx}]overlay={ox}:{oy}:eof_action=pass:shortest=0{nxt}")
        v_label = nxt

    if has_ass:
        esc_ass = escape_ffmpeg_filter_path(ass_path)
        ass_opt = f"ass='{esc_ass}'"
        if fonts_dir and fonts_dir.exists():
            ass_opt += f":fontsdir='{escape_ffmpeg_filter_path(fonts_dir)}'"
        fc_parts.append(f"{v_label}{ass_opt}[vout]")
        v_label = "[vout]"
    elif v_label == "[0:v]":
        fc_parts.append("[0:v]null[vout]")
        v_label = "[vout]"

    # Audio graph: broadcast voice polish + optional sidechain-ducked BGM + optional studio Foley SFX + loudnorm
    a_label = "[0:a]"
    if voice_polish:
        fc_parts.append(f"{a_label}highpass=f=85,acompressor=threshold=-18dB:ratio=2.5:attack=10:release=120:makeup=2,aformat=sample_rates=48000:channel_layouts=stereo[avoice]")
        a_label = "[avoice]"
    elif has_bgm or sfx_list:
        fc_parts.append(f"{a_label}aformat=sample_rates=48000:channel_layouts=stereo[avoice]")
        a_label = "[avoice]"

    if has_bgm or sfx_list:
        mix_inputs = []
        if has_bgm:
            fc_parts.append(f"{a_label}asplit=2[vox_main][vox_sc]")
            mix_inputs.append("[vox_main]")
            fc_parts.append(f"[{bgm_idx}:a]volume={bgm_volume:.3f},aformat=sample_rates=48000:channel_layouts=stereo[bgm_pre]")
            fc_parts.append("[bgm_pre][vox_sc]sidechaincompress=threshold=0.03:ratio=6:attack=15:release=260[bgm_duck]")
            mix_inputs.append("[bgm_duck]")
        else:
            mix_inputs.append(a_label)
        for j, sx in enumerate(sfx_list):
            ms = max(0, int(round(float(sx["at"]) * 1000)))
            vol = float(sx.get("volume", 0.22))
            fc_parts.append(f"[{sfx_base_idx + j}:a]volume={vol:.3f},aformat=sample_rates=48000:channel_layouts=stereo,adelay={ms}|{ms}[sfx{j}]")
            mix_inputs.append(f"[sfx{j}]")
        fc_parts.append(f"{''.join(mix_inputs)}amix=inputs={len(mix_inputs)}:duration=first:normalize=0[amix]")
        a_label = "[amix]"

    if loudnorm is not None:
        fc_parts.append(f"{a_label}loudnorm=I={loudnorm}:TP=-1.5:LRA=11[aout]")
        a_label = "[aout]"
    elif a_label == "[0:a]":
        fc_parts.append("[0:a]anull[aout]")
        a_label = "[aout]"

    cmd.extend([
        "-filter_complex", ";".join(fc_parts),
        "-map", v_label, "-map", a_label,
        "-c:v", "libx264", "-crf", crf, "-preset", preset, "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart",
        str(out_path),
    ])
    _run(cmd)
    return out_path


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="CutDirector 单次编码合成引擎")
    p.add_argument("edl", help="edl.json 路径")
    p.add_argument("-o", "--out", required=True, help="输出视频路径")
    p.add_argument("--probe", help="probe.json 路径")
    p.add_argument("--motion", help="motion_manifest.json 路径")
    p.add_argument("--ass", help="styled.ass 路径")
    p.add_argument("--fonts-dir", help="字体目录路径")
    p.add_argument("--preview", action="store_true", help="输出 720p 快速预览版")
    p.add_argument("--loudnorm", type=float, default=None, help="目标响度 LUFS（如 -14）")
    p.add_argument("--fcpxml", help="可选：同步导出 FCPXML 1.10 工程文件")
    p.add_argument("--grade", default=None, help="可选调色预设（如 neutral_punch）或原始 ffmpeg 滤镜")
    p.add_argument("--voice-polish", action="store_true", help="启用广播级人声润色（85Hz 高通 + 轻度压缩）")
    p.add_argument("--camera-beats", help="可选：camera_beats.json（4:6 人物让位、Punch-in 与丝滑缓推）")
    p.add_argument("--bgm", help="可选：底层节奏 BGM 音频路径（自动启用 Sidechain 闪避）")
    p.add_argument("--bgm-volume", type=float, default=0.14, help="BGM 闪避前基础音量（默认 0.14）")
    p.add_argument("--sfx-plan", help="可选：sfx_plan.json（真实 Foley 轻音效卡点列表）")
    p.add_argument("--output-size", help="可选：强制输出分辨率，如 2560x1440")
    args = p.parse_args(argv)

    edl_path = Path(args.edl)
    probe_path = Path(args.probe) if args.probe else edl_path.parent / "probe.json"
    out_size = tuple(int(v) for v in args.output_size.lower().split("x")) if args.output_size else None
    render_video(
        edl_path=edl_path,
        out_path=Path(args.out),
        probe_path=probe_path,
        motion_manifest_path=Path(args.motion) if args.motion else None,
        ass_path=Path(args.ass) if args.ass else None,
        fonts_dir=Path(args.fonts_dir) if args.fonts_dir else None,
        preview=args.preview,
        loudnorm=args.loudnorm,
        fcpxml_out=Path(args.fcpxml) if args.fcpxml else None,
        grade=args.grade,
        voice_polish=args.voice_polish,
        camera_beats_path=Path(args.camera_beats) if args.camera_beats else None,
        bgm_path=Path(args.bgm) if args.bgm else None,
        bgm_volume=args.bgm_volume,
        sfx_plan_path=Path(args.sfx_plan) if args.sfx_plan else None,
        output_size=out_size,
    )
    print(f"rendered -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
