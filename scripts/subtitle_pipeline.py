#!/usr/bin/env python3
"""CutDirector Subtitle Pipeline.

1. Linearly maps transcript.json word timestamps to output-timeline via edl.json.
2. Re-aligns word timestamps onto proofread screen text (fixes karaoke crash after typo/number edits).
3. Generates responsive ASS subtitles for both 16:9 landscape and 9:16 portrait videos
   using short_side = min(width, height) sizing and orientation-aware safe zones.
4. Counts highlight magnification (hl_scale) in overlong-line width warnings.
5. Provides Windows-safe ffmpeg filter path escaping.
"""
from __future__ import annotations

import argparse
import difflib
import json
import re
import sys
from pathlib import Path


def bgr(hex_rgb: str, alpha: int = 0) -> str:
    """'#FFD400' -> '&H0000D4FF'-style ASS colour (alpha 0 = opaque)."""
    h = hex_rgb.lstrip("#")
    return "&H%02X%s%s%s" % (alpha, h[4:6], h[2:4], h[0:2])


def escape_ffmpeg_filter_path(path: str | Path) -> str:
    """Escape file path for ffmpeg filter args (especially Windows drive colons & backslashes)."""
    s = str(Path(path).resolve()).replace("\\", "/")
    s = s.replace(":", r"\:")
    s = s.replace("'", r"\'")
    return s


# Sizes are fractions of short_side = min(width, height) so both 1080x1920 and 1920x1080/2560x1440 scale cleanly.
STYLES = {
    "standard": dict(
        desc="普通字幕：白字黑边淡阴影（默认，百搭白板动效）",
        size=0.055, bold=1, outline=0.05, shadow=0.03,
        text="#FFFFFF", edge="#141414", soft=False, box=False, anim=False, hl=None,
    ),
    "highlight": dict(
        desc="重点高亮：粗白字 + 柔和阴影，每屏最多一个黄色关键词，0.12 秒淡入上浮",
        size=0.064, bold=1, outline=0.06, shadow=0,
        text="#FFFFFF", edge="#101010", soft=True, box=False, anim=True,
        hl="#FFD400", hl_scale=115,
    ),
    "box": dict(
        desc="半透明底条：背景花、描边压不住时用",
        size=0.055, bold=1, outline=0.18, shadow=0,
        text="#FFFFFF", edge="#000000", edge_alpha=0x60, soft=False, box=True, anim=False, hl=None,
    ),
    "variety": dict(
        desc="综艺大字：大字、深蓝粗描边，关键词放大弹出",
        size=0.070, bold=1, outline=0.10, shadow=0.04,
        text="#FFFFFF", edge="#1D2B64", soft=False, box=False, anim=True,
        hl="#FFE14D", hl_scale=125, pop=True,
    ),
    "minimal": dict(
        desc="极简：较细字重、无描边、只有柔和阴影，适合干净背景",
        size=0.048, bold=0, outline=0, shadow=0,
        text="#FFFFFF", edge="#000000", soft=True, box=False, anim=True, hl=None,
    ),
    "karaoke": dict(
        desc="卡拉OK：说到哪个字哪个字变色（支持校对后自动词级重对齐）",
        size=0.058, bold=1, outline=0.06, shadow=0.03,
        text="#FFD400", edge="#101010", before="#FFFFFF", soft=False, box=False, anim=False, hl=None,
        karaoke=True,
    ),
}


def map_words_to_output(transcript_words: list[dict], keep_segments: list[dict]) -> list[dict]:
    """Map source word timestamps to output timeline via edl.json keep_segments."""
    mapped: list[dict] = []
    for w in transcript_words:
        ws = float(w["start"])
        we = float(w["end"])
        mid = (ws + we) / 2.0
        for seg in keep_segments:
            ss = float(seg["source_start"])
            se = float(seg["source_end"])
            if ss <= mid <= se:
                os_ = float(seg["output_start"])
                oe_ = float(seg["output_end"])
                ns = max(os_, min(oe_, ws - ss + os_))
                ne = max(ns + 0.01, min(oe_, we - ss + os_))
                mapped.append({
                    "id": w.get("id", len(mapped)),
                    "word": w["word"],
                    "start": round(ns, 3),
                    "end": round(ne, 3),
                    "segment_id": seg.get("id", ""),
                })
                break
    return mapped


