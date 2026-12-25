#!/usr/bin/env python3
"""Record clean multi-aspect Three.js hardware showcase videos and mix per-shot Voice-Over audio.

Usage:
  python3 render_showcase.py --url http://127.0.0.1:8768/ --manifest ./audio/vo_manifest.json --out-dir . --name MyProduct
"""

import argparse
import json
import shutil
import subprocess
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

PRESETS = {
    "4x3": (1200, 900, "4x3横版"),
    "3x4": (900, 1200, "3x4竖版"),
    "16x9": (1280, 720, "16x9横版"),
    "9x16": (720, 1280, "9x16竖版"),
}

CLEAN_CSS = """
.topbar, .dock { display: none !important; }
.subtitle-box {
  bottom: 18px !important;
  padding: 8px 18px !important;
  border-radius: 10px !important;
  background: rgba(6, 9, 14, 0.72) !important;
  max-width: calc(100vw - 36px) !important;
}
.sub-title { font-size: 14.5px !important; }
.sub-desc { font-size: 12px !important; }
"""


def build_mixed_audio(manifest: dict, bgm_path: str, out_m4a: Path) -> Path:
    shots = [s for s in manifest.get("shots", []) if s.get("audio_path") and Path(s["audio_path"]).exists()]
    if not shots and not bgm_path:
        return None

    cmd = ["ffmpeg", "-y"]
    filter_parts = []
    mix_labels = []

    for i, s in enumerate(shots):
        cmd += ["-i", s["audio_path"]]
        delay_ms = int(round(float(s["start_sec"]) * 1000))
        lbl = f"v{i}"
        filter_parts.append(f"[{i}:a]adelay={delay_ms}|{delay_ms},volume=1.0[{lbl}]")
        mix_labels.append(f"[{lbl}]")

    if bgm_path:
        bgm_idx = len(shots)
        cmd += ["-stream_loop", "-1", "-i", bgm_path]
        total_dur = float(manifest.get("total_dur", 20.0))
        filter_parts.append(
            f"[{bgm_idx}:a]atrim=0:{total_dur:.3f},volume=0.12,"
            f"afade=t=in:st=0:d=0.6,afade=t=out:st={max(0, total_dur - 1.0):.3f}:d=1.0[bgm]"
        )
        mix_labels.append("[bgm]")

    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:dropout_transition=0:normalize=0[aout]"
    )
    cmd += [
        "-filter_complex", ";".join(filter_parts),
        "-map", "[aout]",
        "-c:a", "aac", "-b:a", "192k",
        str(out_m4a),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_m4a


def record_variant(url: str, width: int, height: int, total_dur: float, mixed_audio: Path, tmp_dir: Path, out_mp4: Path):
    t0 = time.time()
    with sync_playwright() as p:
        browser = p.chromium.launch(
            headless=True,
            executable_path="/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
            args=[
                "--enable-unsafe-swiftshader",
                "--disable-dev-shm-usage",
                "--no-sandbox",
                f"--window-size={width},{height}",
            ],
        )
        ctx = browser.new_context(
            viewport={"width": width, "height": height},
            device_scale_factor=1,
            record_video_dir=str(tmp_dir),
            record_video_size={"width": width, "height": height},
        )
        page = ctx.new_page()
        page.goto(url, wait_until="load", timeout=90000)
        page.wait_for_selector("#loader.hidden", state="attached", timeout=90000)
        page.add_style_tag(content=CLEAN_CSS)
        page.wait_for_timeout(350)
        page.evaluate("() => { const b = document.querySelector('[data-shot=\"0\"]'); if (b) b.click(); }")
        t_start = time.time()
        offset = max(0.0, t_start - t0 - 0.1)

        page.wait_for_timeout(int((total_dur + 0.3) * 1000))
        webm_path = Path(page.video.path())
        ctx.close()
        browser.close()

    cmd = ["ffmpeg", "-y", "-ss", f"{offset:.2f}", "-i", str(webm_path)]
    if mixed_audio and mixed_audio.exists():
        cmd += ["-i", str(mixed_audio), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "copy"]
    cmd += [
        "-t", f"{total_dur:.2f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart",
        str(out_mp4),
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    webm_path.unlink(missing_ok=True)
    print(f"Exported {out_mp4} ({out_mp4.stat().st_size / (1024 * 1024):.2f} MB)")


def main():
    parser = argparse.ArgumentParser(description="Record Three.js showcase and mix per-shot VO")
    parser.add_argument("--url", required=True, help="Local showcase URL")
    parser.add_argument("--manifest", required=True, help="Path to vo_manifest.json")
    parser.add_argument("--out-dir", required=True, help="Output directory for final MP4s")
    parser.add_argument("--name", required=True, help="Base product filename")
    parser.add_argument("--aspects", default="4x3,3x4", help="Comma-separated presets: 4x3,3x4,16x9,9x16")
    parser.add_argument("--bgm", default="", help="Optional background music audio path")
    args = parser.parse_args()

    manifest = json.loads(Path(args.manifest).read_text(encoding="utf-8"))
    total_dur = float(manifest.get("total_dur", 20.0))
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    tmp_dir = out_dir / "_tmp_rec"
    tmp_dir.mkdir(parents=True, exist_ok=True)

    mixed_audio = build_mixed_audio(manifest, args.bgm, tmp_dir / "mixed_vo.m4a")

    for key in [k.strip() for k in args.aspects.split(",") if k.strip()]:
        if key not in PRESETS:
            raise ValueError(f"Unknown aspect preset: {key}")
        w, h, suffix = PRESETS[key]
        out_mp4 = out_dir / f"{args.name}_新品展示_{suffix}.mp4"
        record_variant(args.url, w, h, total_dur, mixed_audio, tmp_dir, out_mp4)

    shutil.rmtree(tmp_dir, ignore_errors=True)


if __name__ == "__main__":
    main()
