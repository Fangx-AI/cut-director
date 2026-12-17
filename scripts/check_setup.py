#!/usr/bin/env python3
"""CI and local environment check for Fangxin Cut."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from doctor import main as doctor_main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(doctor_main([]))
