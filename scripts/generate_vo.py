#!/usr/bin/env python3
"""Hardware showcase Voice-Over: P0 preparation -> local Kokoro continuous recording -> per-shot clips.

Copied/adapted from vibe-marketing-b2b-motion-comic voiceover practice:
  - One authoritative speech-markdown-v1 script (generated from shots.json P0 fields; the script
    never invents readings/stress — missing P0 fields fail preflight).
  - Local Kokoro only (existing workspace venv + character py). No edge-tts, no paid APIs,
    nothing is installed.
  - Same narrator recorded continuously ONCE; per-shot clips are split from the restored
    film-order master at verified whole-sentence boundaries (no guessing cut points).
  - No post-synthesis audio QA. The restored master WAV itself is handed to the user for review.

Usage:
  # Preparation + compile check only (default):
  python3 generate_vo.py --shots shots.json --project <project_dir> --out <project_dir>/audio

  # Full recording (compile -> synthesize -> restore-order -> split -> manifest):
  python3 generate_vo.py --shots shots.json --project <project_dir> --out <project_dir>/audio --synthesize

  # Use manually recorded shot_XX.wav/mp3 already in --out (real voice or previous takes):
  python3 generate_vo.py --shots shots.json --project <project_dir> --out <project_dir>/audio --use-existing
"""

import argparse
import hashlib
import json
import re
import subprocess
import sys
import wave
from datetime import datetime
from pathlib import Path

DEFAULT_VENV_PYTHON = "/Users/admin/Documents/Codex/tools/video-generation/.venv/bin/python"
DEFAULT_ROLE_PY = "/Users/admin/Documents/Codex/assets/characters/victor/voice/Victor_配音方案.py"

TIERS = {
    "semantic": (40, 30, 50),
    "enumeration": (80, 70, 90),
    "connect": (160, 140, 180),
    "explain": (240, 220, 260),
    "clause": (320, 300, 340),
    "sentence": (400, 370, 430),
}
PUNCT_KIND = {
    "、": "enumeration", "，": "connect", ",": "connect", "：": "explain", ":": "explain",
    "；": "clause", ";": "clause", "。": "sentence", ".": "sentence",
    "？": "sentence", "?": "sentence", "！": "sentence", "!": "sentence",
}
MARK_KIND = {"ˑ": "semantic", "／": "enumeration", "｜": "connect", "‖": "explain", "┆": "clause", "■": "sentence"}
KIND_MARK = {v: k for k, v in MARK_KIND.items()}
CJK = re.compile(r"[\u3400-\u9fff]")
PINYIN_TOKEN = re.compile(r"^[a-züv]+[1-5]$")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def ffprobe_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return float(out)


def ffprobe_sample_rate(path: Path) -> int:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries", "stream=sample_rate",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        text=True,
    ).strip()
    return int(float(out))