def align_words_to_proofread_text(
    raw_words: list[tuple[str, float, float]],
    proofread_text: str,
    screen_start: float,
    screen_end: float,
) -> list[list]:
    """Re-align original word timestamps onto proofread text (handles typos, number conversion, filler removal).

    Returns list of [char_or_token, start_sec, end_sec] whose concatenation equals proofread_text exactly.
    """
    if not proofread_text:
        return []
    # Expand raw words to per-character timing
    raw_chars: list[tuple[str, float, float]] = []
    for w, ws, we in raw_words:
        if not w:
            continue
        dur = max(0.01, we - ws) / len(w)
        for i, ch in enumerate(w):
            raw_chars.append((ch, ws + i * dur, ws + (i + 1) * dur))

    if not raw_chars:
        dur = max(0.05, screen_end - screen_start) / len(proofread_text)
        return [[ch, round(screen_start + i * dur, 3), round(screen_start + (i + 1) * dur, 3)]
                for i, ch in enumerate(proofread_text)]

    raw_str = "".join(c for c, _, _ in raw_chars)
    sm = difflib.SequenceMatcher(None, raw_str, proofread_text)
    out: list[list] = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(j2 - j1):
                _, cs, ce = raw_chars[i1 + k]
                out.append([proofread_text[j1 + k], round(cs, 3), round(ce, 3)])
        elif tag in ("replace", "insert"):
            chunk = proofread_text[j1:j2]
            if not chunk:
                continue
            if i2 > i1:
                t_start = raw_chars[i1][1]
                t_end = raw_chars[i2 - 1][2]
            else:
                t_start = raw_chars[min(i1, len(raw_chars) - 1)][1] if i1 < len(raw_chars) else raw_chars[-1][2]
                t_end = min(screen_end, t_start + max(0.04 * len(chunk), 0.08))
            span = max(0.02 * len(chunk), t_end - t_start)
            step = span / len(chunk)
            for k, ch in enumerate(chunk):
                out.append([ch, round(t_start + k * step, 3), round(t_start + (k + 1) * step, 3)])
        # tag == "delete": dropped filler/removed char, skip
    return out


