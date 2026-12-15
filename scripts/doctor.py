#!/usr/bin/env python3
"""Environment doctor for CutDirector.

Checks ffmpeg/ffprobe, Python version, Pillow, local ASR engines, Node/HyperFrames,
and available CJK fonts. Prints structured JSON or human-readable summary.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import shutil
import subprocess
import sys
from pathlib import Path


def _cmd_version(cmd: list[str]) -> str | None:
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=8)
        out = (proc.stdout or proc.stderr or "").strip().splitlines()
        return out[0] if out else ""
    except Exception:
        return None


def _has_module(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def _find_cjk_fonts() -> list[dict[str, str]]:
    sys_name = platform.system()
    candidates: list[tuple[str, list[Path]]] = []
    if sys_name == "Windows":
        fdir = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
        candidates = [
            ("Microsoft YaHei Bold", [fdir / "msyhbd.ttc", fdir / "msyhbd.ttf"]),
            ("Microsoft YaHei", [fdir / "msyh.ttc", fdir / "msyh.ttf"]),
            ("SimHei", [fdir / "simhei.ttf"]),
            ("Noto Sans SC", [fdir / "NotoSansSC-Bold.otf", fdir / "NotoSansSC-Regular.otf"]),
        ]
    elif sys_name == "Darwin":
        candidates = [
            ("PingFang SC", [Path("/System/Library/Fonts/PingFang.ttc")]),
            ("Hiragino Sans GB", [Path("/System/Library/Fonts/Hiragino Sans GB.ttc")]),
            ("Noto Sans SC", [Path("/Library/Fonts/NotoSansSC-Bold.otf"), Path.home() / "Library/Fonts/NotoSansSC-Bold.otf"]),
        ]
    else:
        candidates = [
            ("Noto Sans CJK SC", [
                Path("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"),
                Path("/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc"),
            ]),
            ("WenQuanYi Zen Hei", [Path("/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc")]),
        ]
    found = []
    for family, paths in candidates:
        for p in paths:
            if p.exists():
                found.append({"family": family, "path": str(p)})
                break
    return found


def inspect_environment() -> dict:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    node = shutil.which("node")
    npx = shutil.which("npx")
    whisper_cli = shutil.which("whisper-cli") or shutil.which("whisper")

    asr_engines = {
        "faster_whisper": _has_module("faster_whisper"),
        "funasr_onnx": _has_module("funasr_onnx") or _has_module("funasr"),
        "whisper_cli": bool(whisper_cli),
    }
    has_pillow = _has_module("PIL")
    fonts = _find_cjk_fonts()

    motion_backends = []
    if node and npx:
        motion_backends.append("html")
    if has_pillow:
        motion_backends.append("pillow")
    motion_backends.append("ffmpeg_drawbox")  # always available fallback

    recommendations = []
    if not ffmpeg or not ffprobe:
        recommendations.append("安装 ffmpeg 与 ffprobe 并加入 PATH（必需）")
    if not any(asr_engines.values()):
        recommendations.append("本机未检测到 ASR 引擎，可安装 faster-whisper 或 funasr_onnx，或通过 --engine import 导入外部逐字稿")
    if not has_pillow:
        recommendations.append("建议安装 Pillow（pip install pillow）以启用零浏览器白板动效与拼图质检增强")
    if not fonts:
        recommendations.append("未在默认目录找到中文字体，请通过 --font 或 --font-file 指定中文字体")

    return {
        "os": platform.system(),
        "python": {
            "executable": sys.executable,
            "version": platform.python_version(),
        },
        "tools": {
            "ffmpeg": {"path": ffmpeg, "version": _cmd_version([ffmpeg, "-version"]) if ffmpeg else None},
            "ffprobe": {"path": ffprobe, "version": _cmd_version([ffprobe, "-version"]) if ffprobe else None},
            "node": {"path": node, "version": _cmd_version([node, "--version"]) if node else None},
            "npx": {"path": npx},
            "whisper_cli": {"path": whisper_cli},
        },
        "python_packages": {
            "pillow": has_pillow,
            "faster_whisper": asr_engines["faster_whisper"],
            "funasr": asr_engines["funasr_onnx"],
        },
        "asr_ready": any(asr_engines.values()),
        "motion_backends": motion_backends,
        "recommended_font": fonts[0] if fonts else None,
        "fonts": fonts,
        "ready": bool(ffmpeg and ffprobe),
        "recommendations": recommendations,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="CutDirector 环境自检")
    parser.add_argument("--json", action="store_true", help="输出纯 JSON")
    args = parser.parse_args(argv)
    report = inspect_environment()
    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        status = "READY" if report["ready"] else "BLOCKED"
        print(f"[CutDirector Doctor] Status: {status} ({report['os']}, Python {report['python']['version']})")
        print(f"  ffmpeg : {report['tools']['ffmpeg']['path'] or 'MISSING'}")
        print(f"  ffprobe: {report['tools']['ffprobe']['path'] or 'MISSING'}")
        print(f"  ASR    : {'OK' if report['asr_ready'] else 'NONE (use --engine import or install faster-whisper/funasr)'}")
        print(f"  Motion : {', '.join(report['motion_backends'])}")
        font = report["recommended_font"]
        print(f"  Font   : {font['family'] + ' (' + font['path'] + ')' if font else 'NONE FOUND'}")
        if report["recommendations"]:
            print("  Suggestions:")
            for r in report["recommendations"]:
                print(f"    - {r}")
    return 0 if report["ready"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
