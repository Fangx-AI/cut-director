#!/usr/bin/env python3
"""Transcribe talking-head video once, cache transcript.json, and emit takes_packed.md.

Supports:
  - --engine import --input <words.json|subtitles.srt>  (normalize external transcript)
  - --engine faster-whisper  (local, auto CPU fallback if CUDA unavailable)
  - --engine whisper-cpp     (local whisper-cli)
  - --engine auto            (detect available local engine)
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path


def file_signature(path: Path) -> str:
    st = path.stat()
    raw = f"{path.resolve()}|{st.st_size}|{int(st.st_mtime)}".encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:16]


def parse_srt_to_words(srt_text: str) -> list[dict]:
    """Fallback importer: splits SRT cue text into evenly spaced pseudo-words (flagged)."""
    words: list[dict] = []
    wid = 0
    for block in re.split(r"\n\s*\n", srt_text.replace("\r", "").strip()):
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
        body = " ".join(l.strip() for l in lines[idx + 1 :] if l.strip())
        tokens = re.findall(r"[A-Za-z0-9_]+|[^\s]", body)
        if not tokens:
            continue
        dur = max(0.02, e - s) / len(tokens)
        for k, tok in enumerate(tokens):
            words.append({
                "id": wid,
                "word": tok,
                "start": round(s + k * dur, 3),
                "end": round(s + (k + 1) * dur, 3),
            })
            wid += 1
    return words


def load_imported_transcript(input_path: Path, source_path: Path) -> dict:
    text = input_path.read_text(encoding="utf-8-sig")
    if input_path.suffix.lower() == ".srt":
        words = parse_srt_to_words(text)
        granularity = "srt_interpolated"
    else:
        data = json.loads(text)
        # Support whisper.cpp -ojf JSON format natively
        if isinstance(data, dict) and isinstance(data.get("transcription"), list):
            words = []
            wid = 0
            for seg in data["transcription"]:
                tokens = seg.get("tokens") or []
                if tokens:
                    for tok in tokens:
                        txt = str(tok.get("text", ""))
                        if not txt.strip() or txt.startswith("[_"):
                            continue
                        off = tok.get("offsets") or {}
                        s = float(off.get("from", 0)) / 1000.0
                        e = float(off.get("to", off.get("from", 0))) / 1000.0
                        if e <= s:
                            e = s + 0.04
                        words.append({"id": wid, "word": txt.strip(), "start": round(s, 3), "end": round(e, 3)})
                        wid += 1
                else:
                    off = seg.get("offsets") or {}
                    s = float(off.get("from", 0)) / 1000.0
                    e = float(off.get("to", 0)) / 1000.0
                    txt = str(seg.get("text", "")).strip()
                    if txt:
                        words.append({"id": wid, "word": txt, "start": round(s, 3), "end": round(e, 3)})
                        wid += 1
            granularity = "whisper_cpp_word"
        else:
            raw_words = data.get("words") if isinstance(data, dict) else data
            if not isinstance(raw_words, list):
                raise SystemExit("导入的 JSON 必须包含 words 数组、whisper.cpp transcription 数组，或本身是词数组")
            words = []
            for idx, item in enumerate(raw_words):
                if isinstance(item, dict):
                    w = str(item.get("word", item.get("text", ""))).strip()
                    s = float(item["start"])
                    e = float(item["end"])
                elif isinstance(item, (list, tuple)) and len(item) >= 3:
                    w, s, e = str(item[0]), float(item[1]), float(item[2])
                else:
                    continue
                if not w:
                    continue
                words.append({"id": idx, "word": w, "start": round(s, 3), "end": round(e, 3)})
            granularity = "word"
    duration = max((w["end"] for w in words), default=0.0)
    return {
        "version": 1,
        "source": str(source_path.resolve()),
        "source_sig": file_signature(source_path) if source_path.exists() else "",
        "engine": f"import:{granularity}",
        "language": "zh",
        "duration": round(duration, 3),
        "words": words,
    }


def transcribe_faster_whisper(source_path: Path, model_name: str, hotwords: str, language: str) -> dict:
    from faster_whisper import WhisperModel  # type: ignore

    # Avoid Windows CUDA/cublas crashes when toolkit isn't installed.
    try:
        model = WhisperModel(model_name, device="cpu", compute_type="int8")
    except Exception:
        model = WhisperModel(model_name, device="cpu")

    segments, info = model.transcribe(
        str(source_path),
        language=language if language != "auto" else None,
        word_timestamps=True,
        initial_prompt=hotwords or None,
        vad_filter=False,
    )
    words = []
    wid = 0
    for seg in segments:
        for w in (seg.words or []):
            token = (w.word or "").strip()
            if not token:
                continue
            words.append({
                "id": wid,
                "word": token,
                "start": round(float(w.start), 3),
                "end": round(float(w.end), 3),
            })
            wid += 1
    return {
        "version": 1,
        "source": str(source_path.resolve()),
        "source_sig": file_signature(source_path),
        "engine": f"faster-whisper:{model_name}",
        "language": getattr(info, "language", language),
        "duration": round(float(getattr(info, "duration", 0.0)), 3),
        "words": words,
    }


def pack_transcript_markdown(transcript: dict, pause_gap: float = 0.45) -> str:
    """Pack word-level transcript into phrase lines breaking on silence >= pause_gap.

    Gives LLM word-boundary precision at ~1/10th the tokens of raw JSON.
    """
    words = transcript.get("words", [])
    source_name = Path(transcript.get("source", "source")).name
    duration = transcript.get("duration", 0.0)
    if not words:
        return f"# Packed Transcript: {source_name}\n\n(no words detected)\n"

    phrases: list[list[dict]] = []
    cur: list[dict] = [words[0]]
    for w in words[1:]:
        gap = w["start"] - cur[-1]["end"]
        if gap >= pause_gap:
            phrases.append(cur)
            cur = [w]
        else:
            cur.append(w)
    phrases.append(cur)

    lines = [
        f"# Packed Transcript: {source_name}",
        f"- Engine: `{transcript.get('engine', 'unknown')}` | Duration: `{duration:.2f}s` | Words: `{len(words)}` | Phrases: `{len(phrases)}`",
        "",
    ]
    prev_end = 0.0
    for p in phrases:
        s = p[0]["start"]
        e = p[-1]["end"]
        gap = s - prev_end
        if prev_end > 0 and gap >= pause_gap:
            lines.append(f"  _(pause {gap:.2f}s)_")
        text = "".join(
            (" " + w["word"] if (i > 0 and re.match(r"^[A-Za-z0-9]", w["word"]) and re.match(r"[A-Za-z0-9]$", p[i - 1]["word"])) else w["word"])
            for i, w in enumerate(p)
        )
        lines.append(f"[{s:06.2f}-{e:06.2f}] #{p[0]['id']}-{p[-1]['id']} {text}")
        prev_end = e
    return "\n".join(lines) + "\n"


def find_whisper_cpp_model(explicit: str | None = None) -> Path | None:
    if explicit and Path(explicit).exists():
        return Path(explicit)
    env_m = os.environ.get("CUTDIRECTOR_WHISPER_MODEL") or os.environ.get("MAKEMYCLIP_WHISPER_MODEL")
    if env_m and Path(env_m).exists():
        return Path(env_m)
    search_dirs = [
        Path.home() / ".codex" / "video-tools",
        Path.home() / ".cache" / "whisper",
        Path.home() / ".local" / "share" / "whisper",
    ]
    preferred = ("large-v3-turbo", "large-v3", "medium", "small", "base")
    found: list[Path] = []
    for d in search_dirs:
        if d.exists():
            found.extend(d.rglob("*ggml*.bin"))
    for key in preferred:
        for f in found:
            if key in f.name.lower():
                return f
    return found[0] if found else None


def transcribe_whisper_cpp(source_path: Path, work_dir: Path, model_path: Path, hotwords: str, language: str) -> dict:
    whisper_bin = shutil.which("whisper-cli") or shutil.which("whisper")
    if not whisper_bin:
        raise RuntimeError("未在 PATH 中找到 whisper-cli")
    wav_path = work_dir / "audio_16k.wav"
    raw_prefix = work_dir / "whisper_raw"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-i", str(source_path), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav_path)],
        check=True,
    )
    cmd = [whisper_bin, "-m", str(model_path), "-f", str(wav_path), "-l", language, "-ojf", "-of", str(raw_prefix)]
    if hotwords:
        cmd.extend(["--prompt", hotwords])
    subprocess.run(cmd, check=True)
    raw_json = Path(f"{raw_prefix}.json")
    if not raw_json.exists():
        raise RuntimeError(f"whisper-cli 未生成 {raw_json}")
    doc = load_imported_transcript(raw_json, source_path)
    doc["engine"] = f"whisper-cpp:{model_path.name}"
    return doc


def main(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="CutDirector 词级转写与 takes_packed.md 打包")
    p.add_argument("video", help="原视频路径")
    p.add_argument("--work-dir", help="工作目录（默认 <视频目录>/cut_director_work）")
    p.add_argument("--engine", default="auto", choices=["auto", "whisper-cpp", "faster-whisper", "import"])
    p.add_argument("--input", help="--engine import 时的外部词级 JSON 或 SRT 文件")
    p.add_argument("--model", default="small", help="faster-whisper 模型名（默认 small）")
    p.add_argument("--model-path", help="whisper-cpp ggml 模型路径（可选，默认自动探测）")
    p.add_argument("--hotwords", default="", help="人名、品牌、专业术语热词（逗号分隔）")
    p.add_argument("--language", default="zh", help="语言代码（默认 zh）")
    p.add_argument("--pause-gap", type=float, default=0.45, help="takes_packed.md 断行静音阈值秒")
    p.add_argument("--force", action="store_true", help="忽略缓存强制重新转写")
    args = p.parse_args(argv)

    video = Path(args.video)
    work_dir = Path(args.work_dir) if args.work_dir else video.parent / "cut_director_work"
    work_dir.mkdir(parents=True, exist_ok=True)
    out_json = work_dir / "transcript.json"
    out_packed = work_dir / "takes_packed.md"

    if out_json.exists() and not args.force and args.engine != "import":
        cached = json.loads(out_json.read_text(encoding="utf-8"))
        if not video.exists() or cached.get("source_sig") == file_signature(video):
            out_packed.write_text(pack_transcript_markdown(cached, args.pause_gap), encoding="utf-8")
            print(f"cached transcript reused: {out_json} ({len(cached.get('words', []))} words)")
            return 0

    if args.engine == "import":
        if not args.input:
            p.error("--engine import 需要 --input")
        transcript = load_imported_transcript(Path(args.input), video)
    elif args.engine == "whisper-cpp":
        mpath = find_whisper_cpp_model(args.model_path)
        if not mpath:
            raise SystemExit("未找到 ggml 模型文件，请通过 --model-path 指定")
        transcript = transcribe_whisper_cpp(video, work_dir, mpath, args.hotwords, args.language)
    else:
        if not video.exists():
            raise SystemExit(f"视频文件不存在：{video}")
        transcript = None
        if args.engine == "auto" and (shutil.which("whisper-cli") or shutil.which("whisper")):
            mpath = find_whisper_cpp_model(args.model_path)
            if mpath:
                transcript = transcribe_whisper_cpp(video, work_dir, mpath, args.hotwords, args.language)
        if transcript is None:
            try:
                transcript = transcribe_faster_whisper(video, args.model, args.hotwords, args.language)
            except ImportError:
                raise SystemExit(
                    "未检测到可用的 whisper-cli+ggml 模型或 faster-whisper。请安装其一，或用 --engine import --input <words.json|srt> 导入。"
                )

    out_json.write_text(json.dumps(transcript, ensure_ascii=False, indent=2), encoding="utf-8")
    out_packed.write_text(pack_transcript_markdown(transcript, args.pause_gap), encoding="utf-8")
    print(f"wrote {out_json} ({len(transcript['words'])} words) and {out_packed}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