def parse_srt(text: str) -> list[tuple[float, float, str]]:
    out: list[tuple[float, float, str]] = []
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        lines = block.split("\n")
        m = next(
            (re.match(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)", l) for l in lines if "-->" in l),
            None,
        )
        if not m:
            continue
        g = [int(x) for x in m.groups()]
        s = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0
        e = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000.0
        idx = next(i for i, l in enumerate(lines) if "-->" in l)
        body = " ".join(l for l in lines[idx + 1 :] if l.strip())
        out.append((round(s, 3), round(e, 3), body))
    return out


def format_srt_ts(t: float) -> str:
    ms = int(round(max(0.0, t) * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def write_srt(screens: list[tuple[float, float, str]], out_path: Path) -> None:
    blocks = []
    for idx, (s, e, text) in enumerate(screens, 1):
        blocks.append(f"{idx}\n{format_srt_ts(s)} --> {format_srt_ts(e)}\n{text}")
    out_path.write_text("\n\n".join(blocks) + "\n", encoding="utf-8")


def ts_ass(t: float) -> str:
    cs = int(round(max(0.0, t) * 100))
    return "%d:%02d:%02d.%02d" % (cs // 360000, cs // 6000 % 60, cs // 100 % 60, cs % 100)


def est_width(text: str, fs: float, highlight_sub: str | None = None, hl_scale: float = 100.0) -> float:
    """Unified width rule (matches references/subtitle-rules.md):
    CJK = 1.0, ASCII = 0.55, space = 0.35, multiplied by fs * 0.72.
    Accounts for highlight magnification when highlight_sub is present.
    """
    def _units(s: str) -> float:
        return sum(0.35 if c == " " else 0.55 if ord(c) < 128 else 1.0 for c in s)

    if highlight_sub and highlight_sub in text and hl_scale > 100:
        a, b = text.split(highlight_sub, 1)
        u = _units(a) + _units(highlight_sub) * (hl_scale / 100.0) + _units(b)
    else:
        u = _units(text)
    return u * fs * 0.72


def esc_ass(t: str) -> str:
    return t.replace("{", "｛").replace("}", "｝").replace("\\", "＼")


def default_bottom_for_size(width: int, height: int) -> float:
    return 0.92 if width >= height else 0.78


def max_bottom_for_size(width: int, height: int) -> float:
    return 0.96 if width >= height else 0.82


def build(
    screens: list[tuple[float, float, str]],
    style: str = "standard",
    width: int = 1080,
    height: int = 1920,
    font: str = "Noto Sans SC",
    bottom: float | None = None,
    highlights: dict | None = None,
    words: list | None = None,
    auto_align_karaoke: bool = True,
) -> tuple[str, list[str], int]:
    st = STYLES[style]
    is_landscape = width >= height
    short_side = min(width, height)
    size_ratio = st["size"] * (0.94 if is_landscape else 1.0)
    fs = round(short_side * size_ratio)
    ol = round(fs * st["outline"], 1)
    sh = round(fs * st["shadow"], 1)

    if bottom is None:
        bottom = default_bottom_for_size(width, height)
    max_b = max_bottom_for_size(width, height)
    if bottom > max_b:
        raise ValueError(f"--bottom ({bottom}) 超过当前画幅安全上限 {max_b}")

    marginv = round(height * (1.0 - bottom))
    y, x = height - marginv, width // 2
    side = round(width * (0.06 if is_landscape else 0.05))
    highlights = {int(k): v for k, v in (highlights or {}).items()}

    if st.get("karaoke") and not words:
        raise SystemExit("karaoke 需要 --words（逐字时间），没有就换别的样式，不要平均分配假装逐字")

    edge_a = st.get("edge_alpha", 0)
    styles = [
        "Style: Main,%s,%d,%s,%s,%s,%s,%d,0,0,0,100,100,%d,0,%d,%s,%s,2,%d,%d,%d,1"
        % (
            font, fs, bgr(st["text"]), bgr(st.get("before", st["text"])),
            bgr(st["edge"], edge_a), bgr("#000000", 0x80),
            -1 if st["bold"] else 0, round(fs * 0.02),
            3 if st["box"] else 1, ol, sh, side, side, marginv,
        )
    ]
    if st["soft"]:
        styles.append(
            "Style: Soft,%s,%d,%s,%s,%s,&H00000000,%d,0,0,0,100,100,%d,0,1,%s,0,2,%d,%d,%d,1"
            % (
                font, fs, bgr("#000000", 0x70), bgr("#000000", 0x70), bgr("#000000", 0x70),
                -1 if st["bold"] else 0, round(fs * 0.02),
                max(ol, round(fs * 0.1, 1)), side, side, marginv,
            )
        )

    events, warnings, used = [], [], 0
    for i, (s, e, text) in enumerate(screens, 1):
        hl_w = highlights.get(i) if st["hl"] else None
        hl_scale = st.get("hl_scale", 100) if (hl_w and hl_w in text) else 100
        if est_width(text, fs, hl_w, hl_scale) > width - 2 * side:
            warnings.append("第 %d 屏可能超宽：%s（按 subtitle-rules.md 拆屏，不要缩字号）" % (i, text))

        if st["anim"]:
            rise = round(fs * 0.14)
            tag = r"\move(%d,%d,%d,%d,0,120)\fad(120,0)" % (x, y + rise, x, y)
            soft_tag = r"\move(%d,%d,%d,%d,0,120)\fad(120,0)" % (x, y + rise + round(fs * 0.07), x, y + round(fs * 0.07))
        else:
            tag = r"\pos(%d,%d)" % (x, y)
            soft_tag = r"\pos(%d,%d)" % (x, y + round(fs * 0.07))

        if st.get("karaoke"):
            screen_words = words[i - 1] if i <= len(words) else []
            joined = "".join(w for w, _, _ in screen_words)
            if joined != text:
                sim = difflib.SequenceMatcher(None, joined, text).ratio() if joined else 0.0
                if auto_align_karaoke and screen_words and sim >= 0.55:
                    screen_words = align_words_to_proofread_text(
                        [(str(w), float(ws), float(we)) for w, ws, we in screen_words], text, s, e
                    )
                    warnings.append("第 %d 屏校对文字与原转写有差异，已自动重对齐逐字时间" % i)
                else:
                    raise SystemExit("第 %d 屏的逐字时间和 SRT 文字对不上，先改 --words 再做卡拉OK" % i)
            body, cursor = "", s
            for w, ws, we in screen_words:
                gap = round((float(ws) - cursor) * 100)
                if gap > 0:
                    body += r"{\k%d}" % gap
                body += r"{\kf%d}%s" % (max(1, round((float(we) - float(ws)) * 100)), esc_ass(str(w)))
                cursor = max(cursor, float(we))
            plain = esc_ass(text)
        else:
            if hl_w and hl_w in text:
                a, b = text.split(hl_w, 1)
                sc = st["hl_scale"]
                pop = r"\t(0,150,\fscx%d\fscy%d)" % (sc, sc) if st.get("pop") else ""
                start = sc + 15 if st.get("pop") else sc
                body = (
                    esc_ass(a)
                    + r"{\c%s\fscx%d\fscy%d%s}" % (bgr(st["hl"]), start, start, pop)
                    + esc_ass(hl_w)
                    + r"{\c%s\fscx100\fscy100}" % bgr(st["text"])
                    + esc_ass(b)
                )
                plain = esc_ass(a) + r"{\fscx%d\fscy%d}" % (sc, sc) + esc_ass(hl_w) + r"{\fscx100\fscy100}" + esc_ass(b)
                used += 1
            else:
                if hl_w:
                    warnings.append("第 %d 屏没有找到高亮词“%s”，已跳过" % (i, hl_w))
                body = plain = esc_ass(text)

        if st["soft"]:
            events.append("Dialogue: 0,%s,%s,Soft,,0,0,0,,{\\an2\\blur%d%s}%s" % (ts_ass(s), ts_ass(e), max(4, fs // 12), soft_tag, plain))
        events.append("Dialogue: 1,%s,%s,Main,,0,0,0,,{\\an2\\blur0.6%s}%s" % (ts_ass(s), ts_ass(e), tag, body))

    head = (
        "[Script Info]\nScriptType: v4.00+\nPlayResX: %d\nPlayResY: %d\nWrapStyle: 2\nScaledBorderAndShadow: yes\n"
        "YCbCr Matrix: TV.709\n\n[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, "
        "OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, "
        "Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding\n%s\n\n[Events]\nFormat: Layer, Start, End, "
        "Style, Name, MarginL, MarginR, MarginV, Effect, Text\n"
    ) % (width, height, "\n".join(styles))
    return head + "\n".join(events) + "\n", warnings, used


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="CutDirector 字幕时间映射、重对齐与 ASS 渲染")
    p.add_argument("--list", action="store_true", help="列出 6 种内置样式")
    sub = p.add_subparsers(dest="cmd")

    pm = sub.add_parser("map-time", help="把 transcript.json 经 edl.json 映射到成片时间")
    pm.add_argument("transcript")
    pm.add_argument("edl")
    pm.add_argument("-o", "--out", required=True)

    pr = sub.add_parser("render-ass", help="SRT 或 subtitles.json 转 ASS")
    pr.add_argument("input", help="master.srt 或 subtitles.json")
    pr.add_argument("-o", "--out", required=True)
    pr.add_argument("--srt-out", help="当输入为 subtitles.json 时同步导出 master.srt")
    pr.add_argument("--style", default="standard", choices=sorted(STYLES))
    pr.add_argument("--size", default="1920x1080")
    pr.add_argument("--font", default="Microsoft YaHei")
    pr.add_argument("--bottom", type=float, default=None)
    pr.add_argument("--highlights")
    pr.add_argument("--words")

    args = p.parse_args(argv)
    if args.list:
        for k, v in STYLES.items():
            print("%-10s %s" % (k, v["desc"]))
        return 0

    if args.cmd == "map-time":
        tr = json.loads(Path(args.transcript).read_text(encoding="utf-8"))
        edl = json.loads(Path(args.edl).read_text(encoding="utf-8"))
        mapped = map_words_to_output(tr.get("words", []), edl.get("keep_segments", []))
        Path(args.out).write_text(json.dumps({"words": mapped}, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"mapped {len(mapped)} words -> {args.out}")
        return 0

    if args.cmd == "render-ass":
        inp = Path(args.input)
        highlights = json.loads(Path(args.highlights).read_text(encoding="utf-8")) if args.highlights else {}
        words = json.loads(Path(args.words).read_text(encoding="utf-8")) if args.words else None
        if inp.suffix.lower() == ".json":
            sub_doc = json.loads(inp.read_text(encoding="utf-8"))
            screens = [(float(sc["start"]), float(sc["end"]), str(sc["text"])) for sc in sub_doc.get("screens", [])]
            for sc in sub_doc.get("screens", []):
                if sc.get("highlight"):
                    highlights[str(sc["index"])] = sc["highlight"]
            if args.srt_out:
                write_srt(screens, Path(args.srt_out))
        else:
            screens = parse_srt(inp.read_text(encoding="utf-8-sig"))
        w, h = (int(v) for v in args.size.lower().split("x"))
        ass, warnings, used = build(screens, args.style, w, h, args.font, args.bottom, highlights, words)
        Path(args.out).write_text(ass, encoding="utf-8-sig")
        for msg in warnings:
            print(msg, file=sys.stderr)
        print(f"wrote {args.out} ({args.style}, {w}x{h}, {used} highlighted)")
        return 0

    p.print_help()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
