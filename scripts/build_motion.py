#!/usr/bin/env python3
"""Whiteboard & MG Motion Graphics builder for CutDirector.

Reads motion_plan.json and renders transparent whiteboard/UI info cards strictly
inside face-safe wing zones (left/right for 16:9 landscape; top/mid for 9:16 portrait).

Templates:
  - browser_typing   : Whiteboard browser/console card with typewriter URL & lines
  - flow_steps       : Stacked step cards with downward arrows + green verified badge
  - pain_cross       : Warning whiteboard card with bold red X + dark pill tags
  - action_progress  : Action panel + green button + progress bar + mouse click + gold callout
  - callout_badge    : High-contrast stat/quote whiteboard badge
  - checklist        : Whiteboard checklist with progressive green checkmarks

Backends:
  - pillow : Crisp RGBA frames rendered via Pillow + encoded to transparent WebM/MOV (default zero-browser backend)
  - html   : Generates self-contained HTML/CSS/JS + hyperframes.json slots for HyperFrames rendering
  - auto   : Uses pillow when available, else html
"""
from __future__ import annotations

import argparse
import json
import math
import os
import platform
import shutil
import struct
import subprocess
import tempfile
import wave
from pathlib import Path

TEMPLATES = ("browser_typing", "flow_steps", "pain_cross", "action_progress", "callout_badge", "checklist")


def ease_out_cubic(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def compute_slot_box(width: int, height: int, slot: str) -> tuple[int, int, int, int]:
    """Return (x, y, w, h) strictly inside face-safe zones."""
    is_landscape = width >= height
    if is_landscape:
        w = int(round(width * 0.30))
        h = int(round(height * 0.72))
        y = int(round(height * 0.05))
        x = int(round(width * 0.025)) if slot != "right" else int(round(width * 0.975)) - w
    else:
        w = int(round(width * 0.86))
        x = (width - w) // 2
        if slot == "mid":
            h = int(round(height * 0.16))
            y = int(round(height * 0.56))
        else:
            h = int(round(height * 0.28))
            y = int(round(height * 0.07))
    # Even pixels for video codecs
    w = max(64, w - (w % 2))
    h = max(64, h - (h % 2))
    return x, y, w, h


def find_font_file(preferred: str | None = None) -> str | None:
    if preferred and Path(preferred).exists():
        return preferred
    sys_name = platform.system()
    candidates: list[Path] = []
    if sys_name == "Windows":
        fdir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        candidates = [fdir / "msyhbd.ttc", fdir / "msyh.ttc", fdir / "simhei.ttf", fdir / "arialbd.ttf"]
    elif sys_name == "Darwin":
        candidates = [Path("/System/Library/Fonts/PingFang.ttc"), Path("/System/Library/Fonts/Hiragino Sans GB.ttc")]
    else:
        candidates = [
            Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
            Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc"),
            Path("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"),
        ]
    for p in candidates:
        if p.exists():
            return str(p)
    return None


def synthesize_sfx(kind: str, out_wav: Path, sample_rate: int = 44100) -> None:
    """Synthesize subtle, clean UI SFX (pop / click / ding) in pure Python."""
    dur = 0.14 if kind == "pop" else 0.08 if kind == "click" else 0.30
    n = int(sample_rate * dur)
    frames = bytearray()
    for i in range(n):
        t = i / sample_rate
        env = math.exp(-t * (28.0 if kind == "click" else 16.0 if kind == "pop" else 8.5))
        if kind == "pop":
            freq = 360.0 + 420.0 * ease_out_cubic(min(1.0, t / 0.09))
            val = math.sin(2 * math.pi * freq * t) * env * 0.45
        elif kind == "click":
            val = (math.sin(2 * math.pi * 1200.0 * t) * 0.5 + math.sin(2 * math.pi * 2400.0 * t) * 0.3) * env * 0.40
        else:  # ding
            val = (math.sin(2 * math.pi * 880.0 * t) * 0.6 + math.sin(2 * math.pi * 1320.0 * t) * 0.35) * env * 0.40
        sample = max(-32767, min(32767, int(val * 32767)))
        frames.extend(struct.pack("<h", sample))
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(frames))


def _load_font(font_path: str | None, size: int):
    from PIL import ImageFont  # type: ignore

    if font_path:
        try:
            return ImageFont.truetype(font_path, size)
        except Exception:
            pass
    return ImageFont.load_default()