def detect_silences(path: Path, min_dur: float = 0.35):
    """Internal silence intervals >= min_dur via ffmpeg silencedetect (sentence-tier pauses)."""
    proc = subprocess.run(
        ["ffmpeg", "-i", str(path), "-af", f"silencedetect=noise=-40dB:d={min_dur}", "-f", "null", "-"],
        capture_output=True, text=True,
    )
    starts = [float(x) for x in re.findall(r"silence_start:\s*([0-9.]+)", proc.stderr)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*([0-9.]+)", proc.stderr)]
    total = ffprobe_duration(path)
    out = []
    for s, e in zip(starts, ends):
        if s > 0.05 and e < total - 0.05:
            out.append((s, e))
    return out


# ---------------------------------------------------------------- P0 preflight

def validate_marked(clean: str, marked: str) -> str:
    """Validate an explicitly marked line; return clean text or raise ValueError."""
    text = ""
    last_kind = None
    for ch in marked:
        if ch in MARK_KIND:
            prev_punct_kind = PUNCT_KIND.get(text[-1], "semantic") if text else None
            if prev_punct_kind is None or MARK_KIND[ch] != prev_punct_kind:
                raise ValueError(f"breath marker {ch!r} disagrees with preceding punctuation in {marked!r}")
            last_kind = MARK_KIND[ch]
        else:
            text += ch
            last_kind = None
    if text != clean:
        raise ValueError(f"vo_marked stripped != vo: {marked!r} vs {clean!r}")
    return text


def auto_mark(clean: str) -> str:
    out = []
    for ch in clean:
        out.append(ch)
        if ch in PUNCT_KIND:
            out.append(KIND_MARK[PUNCT_KIND[ch]])
    return "".join(out)


def boundaries_of(clean: str):
    bounds = []
    for i, ch in enumerate(clean):
        if ch in PUNCT_KIND:
            kind = PUNCT_KIND[ch]
            target, lo, hi = TIERS[kind]
            bounds.append({
                "afterChar": i + 1, "punctuation": ch, "type": kind,
                "targetMs": target, "minMs": lo, "maxMs": hi,
            })
    return bounds


def preflight(shots_cfg: dict):
    """Validate all P0 preparation. Returns (prepared_shots, report). Raises ValueError with all problems."""
    errors = []
    terms = shots_cfg.get("terms", [])
    prepared = []
    report_shots = []

    for idx, shot in enumerate(shots_cfg.get("shots", []), start=1):
        sid = shot.get("id", idx)
        vo = (shot.get("vo") or "").strip()
        pinyin = (shot.get("pinyin") or "").split()
        primary = shot.get("primaryStress") or []
        secondary = shot.get("secondaryStress") or []
        neutral = shot.get("neutralWords") or []
        protected = (shot.get("protectedTerms") or []) + (shot.get("linkedTerms") or [])

        def err(msg):
            errors.append(f"S{sid:02d}: {msg}")

        if re.search(r"[A-Za-z0-9]", vo):
            err("vo contains English letters/digits — convert to contextual Chinese meaning "
                "(keep original in display) before Kokoro synthesis")
        if not vo or vo[-1] not in "。？！":
            err("vo must be one complete sentence ending in 。？！")
        cjk_positions = [i for i, c in enumerate(vo) if CJK.match(c)]
        if len(pinyin) != len(cjk_positions):
            err(f"pinyin coverage: {len(pinyin)} tokens != {len(cjk_positions)} CJK chars in vo")
        elif any(not PINYIN_TOKEN.match(t) for t in pinyin):
            err("pinyin tokens must match [a-züv]+[1-5]")
        if not primary:
            err("primaryStress is empty (P0 requires explicit main stress)")
        if set(primary) & set(secondary):
            err(f"primary/secondary stress overlap: {sorted(set(primary) & set(secondary))}")
        for label, words in (("primaryStress", primary), ("secondaryStress", secondary),
                             ("neutralWords", neutral), ("protectedTerms", protected)):
            for w in words:
                if w not in vo:
                    err(f"{label} phrase not intact in vo: {w!r}")
        bounds = boundaries_of(vo)
        for w in protected:
            for m in re.finditer(re.escape(w), vo):
                if any(m.start() < b["afterChar"] < m.end() for b in bounds):
                    err(f"breath boundary splits protected phrase {w!r}")
        mapping = dict(zip(cjk_positions, pinyin)) if len(pinyin) == len(cjk_positions) else {}
        for w in neutral:
            for m in re.finditer(re.escape(w), vo):
                chars = [mapping[i] for i in range(m.start(), m.end()) if i in mapping]
                if not chars or any(not t.endswith("5") for t in chars):
                    err(f"neutral word {w!r} is not actually tone-5 in pinyin")
        for field in ("coreMessage", "intent"):
            if not (shot.get(field) or "").strip():
                err(f"{field} is required in P0 preparation")

        marked = shot.get("vo_marked")
        if marked:
            try:
                validate_marked(vo, marked.strip())
            except ValueError as e:
                err(str(e))
                marked = auto_mark(vo)
        else:
            marked = auto_mark(vo)

        prepared.append({**shot, "vo": vo, "marked": marked, "pinyin_tokens": pinyin})
        report_shots.append({
            "shot": sid, "display": shot.get("display", vo), "vo": vo, "markedLine": marked,
            "boundaries": bounds,
            "primaryStress": primary, "secondaryStress": secondary,
            "neutralWords": neutral, "protectedTerms": protected,
        })

    for term in terms:
        word = term.get("word", "")
        surface = (term.get("surface") or "").split()
        if len(surface) != len(word) or any(not PINYIN_TOKEN.match(t) for t in surface):
            errors.append(f"term {word!r}: bad surface readings")
            continue
        used = False
        for p in prepared:
            mapping = dict(zip([i for i, c in enumerate(p["vo"]) if CJK.match(c)], p["pinyin_tokens"]))
            for m in re.finditer(re.escape(word), p["vo"]):
                used = True
                got = [mapping[i] for i in range(m.start(), m.end()) if i in mapping]
                if got != surface:
                    errors.append(f"term {word!r}: surface reading conflicts with shot pinyin slice {got}")
        if not used:
            errors.append(f"term {word!r}: annotated but never used in any vo")

    if errors:
        raise ValueError("P0 preparation failed:\n- " + "\n- ".join(errors))
    return prepared, {"shots": report_shots, "terms": terms}


def render_markdown(prepared, terms, role: str, title: str) -> str:
    lines = [f"# {title}（权威配音稿 speech-markdown-v1）", "", "## 制作设置", "- 格式：speech-markdown-v1", ""]
    if terms:
        lines += ["## 术语读音", "| 词语 | 字典读音 | 本稿读音 | 语境依据 |", "|---|---|---|---|"]
        for t in terms:
            lines.append(f"| {t['word']} | {t.get('lexical', t.get('surface', ''))} | {t['surface']} | {t.get('reason', '按句义')} |")
        lines.append("")
    for i, s in enumerate(prepared, start=1):
        def join(words):
            return "；".join(words) if words else "无"
        lines.append(f"## S{i:02d} · {role}")
        lines.append(f"- 台词：{s['marked']}")
        lines.append(f"- 读音：{' '.join(s['pinyin_tokens'])}")
        lines.append(f"- 主重音：{join(s.get('primaryStress') or [])}")
        lines.append(f"- 次重音：{join(s.get('secondaryStress') or [])}")
        lines.append(f"- 轻读：{join(s.get('neutralWords') or [])}")
        lines.append(f"- 保护词：{join(s.get('protectedTerms') or [])}")
        lines.append(f"- 连读词：{join(s.get('linkedTerms') or [])}")
        lines.append(f"- 核心信息：{s.get('coreMessage', '')}")
        lines.append(f"- 表达意图：{s.get('intent', '')}")
        lines.append(f"- 语气：{s.get('tone') or '发布会旁白，自然沉稳'}")
        lines.append(f"- 交接对象：{s.get('handoff') or '下一镜头'}")
        lines.append("")
    return "\n".join(lines)


# ---------------------------------------------------------------- Kokoro recording

def run_role_py(venv_python: str, role_py: str, *args: str) -> subprocess.CompletedProcess:
    cmd = [venv_python, role_py, *args]
    print("+", " ".join(cmd), flush=True)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.stdout.strip():
        print(proc.stdout[-3000:])
    if proc.returncode != 0:
        print(proc.stderr[-3000:], file=sys.stderr)
        raise SystemExit(f"role py failed: {' '.join(args)} (exit {proc.returncode})")
    return proc


def build_edits(recordings, out_report: Path):
    """Find candidate whole-sentence cuts. Silence count must match expected sentence ends exactly."""
    edits = {"recordings": []}
    report = []
    for rec in recordings:
        f = Path(rec["file"])
        segments = rec.get("sourceSegments", [])
        expected = max(0, len(segments) - 1)
        silences = detect_silences(f)
        report.append({
            "file": str(f), "expectedCuts": expected, "detectedSilences": silences,
            "segments": [s.get("turnId") for s in segments],
        })
        if len(silences) != expected:
            out_report.write_text(json.dumps({"recordings": report}, ensure_ascii=False, indent=2), encoding="utf-8")
            raise SystemExit(
                f"Sentence-boundary count mismatch for {f}: expected {expected} internal sentence ends, "
                f"detected {len(silences)} silences >=0.35s. See {out_report}. "
                "Supply manual whole-sentence edit points; do not guess cut points."
            )
        sr = ffprobe_sample_rate(f)
        cuts = [
            {"afterUnit": segments[i]["turnId"], "sample": int(round(((s + e) / 2) * sr))}
            for i, (s, e) in enumerate(silences)
        ]
        edits["recordings"].append({"file": str(f.resolve()), "sha256": sha256_file(f), "cuts": cuts})
    return edits


def split_master(master_wav: Path, n_shots: int, out_dir: Path, pad_sec: float, report_path: Path):
    """Split film-order master into shot_XX.wav at verified sentence-end silences."""
    silences = detect_silences(master_wav)
    if len(silences) != n_shots - 1:
        report_path.write_text(
            json.dumps({"expected": n_shots - 1, "detectedSilences": silences}, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        raise SystemExit(
            f"Per-shot split aborted: expected {n_shots - 1} sentence-end silences in master, "
            f"detected {len(silences)}. See {report_path}. Check clause-level pauses or supply manual edits."
        )
    tmp_pcm = master_wav.with_suffix(".pcm16.wav")
    subprocess.run(["ffmpeg", "-y", "-i", str(master_wav), "-c:a", "pcm_s16le", str(tmp_pcm)],
                   check=True, capture_output=True)
    clips = []
    with wave.open(str(tmp_pcm), "rb") as wf:
        sr, nch, sw = wf.getframerate(), wf.getnchannels(), wf.getsampwidth()
        frames = wf.readframes(wf.getnframes())
    total = len(frames) // (sw * nch)
    points = [0] + [int(round(((s + e) / 2) * sr)) for s, e in silences] + [total]
    for i in range(n_shots):
        start_b, end_b = points[i] * sw * nch, points[i + 1] * sw * nch
        data = frames[start_b:end_b]
        if i < n_shots - 1 and pad_sec > 0:
            data += b"\x00" * (int(round(pad_sec * sr)) * sw * nch)
        clip = out_dir / f"shot_{i + 1:02d}.wav"
        with wave.open(str(clip), "wb") as wf:
            wf.setnchannels(nch); wf.setsampwidth(sw); wf.setframerate(sr)
            wf.writeframes(data)
        clips.append(clip)
    tmp_pcm.unlink(missing_ok=True)
    return clips


def build_manifest(prepared, clips, out_dir: Path, pad_sec: float, engine: str, already_padded: bool):
    shots = []
    cursor = 0.0
    for i, (s, clip) in enumerate(zip(prepared, clips), start=1):
        dur = ffprobe_duration(clip)
        shot_dur = round(dur if already_padded else dur + (pad_sec if i < len(clips) else 0.0), 3)
        shots.append({
            "id": s.get("id", i),
            "title": s.get("title", ""),
            "desc": s.get("desc", ""),
            "vo": s["vo"],
            "audio": f"./audio/{clip.name}",
            "audio_path": str(clip.resolve()),
            "audio_dur": round(dur, 3),
            "start_sec": round(cursor, 3),
            "shot_dur": shot_dur,
            "engine": engine,
        })
        cursor += shot_dur
    manifest = {"engine": engine, "pad_sec": pad_sec, "total_dur": round(cursor, 3), "shots": shots}
    (out_dir / "vo_manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
    return manifest


def existing_clips(out_dir: Path, n: int):
    clips = []
    for i in range(1, n + 1):
        found = next((out_dir / f"shot_{i:02d}{ext}" for ext in (".wav", ".mp3", ".m4a")
                      if (out_dir / f"shot_{i:02d}{ext}").exists()), None)
        if not found:
            raise SystemExit(f"--use-existing: missing {out_dir}/shot_{i:02d}.wav|mp3")
        clips.append(found)
    return clips


def main():
    parser = argparse.ArgumentParser(description="P0 prep -> local Kokoro continuous VO -> per-shot clips")
    parser.add_argument("--shots", required=True, help="shots.json with full P0 fields (see templates/shots.example.json)")
    parser.add_argument("--project", required=True, help="Project dir (driver writes source/audio, notes, assets/audio here)")
    parser.add_argument("--out", required=True, help="Output audio dir (shot_XX.wav + vo_manifest.json)")
    parser.add_argument("--synthesize", action="store_true", help="Actually record with local Kokoro after compile")
    parser.add_argument("--use-existing", action="store_true", help="Skip synthesis; build manifest from shot_XX files in --out")
    parser.add_argument("--role-py", default=DEFAULT_ROLE_PY)
    parser.add_argument("--venv-python", default=DEFAULT_VENV_PYTHON)
    parser.add_argument("--role", default="victor")
    parser.add_argument("--revision", default="")
    parser.add_argument("--pad-sec", type=float, default=0.45)
    args = parser.parse_args()

    shots_path = Path(args.shots)
    project = Path(args.project)
    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)
    project.mkdir(parents=True, exist_ok=True)
    cfg = json.loads(shots_path.read_text(encoding="utf-8"))

    try:
        prepared, report = preflight(cfg)
    except ValueError as e:
        print(str(e), file=sys.stderr)
        raise SystemExit(2)

    prep_report = project / "source" / "audio" / "vo-prep-report.json"
    prep_report.parent.mkdir(parents=True, exist_ok=True)
    prep_report.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")

    if args.use_existing:
        clips = existing_clips(out_dir, len(prepared))
        manifest = build_manifest(prepared, clips, out_dir, args.pad_sec, "existing-recording", already_padded=False)
        print(f"Manifest from existing clips -> total {manifest['total_dur']:.2f}s")
        return

    script_md = project / "source" / "audio" / "配音稿.md"
    script_md.parent.mkdir(parents=True, exist_ok=True)
    if script_md.exists():
        stamp = datetime.now().strftime("%Y%m%d%H%M%S")
        script_md = project / "source" / "audio" / f"配音稿-{stamp}.md"
    title = cfg.get("name") or project.name
    script_md.write_text(render_markdown(prepared, cfg.get("terms", []), args.role, title), encoding="utf-8")
    print(f"P0 ready. Authoritative script: {script_md}")
    print(f"Prep report: {prep_report}")

    venv_python, role_py = Path(args.venv_python), Path(args.role_py)
    if not venv_python.exists() or not Path(role_py).exists():
        raise SystemExit(f"Local Kokoro runtime missing: venv={venv_python} role_py={role_py}. "
                         "Use the existing workspace Kokoro environment; do not install or switch engines.")

    stamp = datetime.now().strftime("%Y%m%d%H%M%S")
    compile_revision = args.revision or f"hwshow-{stamp}"
    run_role_py(str(venv_python), str(role_py), "compile", "--script", str(script_md),
                "--revision", compile_revision, "--project", str(project))
    print("Compile (generation-input check) passed. No audio synthesized yet, no QA claimed.")

    if not args.synthesize:
        print("Stop here for prep/compile review. Re-run with --synthesize to record locally with Kokoro.")
        return

    synth_revision = f"{compile_revision}-synth"
    run_role_py(str(venv_python), str(role_py), "synthesize", "--script", str(script_md),
                "--revision", synth_revision, "--project", str(project))

    handoff_file = project / "notes" / f"{synth_revision}-source-recordings.json"
    if not handoff_file.exists():
        raise SystemExit(f"Source recordings manifest not found: {handoff_file}")
    handoff = json.loads(handoff_file.read_text(encoding="utf-8"))

    edits = build_edits(handoff["recordings"], out_dir / f"cuts-report-{synth_revision}.json")
    edits_file = out_dir / f"edits-{synth_revision}.json"
    edits_file.write_text(json.dumps(edits, ensure_ascii=False, indent=2), encoding="utf-8")

    master = out_dir / f"narrator_{synth_revision}.wav"
    run_role_py(str(venv_python), str(role_py), "restore-order", "--manifest", str(handoff_file),
                "--edits", str(edits_file), "--output", str(master))

    clips = split_master(master, len(prepared), out_dir, args.pad_sec, out_dir / f"split-report-{synth_revision}.json")
    manifest = build_manifest(prepared, clips, out_dir, args.pad_sec, f"kokoro-local-{args.role}", already_padded=True)
    print(f"Master WAV for user review (hand the file itself, not just the path): {master}")
    print(f"Per-shot clips + manifest ready. Total {manifest['total_dur']:.2f}s. "
          "No audio QA performed/passed claimed — awaiting user listening review.")


if __name__ == "__main__":
    main()
