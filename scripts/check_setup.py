#!/usr/bin/env python3
"""Check the bundled local preview's requirements. Never install or upload anything."""
import json
import shutil
import subprocess
import sys
from pathlib import Path


def tool_output(tool, option):
    result = subprocess.run([tool, "-hide_banner", option], check=True,
                            capture_output=True, timeout=15)
    return result.stdout.decode("utf-8", "replace")


def main():
    errors = []
    if sys.version_info < (3, 10):
        errors.append("Python 3.10+ required")
    for name in ("ffmpeg", "ffprobe"):
        if not shutil.which(name):
            errors.append(name + " not found on PATH")
            continue
        try:
            version = tool_output(name, "-version").splitlines()
            if not version:
                errors.append(name + " did not report a version")
                continue
            print(version[0])
            if name == "ffmpeg":
                required = {
                    "-encoders": {"libx264", "aac"},
                    "-filters": set("setpts fps tpad split asetpts aresample aformat asplit "
                                    "trim atrim afade concat scale pad setsar drawbox crop "
                                    "overlay format fade volume sidechaincompress amix alimiter".split()),
                }
                for opt, names in required.items():
                    found = {line.split()[1] for line in tool_output(name, opt).splitlines()
                             if len(line.split()) >= 2}
                    missing = names - found
                    if missing:
                        errors.append("Missing " + opt + " " + ", ".join(sorted(missing)))
        except (OSError, subprocess.SubprocessError) as exc:
            errors.append(name + " check failed: " + str(exc))
    root = Path(__file__).resolve().parents[1] / "examples"
    try:
        from director import compile_plan
        files = set()
        for project in ("director.json", "coast.json"):
            spec = json.loads((root / project).read_text(encoding="utf-8"))
            plan = compile_plan(spec)
            files.update((spec["source"], spec["music"]))
            files.update(e["file"] for e in plan["effects"] if e["kind"] == "insert")
        for filename in sorted(files):
            asset = root / filename
            if not asset.is_file() or not asset.stat().st_size:
                errors.append("Missing or empty demo asset: " + filename)
    except (OSError, ValueError, KeyError, ImportError) as exc:
        errors.append("Example check failed: " + str(exc))
    for message in errors:
        print(message, file=sys.stderr)
    if not errors:
        print("Fangxin Cut Skill: local demo prerequisites found.")
    return int(bool(errors))


if __name__ == "__main__":
    sys.exit(main())
