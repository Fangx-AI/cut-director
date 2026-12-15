#!/usr/bin/env python3
"""Acoustic & media analyzer for CutDirector.

1. Probes source video (width, height, orientation, FPS, VFR detection, HDR HLG/PQ detection).
2. Computes 10ms RMS loudness envelope in pure Python (zero numpy dependency).
3. Computes adaptive silence threshold (10th percentile noise floor + 6 dB).
4. Builds or snaps edl.json boundaries to acoustic silence with 4:6 pause rhythm
   and 4-level Chinese connected-speech fallback (+/-60ms lowest energy valley).
"""
from __future__ import annotations

import argparse
import array
import json
import math
import subprocess
import sys
from fractions import Fraction
from pathlib import Path

PACE_PRESETS = {
    "tight": {"max_pause": 0.30, "target_pause": 0.18},
    "natural": {"max_pause": 0.45, "target_pause": 0.28},
    "relaxed": {"max_pause": 0.70, "target_pause": 0.45},
}


def parse_fps(rate_str: str | None) -> float:
    if not rate_str or rate_str == "0/0":
        return 30.0
    try:
        return float(Fraction(rate_str))
    except Exception:
        return 30.0


def probe_media(video_path: Path) -> dict:
    cmd = [
        "ffprobe",
        "-v", "error",
        "-show_entries",
        "format=duration,size,bit_rate:stream=codec_type,codec_name,width,height,r_frame_rate,avg_frame_rate,color_transfer,color_primaries,sample_rate,channels",
        "-of", "json",
        str(video_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", check=True)
    raw = json.loads(proc.stdout)
    vstream = next((s for s in raw.get("streams", []) if s.get("codec_type") == "video"), {})
    astream = next((s for s in raw.get("streams", []) if s.get("codec_type") == "audio"), {})

    width = int(vstream.get("width", 1920))
    height = int(vstream.get("height", 1080))
    r_fps = parse_fps(vstream.get("r_frame_rate"))
    avg_fps = parse_fps(vstream.get("avg_frame_rate"))
    is_vfr = abs(r_fps - avg_fps) > 0.5
    transfer = str(vstream.get("color_transfer", "") or "").lower()
    is_hdr = transfer in {"arib-std-b67", "smpte2084"}
    duration = float(raw.get("format", {}).get("duration", 0.0))

    return {
        "source": str(video_path.resolve()),
        "duration": round(duration, 3),
        "width": width,
        "height": height,
        "orientation": "landscape" if width >= height else "portrait",
        "fps": round(r_fps if r_fps > 1 else avg_fps, 3),
        "avg_fps": round(avg_fps, 3),
        "is_vfr": is_vfr,
        "color_transfer": transfer or "bt709",
        "is_hdr": is_hdr,
        "has_audio": bool(astream),
        "audio_sample_rate": int(astream.get("sample_rate", 48000)) if astream else 0,
        "audio_channels": int(astream.get("channels", 2)) if astream else 0,
    }


def extract_rms_envelope(video_path: Path, frame_ms: int = 10, sample_rate: int = 16000) -> list[float]:
    """Return dBFS list for every `frame_ms` window."""
    cmd = [
        "ffmpeg", "-v", "error", "-i", str(video_path),
        "-vn", "-ac", "1", "-ar", str(sample_rate),
        "-f", "s16le", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, check=True)
    samples = array.array("h")
    samples.frombytes(proc.stdout)
    if sys.byteorder != "little":
        samples.byteswap()
    step = max(1, int(sample_rate * frame_ms / 1000))
    dbs: list[float] = []
    for i in range(0, len(samples), step):
        chunk = samples[i : i + step]
        if not chunk:
            continue
        mean_sq = sum(s * s for s in chunk) / len(chunk)
        rms = math.sqrt(mean_sq) / 32768.0
        db = 20.0 * math.log10(max(rms, 1e-6))
        dbs.append(round(db, 2))
    return dbs


def compute_adaptive_threshold(dbs: list[float]) -> dict:
    if not dbs:
        return {"noise_floor_db": -60.0, "silence_threshold_db": -54.0, "speech_p90_db": -20.0, "snr_db": 40.0, "low_snr": False}
    ordered = sorted(dbs)
    n = len(ordered)
    p10 = ordered[min(n - 1, int(n * 0.10))]
    p90 = ordered[min(n - 1, int(n * 0.90))]
    threshold = round(p10 + 6.0, 2)
    snr = round(p90 - p10, 2)
    return {
        "noise_floor_db": round(p10, 2),
        "silence_threshold_db": threshold,
        "speech_p90_db": round(p90, 2),
        "snr_db": snr,
        "low_snr": snr < 8.0,
    }


def detect_silences(dbs: list[float], threshold_db: float, min_dur: float = 0.20, frame_ms: int = 10) -> list[dict]:
    silences: list[dict] = []
    step_s = frame_ms / 1000.0
    in_sil = False
    start_idx = 0
    for idx, db in enumerate(dbs):
        is_sil = db <= threshold_db
        if is_sil and not in_sil:
            in_sil = True
            start_idx = idx
        elif not is_sil and in_sil:
            dur = (idx - start_idx) * step_s
            if dur >= min_dur:
                silences.append({"start": round(start_idx * step_s, 3), "end": round(idx * step_s, 3), "duration": round(dur, 3)})
            in_sil = False
    if in_sil:
        dur = (len(dbs) - start_idx) * step_s
        if dur >= min_dur:
            silences.append({"start": round(start_idx * step_s, 3), "end": round(len(dbs) * step_s, 3), "duration": round(dur, 3)})
    return silences


def snap_boundary(
    t: float,
    dbs: list[float],
    threshold_db: float,
    direction: str,
    max_expand: float = 0.25,
    valley_window: float = 0.06,
    frame_ms: int = 10,
) -> tuple[float, str]:
    """Snap a cut point to acoustic silence; fallback to lowest-energy valley within +/-60ms.

    direction: 'left' (expanding segment start earlier) or 'right' (expanding segment end later).
    Returns (snapped_time, risk_level) where risk_level in {'low', 'high'}.
    """
    if not dbs:
        return round(t, 3), "low"
    step_s = frame_ms / 1000.0
    idx = max(0, min(len(dbs) - 1, int(round(t / step_s))))
    if dbs[idx] <= threshold_db:
        return round(idx * step_s, 3), "low"

    # Try expanding outward into silence up to max_expand
    max_steps = int(round(max_expand / step_s))
    delta = -1 if direction == "left" else 1
    for k in range(1, max_steps + 1):
        cand = idx + delta * k
        if 0 <= cand < len(dbs) and dbs[cand] <= threshold_db:
            return round(cand * step_s, 3), "low"

    # Fallback: lowest energy valley within +/- valley_window
    v_steps = int(round(valley_window / step_s))
    lo = max(0, idx - v_steps)
    hi = min(len(dbs) - 1, idx + v_steps)
    best = min(range(lo, hi + 1), key=lambda i: dbs[i])
    return round(best * step_s, 3), "high"


def build_pause_trimmed_segments(duration: float, silences: list[dict], pace: str = "natural") -> list[dict]:
    """Shorten long silences using 4:6 split (60% tail after previous sentence, 40% lead before next)."""
    preset = PACE_PRESETS[pace]
    max_p = preset["max_pause"]
    target_p = preset["target_pause"]
    tail_keep = round(target_p * 0.6, 3)
    lead_keep = round(target_p * 0.4, 3)

    cuts: list[tuple[float, float]] = []
    for s in silences:
        if s["start"] <= 0.05:
            # Trim leading silence, keep 0.12s breath
            cut_end = max(0.0, s["end"] - 0.12)
            if cut_end > 0.05:
                cuts.append((0.0, round(cut_end, 3)))
        elif s["end"] >= duration - 0.05:
            # Trim trailing silence, keep 0.15s tail
            cut_start = min(duration, s["start"] + 0.15)
            if duration - cut_start > 0.05:
                cuts.append((round(cut_start, 3), round(duration, 3)))
        elif s["duration"] > max_p:
            c_start = round(s["start"] + tail_keep, 3)
            c_end = round(s["end"] - lead_keep, 3)
            if c_end - c_start > 0.05:
                cuts.append((c_start, c_end))

    keeps: list[dict] = []
    cursor = 0.0
    out_cursor = 0.0
    for c_start, c_end in sorted(cuts):
        if c_start > cursor + 0.02:
            dur = round(c_start - cursor, 3)
            keeps.append({
                "id": f"seg_{len(keeps) + 1:02d}",
                "source_start": round(cursor, 3),
                "source_end": round(c_start, 3),
                "output_start": round(out_cursor, 3),
                "output_end": round(out_cursor + dur, 3),
                "seam_risk": "low",
            })
            out_cursor = round(out_cursor + dur, 3)
        cursor = max(cursor, c_end)
    if duration > cursor + 0.02:
        dur = round(duration - cursor, 3)
        keeps.append({
            "id": f"seg_{len(keeps) + 1:02d}",
            "source_start": round(cursor, 3),
            "source_end": round(duration, 3),
            "output_start": round(out_cursor, 3),
            "output_end": round(out_cursor + dur, 3),
            "seam_risk": "low",
        })
    return keeps


def recompute_output_timeline(segments: list[dict]) -> list[dict]:
    out_cursor = 0.0
    cleaned = []
    for idx, seg in enumerate(segments, 1):
        s = round(float(seg["source_start"]), 3)
        e = round(float(seg["source_end"]), 3)
        if e <= s + 0.01:
            continue
        dur = round(e - s, 3)
        item = dict(seg)
        item["id"] = seg.get("id") or f"seg_{idx:02d}"
        item["source_start"] = s
        item["source_end"] = e
        item["output_start"] = round(out_cursor, 3)
        item["output_end"] = round(out_cursor + dur, 3)
        cleaned.append(item)
        out_cursor = round(out_cursor + dur, 3)
    return cleaned


def snap_edl_segments(edl: dict, dbs: list[float], threshold_db: float, low_snr: bool) -> dict:
    high_risk: list[dict] = []
    snapped: list[dict] = []
    raw_segs = edl.get("keep_segments", [])
    for i, seg in enumerate(raw_segs):
        s = float(seg["source_start"])
        e = float(seg["source_end"])
        risk_s = risk_e = "low"
        if not low_snr and dbs:
            s, risk_s = snap_boundary(s, dbs, threshold_db, "left")
            e, risk_e = snap_boundary(e, dbs, threshold_db, "right")
            # Prevent overlapping previous segment
            if snapped and s < snapped[-1]["source_end"]:
                s = snapped[-1]["source_end"]
        item = dict(seg)
        item["source_start"] = s
        item["source_end"] = max(s + 0.02, e)
        item["seam_risk"] = "high" if (risk_s == "high" or risk_e == "high") else "low"
        snapped.append(item)

    snapped = recompute_output_timeline(snapped)
    for seg in snapped:
        if seg.get("seam_risk") == "high":
            high_risk.append({
                "segment_id": seg["id"],
                "output_time": seg["output_start"],
                "reason": "接缝处无完全静音，已在 ±60ms 最低能量谷点下刀，建议复听",
            })

    out = dict(edl)
    out["keep_segments"] = snapped
    out["high_risk_seams"] = high_risk
    out["total_output_duration"] = snapped[-1]["output_end"] if snapped else 0.0
    return out


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="CutDirector 媒体探针与声学静音贴靠")
    p.add_argument("video", help="原视频路径")
    p.add_argument("--work-dir", help="工作目录（默认 <视频目录>/cut_director_work）")
    p.add_argument("--pace", default="natural", choices=sorted(PACE_PRESETS))
    p.add_argument("--draft-edl", help="可选：对 LLM 产出的 edl.json 草案执行声学贴靠")
    args = p.parse_args(argv)

    video = Path(args.video)
    work_dir = Path(args.work_dir) if args.work_dir else video.parent / "cut_director_work"
    work_dir.mkdir(parents=True, exist_ok=True)

    probe = probe_media(video)
    dbs = extract_rms_envelope(video) if probe["has_audio"] else []
    acoustics = compute_adaptive_threshold(dbs)
    silences = detect_silences(dbs, acoustics["silence_threshold_db"])
    probe["acoustics"] = acoustics
    probe["silence_count"] = len(silences)

    (work_dir / "probe.json").write_text(json.dumps(probe, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.draft_edl:
        draft = json.loads(Path(args.draft_edl).read_text(encoding="utf-8"))
        edl = snap_edl_segments(draft, dbs, acoustics["silence_threshold_db"], acoustics["low_snr"])
    else:
        keeps = build_pause_trimmed_segments(probe["duration"], silences, args.pace)
        edl = {
            "version": 1,
            "source": str(video.resolve()),
            "pace": args.pace,
            "fade_ms": 25,
            "keep_segments": keeps,
            "deletions": [],
            "high_risk_seams": [],
            "total_output_duration": keeps[-1]["output_end"] if keeps else 0.0,
        }

    edl_path = work_dir / "edl.json"
    edl_path.write_text(json.dumps(edl, ensure_ascii=False, indent=2), encoding="utf-8")
    print(
        f"probe: {probe['width']}x{probe['height']} ({probe['orientation']}), "
        f"fps={probe['fps']} vfr={probe['is_vfr']} hdr={probe['is_hdr']} | "
        f"noise={acoustics['noise_floor_db']}dB thr={acoustics['silence_threshold_db']}dB | "
        f"edl: {len(edl['keep_segments'])} segments, {probe['duration']:.2f}s -> {edl['total_output_duration']:.2f}s"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
