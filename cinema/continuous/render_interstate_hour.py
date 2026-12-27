#!/usr/bin/env python3
"""1-Command Verified Launcher for `Interstate — 1 hour.mp4` (Retro Synthwave Highway).

Uses existing verified:
  - Scene:   /Users/taylor/projects/phonk-studio/cinema/continuous/interstate.js
  - Audio:   /Users/taylor/projects/phonk-studio/cinema/continuous/worker/music/interstate-bed.m4a (3600.000s AAC)

Modes:
  --verify    Verify interstate-bed.m4a duration/streams via ffprobe AND render a fresh
              1920x1080 WebGL2 proof frame (`proofs/interstate_verified_proof.png`) to confirm
              interstate.js compiles & renders with zero errors.
  --full-hour Render `Interstate — 1 hour.mp4` (compact 180s seamless synthwave loop muxed
              via master.py with the 3,600s continuous soundtrack OR native 60-min sections).
              Enforces built-in >= 25 GiB free SSD check!
"""
from __future__ import annotations

import argparse
import base64
import json
import shutil
import subprocess
import sys
from pathlib import Path

CONT = Path(__file__).resolve().parent
AUDIO_BED = CONT / "worker" / "music" / "interstate-bed.m4a"
SCENE_JS = CONT / "interstate.js"
PROOF_PNG = CONT / "proofs" / "interstate_verified_proof.png"
MIN_FREE_GIB = 25.0


def verify_assets() -> dict:
    if not SCENE_JS.is_file():
        raise FileNotFoundError(f"Missing scene module: {SCENE_JS}")
    if not AUDIO_BED.is_file():
        raise FileNotFoundError(f"Missing 1-hour soundtrack: {AUDIO_BED}")
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-of", "json", "-show_format", "-show_streams", str(AUDIO_BED)]
    ))
    dur = float(probe["format"]["duration"])
    assert abs(dur - 3600.0) < 0.25, f"Expected 3600s audio, got {dur}s"
    return {
        "scene": str(SCENE_JS),
        "audio": str(AUDIO_BED),
        "audio_duration_s": dur,
        "audio_codec": probe["streams"][0]["codec_name"],
        "audio_sample_rate": int(probe["streams"][0]["sample_rate"]),
        "audio_channels": int(probe["streams"][0]["channels"]),
    }


def render_verify_frame(width: int = 1920, height: int = 1080) -> dict:
    info = verify_assets()
    sys.path.insert(0, str(CONT))
    from shoot import stage

    opts = {"mode": "interstate", "w": width, "h": height, "samples": 1, "ev": 1.12}
    with stage(opts) as (pg, _srv, errors):
        b64 = pg.evaluate(
            """t => { frame(t); return document.querySelector('canvas').toDataURL('image/png').split(',')[1] }""",
            14.5,
        )
        if errors:
            raise RuntimeError(f"Interstate WebGL errors: {errors}")
        PROOF_PNG.parent.mkdir(parents=True, exist_ok=True)
        PROOF_PNG.write_bytes(base64.b64decode(b64))
    info["proof_png"] = str(PROOF_PNG)
    info["proof_bytes"] = PROOF_PNG.stat().st_size
    info["free_gib"] = round(shutil.disk_usage(CONT).free / (1024 ** 3), 2)
    info["ready_for_full_hour"] = info["free_gib"] >= MIN_FREE_GIB
    print(json.dumps(info, indent=2))
    return info


def render_full_hour(native: bool = False) -> None:
    verify_assets()
    free_gib = shutil.disk_usage(CONT).free / (1024 ** 3)
    if free_gib < MIN_FREE_GIB:
        raise SystemExit(
            f"[DISK GUARDRAIL BLOCKED] Free SSD space is {free_gib:.2f} GiB (< {MIN_FREE_GIB:.1f} GiB required).\n"
            f"Run Drive/S3 video backup offload first, then launch:\n"
            f"  {sys.executable} {Path(__file__)} --full-hour"
        )

    sys.path.insert(0, str(CONT))
    from sections import run_segment, complete
    from master import build, C, OUT
    from finish import home

    opts = dict(mode="interstate", w=1920, h=1080, fps=24, samples=2, ev=1.12)
    if not native:
        # Seamless 180s cycle (matching TAU*u/180 in interstate.js) repeated 20x via master.py over 3600s audio
        parts = []
        for at in range(0, 180, 60):
            parts.append(run_segment("interstate", at, 60, 5.4, opts, 2))
        plist = C / "interstate-src.txt"
        plist.write_text("".join(f"file '{p.name}'\n" for p in parts))
        src_mp4 = C / "interstate-180s.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "concat", "-safe", "1", "-i", str(plist),
             "-map", "0:v", "-an", "-c", "copy", "-tag:v", "hvc1", "-video_track_timescale", str(24 * 512), str(src_mp4)],
            check=True,
        )
        assert complete(src_mp4, 180 * 24)
        seq = [(0, 180 * 24)] * 20
        final = OUT / "interstate.mp4"
        build(src_mp4, AUDIO_BED, final, seq, "Interstate", "Night Relay · Retro Synthwave Highway · 3600s original electronic mix", fps=24)
        link = home / "Interstate — 1 hour.mp4"
        if not link.exists():
            link.hardlink_to(final)
        print(f"Published {link}")
    else:
        chunks = [run_segment("interstate", m * 60, 60, 4.9, opts, 2) for m in range(60)]
        plist = C / "interstate-native.txt"
        plist.write_text("".join(f"file '{p.name}'\n" for p in chunks))
        final = OUT / "interstate.mp4"
        subprocess.run(
            ["ffmpeg", "-v", "error", "-nostdin", "-y", "-f", "concat", "-safe", "1", "-i", str(plist),
             "-i", str(AUDIO_BED), "-map", "0:v:0", "-map", "1:a:0", "-t", "3600",
             "-c", "copy", "-tag:v", "hvc1", "-movflags", "+faststart",
             "-metadata", "title=Interstate", "-metadata", "artist=Night Relay", str(final)],
            check=True,
        )
        link = home / "Interstate — 1 hour.mp4"
        if not link.exists():
            link.hardlink_to(final)
        print(f"Published native 86,400-frame {link}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="1-Command Launcher for Interstate — 1 hour.mp4")
    ap.add_argument("--verify", action="store_true", help="Verify interstate.js + interstate-bed.m4a & capture proof PNG")
    ap.add_argument("--full-hour", action="store_true", help="Render Interstate — 1 hour.mp4 (requires >= 25 GiB free)")
    ap.add_argument("--native", action="store_true", help="Use native 86,400-frame mode instead of 180s seamless loop")
    args = ap.parse_args()
    if args.full_hour:
        render_full_hour(native=args.native)
    else:
        render_verify_frame()
