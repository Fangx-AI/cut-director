#!/usr/bin/env python3
"""Numerical + Contact-Sheet Visual QA for CutDirector.

Replaces "re-transcribe whole video" and "inspect 80 separate images" with:
  1. Duration & A/V stream sync check (ffprobe)
  2. Integrated Loudness & True Peak measurement (ffmpeg ebur128)
  3. Acoustic seam loudness scan at every cut boundary
  4. Single Contact Sheet JPG (qa/contact_sheet.jpg) showing before|after frames at cuts
  5. Single Motion & Subtitle check JPG (qa/motion_sub_check.jpg) showing overlay midpoints + key subtitle frames
  6. Honest 3-tier verdict JSON: numerical PASS/FAIL, visual_frame PENDING_REVIEW, human_listening UNVERIFIED.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analyze_audio import compute_adaptive_threshold, extract_rms_envelope  # noqa: E402


def probe_streams(video_path: Path) -> dict:
    proc = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration:stream=codec_type,duration,width,height",
            "-of", "json", str(video_path),
        ],
        capture_output=True, text=True, encoding="utf-8", check=True,
    )
    raw = json.loads(proc.stdout)
    fmt_dur = float(raw.get("format", {}).get("duration", 0.0))
    v_dur = next((float(s["duration"]) for s in raw.get("streams", []) if s.get("codec_type") == "video" and "duration" in s), fmt_dur)
    a_dur = next((float(s["duration"]) for s in raw.get("streams", []) if s.get("codec_type") == "audio" and "duration" in s), fmt_dur)
    return {
        "duration": round(fmt_dur, 3),
        "video_duration": round(v_dur, 3),
        "audio_duration": round(a_dur, 3),
        "av_sync_diff_sec": round(abs(v_dur - a_dur), 3),
    }


def measure_ebur128(video_path: Path) -> dict:
    proc = subprocess.run(
        ["ffmpeg", "-i", str(video_path), "-af", "ebur128=peak=true", "-f", "null", "-"],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
    )
    txt = proc.stderr or ""
    m_i = re.search(r"Integrated loudness:\s*\n\s*I:\s*(-?[\d.]+)\s*LUFS", txt)
    m_tp = re.search(r"True peak:\s*\n\s*Peak:\s*(-?[\d.]+)\s*dBFS", txt)
    return {
        "loudness_lufs": float(m_i.group(1)) if m_i else None,
        "true_peak_dbtp": float(m_tp.group(1)) if m_tp else None,
    }


def build_contact_sheet(video_path: Path, timestamps: list[float], out_jpg: Path, cols: int = 4, thumb_w: int = 320) -> bool:
    if not timestamps:
        return False
    out_jpg.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        frames: list[Path] = []
        for idx, t in enumerate(timestamps[:16]):
            fp = tmp_dir / f"f_{idx:03d}.jpg"
            subprocess.run(
                [
                    "ffmpeg", "-v", "error", "-y",
                    "-ss", f"{max(0.0, t):.3f}", "-i", str(video_path),
                    "-frames:v", "1", "-vf", f"scale={thumb_w}:-2",
                    str(fp),
                ],
                check=False,
            )
            if fp.exists():
                frames.append(fp)
        if not frames:
            return False
        if len(frames) == 1:
            out_jpg.write_bytes(frames[0].read_bytes())
            return True
        c = min(cols, len(frames))
        r = (len(frames) + c - 1) // c
        cmd = ["ffmpeg", "-v", "error", "-y"]
        for fp in frames:
            cmd.extend(["-i", str(fp)])
        cmd.extend(["-filter_complex", f"concat=n={len(frames)}:v=1:a=0,tile={c}x{r}", "-frames:v", "1", str(out_jpg)])
        subprocess.run(cmd, check=True)
        return out_jpg.exists()


def run_qa(
    render_path: Path,
    edl_path: Path,
    qa_dir: Path,
    motion_manifest_path: Path | None = None,
) -> dict:
    qa_dir.mkdir(parents=True, exist_ok=True)
    edl = json.loads(edl_path.read_text(encoding="utf-8"))
    streams = probe_streams(render_path)
    loud = measure_ebur128(render_path)

    expected_dur = float(edl.get("total_output_duration", 0.0))
    dur_diff = round(abs(streams["duration"] - expected_dur), 3)

    # Scan seam loudness at cut boundaries
    dbs = extract_rms_envelope(render_path)
    acoustics = compute_adaptive_threshold(dbs)
    cut_times = [float(seg["output_start"]) for seg in edl.get("keep_segments", [])[1:]]
    seam_alerts = []
    for t in cut_times:
        idx = max(0, min(len(dbs) - 1, int(round(t / 0.01))))
        if dbs and dbs[idx] > acoustics["silence_threshold_db"] + 6.0:
            seam_alerts.append({"output_time": round(t, 3), "seam_db": dbs[idx], "threshold_db": acoustics["silence_threshold_db"]})

    # Contact sheet: before (-0.05s) and after (+0.05s) each cut boundary
    cut_sample_ts = []
    for t in cut_times[:8]:
        cut_sample_ts.extend([max(0.0, t - 0.05), min(streams["duration"] - 0.05, t + 0.05)])
    if not cut_sample_ts:
        cut_sample_ts = [0.2, max(0.2, streams["duration"] / 2.0), max(0.2, streams["duration"] - 0.2)]
    contact_sheet = qa_dir / "contact_sheet.jpg"
    has_cs = build_contact_sheet(render_path, cut_sample_ts, contact_sheet, cols=4)

    # Motion + subtitle sample sheet
    ms_ts = [0.25, max(0.25, streams["duration"] - 0.25)]
    if motion_manifest_path and motion_manifest_path.exists():
        mm = json.loads(motion_manifest_path.read_text(encoding="utf-8"))
        for ov in mm.get("overlays", [])[:6]:
            mid = (float(ov["start"]) + float(ov["end"])) / 2.0
            ms_ts.append(mid)
    ms_sheet = qa_dir / "motion_sub_check.jpg"
    has_ms = build_contact_sheet(render_path, sorted(set(round(x, 2) for x in ms_ts)), ms_sheet, cols=4)

    issues = []
    if expected_dur > 0 and dur_diff > 0.35:
        issues.append(f"成片时长偏差过大：预期 {expected_dur:.2f}s，实际 {streams['duration']:.2f}s")
    if streams["av_sync_diff_sec"] > 0.12:
        issues.append(f"音视频轨时长差超过阈值：{streams['av_sync_diff_sec']:.3f}s")

    report = {
        "version": 1,
        "render": str(render_path.resolve()),
        "verdict": {
            "numerical": "FAIL" if issues else "PASS",
            "visual_frame": "PENDING_REVIEW" if (has_cs or has_ms) else "UNVERIFIED",
            "human_listening": "UNVERIFIED",
        },
        "issues": issues,
        "duration_expected": round(expected_dur, 3),
        "duration_actual": streams["duration"],
        "duration_diff_sec": dur_diff,
        "av_sync_diff_sec": streams["av_sync_diff_sec"],
        "loudness_lufs": loud["loudness_lufs"],
        "true_peak_dbtp": loud["true_peak_dbtp"],
        "seam_alert_count": len(seam_alerts),
        "seam_alerts": seam_alerts[:10],
        "artifacts": {
            "contact_sheet": str(contact_sheet) if has_cs else None,
            "motion_sub_check": str(ms_sheet) if has_ms else None,
        },
    }
    (qa_dir / "qa_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    return report


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="CutDirector 数值与拼图质检")
    p.add_argument("render", help="成片 mp4 路径")
    p.add_argument("edl", help="edl.json 路径")
    p.add_argument("--qa-dir", help="质检输出目录（默认 edl 同级 qa/）")
    p.add_argument("--motion", help="可选：motion_manifest.json 路径")
    args = p.parse_args(argv)

    edl_path = Path(args.edl)
    qa_dir = Path(args.qa_dir) if args.qa_dir else edl_path.parent / "qa"
    report = run_qa(Path(args.render), edl_path, qa_dir, Path(args.motion) if args.motion else None)
    print(
        f"[QA] numerical={report['verdict']['numerical']} | visual_frame={report['verdict']['visual_frame']} | "
        f"human_listening={report['verdict']['human_listening']} | "
        f"dur={report['duration_actual']}s (diff {report['duration_diff_sec']}s) | "
        f"av_diff={report['av_sync_diff_sec']}s | lufs={report['loudness_lufs']} | seam_alerts={report['seam_alert_count']}"
    )
    return 0 if report["verdict"]["numerical"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
