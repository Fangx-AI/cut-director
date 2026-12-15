#!/usr/bin/env python3
"""Render deterministic HTML/SVG/CSS vector overlay to transparent RGBA MOV via local Chrome + Playwright."""
from __future__ import annotations

import argparse
import os
import subprocess
import sys
from pathlib import Path
from playwright.sync_api import sync_playwright


def find_chrome() -> str:
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/usr/bin/google-chrome",
        "/usr/bin/chromium",
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    raise SystemExit("未找到本地 Chrome / Edge 浏览器")


def main() -> int:
    p = argparse.ArgumentParser()
    p.add_argument("html", help="HTML overlay path")
    p.add_argument("-o", "--out", required=True, help="Output transparent MOV path")
    p.add_argument("--duration", type=float, required=True)
    p.add_argument("--fps", type=int, default=30)
    p.add_argument("--width", type=int, default=1920)
    p.add_argument("--height", type=int, default=1080)
    p.add_argument("--preview-stills", help="Optional dir to dump 6 keyframe PNGs and exit")
    args = p.parse_args()

    html_uri = Path(args.html).resolve().as_uri()
    chrome = find_chrome()

    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=chrome, headless=True)
        page = browser.new_page(viewport={"width": args.width, "height": args.height})
        page.goto(html_uri, wait_until="load")

        if args.preview_stills:
            out_dir = Path(args.preview_stills)
            out_dir.mkdir(parents=True, exist_ok=True)
            for idx, ts in enumerate([4.8, 8.2, 12.2, 19.2, 22.1, 25.0], 1):
                page.evaluate("t => window.setTime(t)", ts)
                page.screenshot(path=str(out_dir / f"s{idx}.png"), omit_background=True)
            browser.close()
            print(f"wrote 6 preview stills -> {out_dir}")
            return 0

        total_frames = max(1, int(round(args.duration * args.fps)))
        proc = subprocess.Popen(
            [
                "ffmpeg", "-v", "error", "-y",
                "-f", "image2pipe", "-vcodec", "png", "-r", str(args.fps), "-i", "-",
                "-c:v", "png", "-pix_fmt", "rgba",
                str(args.out),
            ],
            stdin=subprocess.PIPE,
        )
        assert proc.stdin is not None
        for f in range(total_frames):
            t = f / args.fps
            page.evaluate("t => window.setTime(t)", t)
            png = page.screenshot(omit_background=True, type="png")
            proc.stdin.write(png)
        proc.stdin.close()
        rc = proc.wait()
        browser.close()
        if rc != 0:
            raise SystemExit(f"ffmpeg exited with {rc}")
    print(f"rendered {total_frames} RGBA frames -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
