#!/usr/bin/env python3
"""Generate a clean, warm, low-profile Lo-Fi / Modern Tech Beat instrumental bed (100 BPM, Cmaj9-Am9-Fmaj9-G6)."""
from __future__ import annotations

import math
import random
import struct
import subprocess
import sys
import wave
from pathlib import Path

SR = 44100


def render_bed(duration: float, out_wav: Path) -> None:
    bpm = 100.0
    beat_s = 60.0 / bpm  # 0.6s per beat
    bar_s = beat_s * 4   # 2.4s per bar
    n = int(duration * SR)
    buf = [0.0] * n

    # Warm Rhodes chord progression: Cmaj9 -> Am9 -> Fmaj9 -> G6
    chords = [
        [130.81, 196.00, 246.94, 293.66, 329.63],  # Cmaj9
        [110.00, 196.00, 246.94, 261.63, 329.63],  # Am9
        [87.31,  174.61, 220.00, 261.63, 329.63],  # Fmaj9
        [98.00,  196.00, 246.94, 293.66, 329.63],  # G6
    ]

    rng = random.Random(42)
    num_bars = int(math.ceil(duration / bar_s))

    # 1. Warm Rhodes pads (gentle attack, harmonic bell decay)
    for b in range(num_bars):
        freqs = chords[b % len(chords)]
        start_i = int(b * bar_s * SR)
        end_i = min(n, int((b + 1) * bar_s * SR))
        for i in range(start_i, end_i):
            t = (i - start_i) / SR
            env = min(1.0, t / 0.045) * math.exp(-t * 0.72)
            val = 0.0
            for k, f in enumerate(freqs):
                # Fundamental + warm 2nd harmonic + gentle Rhodes tine on attack
                tine = math.exp(-t * 9.0) * 0.14 * math.sin(2 * math.pi * f * 3.0 * t)
                val += (math.sin(2 * math.pi * f * t) + 0.18 * math.sin(2 * math.pi * f * 2.0 * t) + tine) * (0.24 if k == 0 else 0.16)
            buf[i] += val * env * 0.42

    # 2. Tight muted Lo-Fi pulse (soft sub-kick on beats 1 & 3, subtle rim/hat ticks)
    total_eighth = int(math.ceil(duration / (beat_s / 2.0)))
    for e in range(total_eighth):
        t0 = e * (beat_s / 2.0)
        start_i = int(t0 * SR)
        step = e % 8
        # Soft sub-kick on step 0, 4, and subtle pickup on 7
        if step in (0, 4):
            k_len = min(n - start_i, int(0.16 * SR))
            for j in range(k_len):
                tj = j / SR
                f_k = 48.0 + 75.0 * math.exp(-tj * 36.0)
                env = math.exp(-tj * 18.0)
                buf[start_i + j] += math.sin(2 * math.pi * f_k * tj) * env * 0.34
        # Soft muted rim on 2 & 6
        if step in (2, 6):
            r_len = min(n - start_i, int(0.055 * SR))
            for j in range(r_len):
                tj = j / SR
                env = math.exp(-tj * 65.0)
                noise = (rng.random() * 2.0 - 1.0) * 0.35 + math.sin(2 * math.pi * 680.0 * tj) * 0.5
                buf[start_i + j] += noise * env * 0.12
        # Airy soft shaker/hat on every eighth
        h_len = min(n - start_i, int(0.03 * SR))
        vel = 0.045 if step % 2 == 0 else 0.025
        for j in range(h_len):
            tj = j / SR
            env = math.exp(-tj * 110.0)
            buf[start_i + j] += (rng.random() * 2.0 - 1.0) * env * vel

    raw_wav = out_wav.with_suffix(".raw.wav")
    frames = bytearray()
    for i, s in enumerate(buf):
        # Gentle fade in (0.4s) & fade out (1.0s)
        t = i / SR
        fade = min(1.0, t / 0.4) * min(1.0, max(0.0, (duration - t) / 1.0))
        v = max(-0.95, min(0.95, s * fade))
        frames.extend(struct.pack("<h", int(v * 32767)))

    with wave.open(str(raw_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(bytes(frames))

    # Warm analog lowpass + subtle stereo space via ffmpeg
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-y", "-i", str(raw_wav),
            "-af", "lowpass=f=2600,aecho=0.8:0.85:38|62:0.22|0.18,pan=stereo|c0=c0|c1=c0",
            "-ar", "48000", str(out_wav),
        ],
        check=True,
    )
    raw_wav.unlink(missing_ok=True)


if __name__ == "__main__":
    out = Path(sys.argv[1])
    dur = float(sys.argv[2]) if len(sys.argv) > 2 else 31.5
    render_bed(dur, out)
    print(f"generated warm Lo-Fi bed -> {out}")