def _draw_card(draw, box, fill=(255, 255, 255, 248), outline=(28, 36, 48, 255), radius=14, border=3, shadow=True):
    x0, y0, x1, y1 = box
    if shadow:
        draw.rounded_rectangle((x0 + 6, y0 + 8, x1 + 6, y1 + 8), radius=radius, fill=(15, 23, 42, 70))
    draw.rounded_rectangle((x0, y0, x1, y1), radius=radius, fill=fill, outline=outline, width=border)


def render_overlay_frame_pillow(overlay: dict, box_w: int, box_h: int, local_t: float, duration: float, font_path: str | None):
    from PIL import Image, ImageDraw  # type: ignore

    img = Image.new("RGBA", (box_w, box_h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Entrance (0..0.28s) and gentle exit (last 0.20s)
    enter_p = ease_out_cubic(min(1.0, local_t / 0.28))
    exit_p = 1.0 if local_t < max(0.3, duration - 0.20) else max(0.0, (duration - local_t) / 0.20)
    alpha_scale = enter_p * exit_p
    y_shift = int((1.0 - enter_p) * 28)

    pad = max(12, int(box_w * 0.04))
    inner_w = box_w - 2 * pad
    scale = max(0.65, box_w / 720.0)
    f_title = _load_font(font_path, int(28 * scale))
    f_body = _load_font(font_path, int(24 * scale))
    f_small = _load_font(font_path, int(20 * scale))
    f_big = _load_font(font_path, int(46 * scale))

    tpl = overlay.get("template", "callout_badge")
    data = overlay.get("data", {})

    if tpl == "browser_typing":
        card_h = min(box_h - 2 * pad, int(280 * scale))
        y0 = pad + y_shift
        _draw_card(draw, (pad, y0, pad + inner_w, y0 + card_h), radius=12, border=3)
        # Header divider
        hdr_h = int(48 * scale)
        draw.line((pad, y0 + hdr_h, pad + inner_w, y0 + hdr_h), fill=(200, 210, 224, 255), width=2)
        draw.text((pad + 18, y0 + 10), str(data.get("title", "Google Search Console")), fill=(37, 99, 235, 255), font=f_title)
        # URL bar with typewriter
        url = str(data.get("url", "https://yourdomain.com"))
        shown = max(1, int(len(url) * min(1.0, max(0.0, (local_t - 0.15) / 0.9))))
        bar_y = y0 + hdr_h + 16
        bar_h = int(44 * scale)
        draw.rounded_rectangle((pad + 16, bar_y, pad + inner_w - 16, bar_y + bar_h), radius=8,
                               fill=(241, 245, 249, 255), outline=(59, 130, 246, 255), width=2)
        cursor = "|" if int(local_t * 6) % 2 == 0 and shown < len(url) else ""
        draw.text((pad + 28, bar_y + 8), url[:shown] + cursor, fill=(15, 23, 42, 255), font=f_body)
        # Extra lines
        ly = bar_y + bar_h + 18
        for idx, line in enumerate(data.get("lines", [])[:3]):
            if local_t >= 0.6 + idx * 0.35:
                draw.text((pad + 22, ly), f"• {line}", fill=(30, 41, 59, 255), font=f_small)
                ly += int(34 * scale)

    elif tpl == "flow_steps":
        steps = data.get("steps", [{"label": "Step 1", "detail": "配置参数"}, {"label": "✓ 完成", "detail": "验证通过", "status": "ok"}])
        y = pad + y_shift
        step_h = int(110 * scale)
        gap = int(34 * scale)
        for idx, st in enumerate(steps[:3]):
            if local_t < idx * 0.45:
                continue
            is_ok = st.get("status") == "ok"
            fill = (34, 197, 94, 245) if is_ok else (255, 255, 255, 248)
            txt_c = (255, 255, 255, 255) if is_ok else (15, 23, 42, 255)
            sub_c = (240, 253, 244, 255) if is_ok else (71, 85, 105, 255)
            _draw_card(draw, (pad, y, pad + inner_w, y + step_h), fill=fill, radius=12, border=3)
            draw.text((pad + 20, y + 14), str(st.get("label", "")), fill=txt_c, font=f_title)
            draw.text((pad + 20, y + int(56 * scale)), str(st.get("detail", "")), fill=sub_c, font=f_small)
            if idx < len(steps[:3]) - 1 and local_t >= (idx + 1) * 0.45:
                cx = pad + inner_w // 2
                draw.line((cx, y + step_h + 4, cx, y + step_h + gap - 6), fill=(59, 130, 246, 255), width=4)
                draw.polygon([(cx - 8, y + step_h + gap - 12), (cx + 8, y + step_h + gap - 12), (cx, y + step_h + gap - 2)],
                             fill=(59, 130, 246, 255))
            y += step_h + gap

    elif tpl == "pain_cross":
        y0 = pad + y_shift
        card_h = int(130 * scale)
        _draw_card(draw, (pad, y0, pad + inner_w, y0 + card_h), outline=(220, 38, 38, 255), radius=12, border=3)
        draw.text((pad + 20, y0 + 20), str(data.get("headline", "只做这一步就停？")), fill=(185, 28, 28, 255), font=f_title)
        draw.text((pad + 20, y0 + int(68 * scale)), str(data.get("subtext", "太浪费流量了！")), fill=(51, 65, 85, 255), font=f_body)
        # Bold red X on right side
        rx, ry, rr = pad + inner_w - int(54 * scale), y0 + card_h // 2, int(22 * scale)
        draw.line((rx - rr, ry - rr, rx + rr, ry + rr), fill=(220, 38, 38, 255), width=6)
        draw.line((rx - rr, ry + rr, rx + rr, ry - rr), fill=(220, 38, 38, 255), width=6)
        # Dark pill tags below
        tags = data.get("tags", [])
        ty = y0 + card_h + int(22 * scale)
        tx = pad
        for idx, tag in enumerate(tags[:4]):
            if local_t < 0.35 + idx * 0.25:
                continue
            tw = int(max(120, len(str(tag)) * 24 + 36) * scale)
            th = int(48 * scale)
            if tx + tw > pad + inner_w:
                tx = pad
                ty += th + 12
            _draw_card(draw, (tx, ty, tx + tw, ty + th), fill=(15, 23, 42, 245), outline=(56, 189, 248, 255), radius=10, border=2)
            draw.text((tx + 16, ty + 10), str(tag), fill=(255, 255, 255, 255), font=f_small)
            tx += tw + 14

    elif tpl == "action_progress":
        y0 = pad + y_shift
        card_h = int(260 * scale)
        _draw_card(draw, (pad, y0, pad + inner_w, y0 + card_h), outline=(37, 99, 235, 255), radius=14, border=3)
        draw.text((pad + 20, y0 + 16), str(data.get("title", "一键同步工具")), fill=(37, 99, 235, 255), font=f_title)
        # Green CTA button
        bx0, by0, bx1, by1 = pad + 24, y0 + int(72 * scale), pad + inner_w - 24, y0 + int(140 * scale)
        draw.rounded_rectangle((bx0, by0, bx1, by1), radius=10, fill=(34, 197, 94, 255))
        draw.text((bx0 + 22, by0 + int(18 * scale)), str(data.get("button_text", "✓ 一键同步完成")), fill=(255, 255, 255, 255), font=f_body)
        # Animated progress bar
        py0, py1 = by1 + 22, by1 + 22 + int(22 * scale)
        prog = ease_out_cubic(min(1.0, max(0.0, (local_t - 0.35) / 1.0)))
        draw.rounded_rectangle((bx0, py0, bx1, py1), radius=8, fill=(226, 232, 240, 255))
        fill_w = max(12, int((bx1 - bx0) * prog))
        draw.rounded_rectangle((bx0, py0, bx0 + fill_w, py1), radius=8, fill=(34, 197, 94, 255))
        draw.text((bx0, py1 + 10), str(data.get("progress_label", "授权同步中...")), fill=(51, 65, 85, 255), font=f_small)
        # Moving cursor clicking the button
        cp = ease_out_cubic(min(1.0, max(0.0, local_t / 0.55)))
        cx = int(bx1 - (bx1 - (bx0 + bx1) * 0.5) * cp)
        cy = int(by1 + 40 - 60 * cp)
        draw.polygon([(cx, cy), (cx, cy + 26), (cx + 18, cy + 18)], fill=(255, 255, 255, 255), outline=(15, 23, 42, 255))
        # Bottom gold callout banner
        if data.get("footer_callout") and local_t >= 0.75:
            fy0 = y0 + card_h + 18
            fh = int(52 * scale)
            _draw_card(draw, (pad, fy0, pad + inner_w, fy0 + fh), fill=(250, 204, 21, 250), outline=(15, 23, 42, 255), radius=10, border=3)
            draw.text((pad + 20, fy0 + 12), str(data["footer_callout"]), fill=(15, 23, 42, 255), font=f_body)

    elif tpl == "checklist":
        items = data.get("items", ["要点一", "要点二", "要点三"])
        card_h = min(box_h - 2 * pad, int((90 + len(items[:5]) * 52) * scale))
        y0 = pad + y_shift
        _draw_card(draw, (pad, y0, pad + inner_w, y0 + card_h), radius=14, border=3)
        draw.text((pad + 20, y0 + 16), str(data.get("title", "核心要点")), fill=(15, 23, 42, 255), font=f_title)
        iy = y0 + int(68 * scale)
        for idx, item in enumerate(items[:5]):
            text = item["text"] if isinstance(item, dict) else str(item)
            trigger = float(item.get("at", idx * 0.45)) if isinstance(item, dict) else idx * 0.45
            if local_t >= trigger:
                draw.rounded_rectangle((pad + 20, iy + 2, pad + 48, iy + 30), radius=6, fill=(34, 197, 94, 255))
                draw.text((pad + 26, iy + 2), "✓", fill=(255, 255, 255, 255), font=f_small)
                draw.text((pad + 60, iy + 2), text, fill=(30, 41, 59, 255), font=f_body)
            iy += int(50 * scale)

    else:  # callout_badge
        y0 = pad + y_shift
        card_h = int(200 * scale)
        _draw_card(draw, (pad, y0, pad + inner_w, y0 + card_h), radius=16, border=3)
        draw.rounded_rectangle((pad, y0, pad + inner_w, y0 + 14), radius=6, fill=(250, 204, 21, 255))
        if data.get("kicker"):
            draw.text((pad + 22, y0 + 26), str(data["kicker"]), fill=(37, 99, 235, 255), font=f_small)
        draw.text((pad + 22, y0 + int(64 * scale)), str(data.get("big_text", "核心重点")), fill=(15, 23, 42, 255), font=f_big)
        if data.get("caption"):
            draw.text((pad + 22, y0 + int(138 * scale)), str(data["caption"]), fill=(71, 85, 105, 255), font=f_small)

    if alpha_scale < 0.99:
        r, g, b, a = img.split()
        a = a.point(lambda p: int(p * alpha_scale))
        img = Image.merge("RGBA", (r, g, b, a))
    return img


def render_overlay_pillow(overlay: dict, canvas: dict, out_dir: Path, font_path: str | None) -> dict:
    width, height, fps = int(canvas["width"]), int(canvas["height"]), int(canvas.get("fps", 30))
    start, end = float(overlay["start"]), float(overlay["end"])
    duration = max(0.5, end - start)
    x, y, bw, bh = compute_slot_box(width, height, overlay.get("slot", "left"))
    oid = overlay["id"]
    out_mov = out_dir / f"{oid}.mov"

    n_frames = max(1, int(round(duration * fps)))
    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        for f_idx in range(n_frames):
            img = render_overlay_frame_pillow(overlay, bw, bh, f_idx / fps, duration, font_path)
            img.save(tmp_path / f"f_{f_idx:05d}.png")
        subprocess.run(
            [
                "ffmpeg", "-v", "error", "-y",
                "-framerate", str(fps),
                "-i", str(tmp_path / "f_%05d.png"),
                "-c:v", "png", "-pix_fmt", "rgba",
                str(out_mov),
            ],
            check=True,
        )
    return {"id": oid, "file": str(out_mov), "x": x, "y": y, "width": bw, "height": bh, "start": start, "end": end}


def emit_html_slot(overlay: dict, canvas: dict, out_dir: Path) -> dict:
    width, height, fps = int(canvas["width"]), int(canvas["height"]), int(canvas.get("fps", 30))
    start, end = float(overlay["start"]), float(overlay["end"])
    duration = max(0.5, end - start)
    x, y, bw, bh = compute_slot_box(width, height, overlay.get("slot", "left"))
    oid = overlay["id"]
    slot_dir = out_dir / f"slot_{oid}"
    slot_dir.mkdir(parents=True, exist_ok=True)
    data = overlay.get("data", {})
    title = str(data.get("title") or data.get("headline") or data.get("kicker") or "CutDirector")
    body = str(data.get("url") or data.get("big_text") or data.get("subtext") or "")

    html = f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><style>
html,body{{margin:0;padding:0;background:transparent;width:{bw}px;height:{bh}px;overflow:hidden;font-family:"Microsoft YaHei","PingFang SC","Noto Sans SC",sans-serif;}}
.card{{margin:16px;padding:20px 24px;background:rgba(255,255,255,0.97);border:3px solid #1c2430;border-radius:14px;box-shadow:6px 8px 0 rgba(15,23,42,0.22);animation:pop .28s cubic-bezier(.22,1,.36,1) both;}}
.title{{font-size:26px;font-weight:800;color:#2563eb;margin-bottom:10px;}}
.body{{font-size:22px;color:#0f172a;line-height:1.4;}}
@keyframes pop{{from{{opacity:0;transform:translateY(24px);}}to{{opacity:1;transform:translateY(0);}}}}
</style></head><body><div class="card"><div class="title">{title}</div><div class="body">{body}</div></div></body></html>
"""
    (slot_dir / "index.html").write_text(html, encoding="utf-8")
    (slot_dir / "hyperframes.json").write_text(
        json.dumps({"width": bw, "height": bh, "fps": fps, "duration": round(duration, 3)}, indent=2),
        encoding="utf-8",
    )
    return {"id": oid, "slot_dir": str(slot_dir), "x": x, "y": y, "width": bw, "height": bh, "start": start, "end": end}


def build_all(plan_path: Path, out_dir: Path, backend: str = "auto", font_file: str | None = None) -> dict:
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    canvas = plan.get("canvas", {"width": 1920, "height": 1080, "fps": 30})
    out_dir.mkdir(parents=True, exist_ok=True)
    resolved_font = find_font_file(font_file)

    if backend == "auto":
        try:
            import PIL  # noqa: F401
            backend = "pillow"
        except ImportError:
            backend = "html"

    rendered = []
    sfx_events = []
    want_sfx = bool(plan.get("sfx", False))
    if want_sfx:
        for kind in ("pop", "click", "ding"):
            synthesize_sfx(kind, out_dir / f"sfx_{kind}.wav")

    for ov in plan.get("overlays", []):
        if backend == "pillow":
            item = render_overlay_pillow(ov, canvas, out_dir, resolved_font)
        else:
            item = emit_html_slot(ov, canvas, out_dir)
        rendered.append(item)
        if want_sfx:
            tpl = ov.get("template", "callout_badge")
            sfx_events.append({"file": str(out_dir / "sfx_pop.wav"), "at": float(ov["start"])})
            if tpl == "action_progress":
                sfx_events.append({"file": str(out_dir / "sfx_click.wav"), "at": round(float(ov["start"]) + 0.55, 3)})
            elif tpl in ("flow_steps", "checklist"):
                sfx_events.append({"file": str(out_dir / "sfx_ding.wav"), "at": round(float(ov["start"]) + 0.85, 3)})

    manifest = {"version": 1, "backend": backend, "canvas": canvas, "overlays": rendered, "sfx": sfx_events}
    manifest_path = out_dir / "motion_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="CutDirector 炫酷白板与 MG 动效生成器")
    p.add_argument("plan", help="motion_plan.json 路径")
    p.add_argument("-o", "--out-dir", help="输出目录（默认同级 motion_assets）")
    p.add_argument("--backend", default="auto", choices=["auto", "pillow", "html"])
    p.add_argument("--font-file", help="显式指定字体文件路径（.ttc/.ttf/.otf）")
    args = p.parse_args(argv)

    plan_path = Path(args.plan)
    out_dir = Path(args.out_dir) if args.out_dir else plan_path.parent / "motion_assets"
    manifest = build_all(plan_path, out_dir, args.backend, args.font_file)
    print(f"built {len(manifest['overlays'])} whiteboard overlays ({manifest['backend']}) -> {out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
