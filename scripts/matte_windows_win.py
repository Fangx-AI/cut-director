#!/usr/bin/env python3
"""Windows portrait foreground matte extractor using MediaPipe SelfieSegmenter (only on behind-word windows)."""
from __future__ import annotations

import json
import subprocess
import sys
import urllib.request
from pathlib import Path

import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision as mp_vision

MODEL_URL = "https://storage.googleapis.com/mediapipe-models/image_segmenter/selfie_segmenter/float16/latest/selfie_segmenter.tflite"


def ensure_model(model_path: Path) -> Path:
    if not model_path.exists():
        model_path.parent.mkdir(parents=True, exist_ok=True)
        urllib.request.urlretrieve(MODEL_URL, str(model_path))
    return model_path


def matte_window(base_mp4: Path, start_s: float, end_s: float, out_mov: Path, segmenter, fps: int = 30) -> None:
    cap = cv2.VideoCapture(str(base_mp4))
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    f0 = int(round(start_s * fps))
    nf = max(1, int(round((end_s - start_s) * fps)))
    cap.set(cv2.CAP_PROP_POS_FRAMES, f0)

    proc = subprocess.Popen(
        [
            "ffmpeg", "-v", "error", "-y",
            "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
            "-c:v", "png", "-pix_fmt", "rgba",
            str(out_mov),
        ],
        stdin=subprocess.PIPE,
    )
    assert proc.stdin is not None
    for _ in range(nf):
        ok, frame_bgr = cap.read()
        if not ok:
            break
        rgb = cv2.cvtColor(frame_bgr, cv2.COLOR_BGR2RGB)
        mp_img = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        res = segmenter.segment(mp_img)
        conf = res.confidence_masks[0].numpy_view()
        # Smooth, crisp portrait alpha matte (feathered edge, zero halo)
        mask = np.clip((conf - 0.35) / 0.35, 0.0, 1.0).astype(np.float32)
        mask = cv2.GaussianBlur(mask, (7, 7), 1.6)
        alpha = (mask * 255.0).astype(np.uint8)
        bgra = np.dstack([frame_bgr, alpha])
        proc.stdin.write(bgra.tobytes())
    proc.stdin.close()
    rc = proc.wait()
    cap.release()
    if rc != 0:
        raise RuntimeError(f"ffmpeg failed for {out_mov}")
    print(f"matted {out_mov.name}: {start_s:.2f}-{end_s:.2f}s ({nf} frames)")


def main() -> int:
    base_mp4 = Path(sys.argv[1])
    out_dir = Path(sys.argv[2])
    out_dir.mkdir(parents=True, exist_ok=True)
    windows = json.loads(sys.argv[3])

    model_path = ensure_model(out_dir / "selfie_segmenter.tflite")
    opts = mp_vision.ImageSegmenterOptions(
        base_options=mp_python.BaseOptions(model_asset_buffer=model_path.read_bytes()),
        output_category_mask=False,
        output_confidence_masks=True,
    )
    with mp_vision.ImageSegmenter.create_from_options(opts) as seg:
        for i, (s, e) in enumerate(windows):
            matte_window(base_mp4, float(s), float(e), out_dir / f"person_w{i}.mov", seg, fps=30)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
