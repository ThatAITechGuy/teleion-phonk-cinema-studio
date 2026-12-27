#!/usr/bin/env python3
"""Fernwater V2 — Proof Renderer & 1-Command 60-Minute Batch Render Script.

Modes:
  --proof       Render 4 high-DPI 1920x1080 time-of-day proof PNGs (Dawn, Midday,
                Dusk, Bioluminescent Night) + a 2x2 contact sheet + compact 16s
                1080p 24fps proof video (fernwater_v2_proof.mp4, < 20 MB) muxed
                with original stereo creek ambience.
  --full-hour   Render full 60-minute native 86,400-frame "Fernwater V2 — 1 hour.mp4"
                in 60 resumable 1-minute sections. Enforces >= 25 GiB free SSD check
                and NEVER overwrites v1 "Fernwater — 1 hour.mp4".
"""
from __future__ import annotations

import argparse
import base64
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw

CONT = Path(__file__).resolve().parent
sys.path.insert(0, str(CONT))
from shoot import stage  # noqa: E402

PROOFS_DIR = CONT / "proofs" / "fernwater_v2"
PROOFS_DIR.mkdir(parents=True, exist_ok=True)
MIN_FREE_GIB_FOR_HOUR = 25.0


def find_creek_audio() -> Path | None:
    candidates = [
        CONT / "audio" / ".state" / "brook.wav",
        CONT / "audio" / ".state" / "riffle.wav",
        CONT / "cache" / "willow.m4a",
        CONT / "cache" / "brook.m4a",
    ]
    for p in candidates:
        if p.is_file() and p.stat().st_size > 100_000:
            return p
    return None


def render_proof(width: int = 1920, height: int = 1080, seconds: float = 16.0, fps: int = 24) -> None:
    # 1) Render 4 distinct time-of-day 1920x1080 proof frames
    tod_specs = [
        ("dawn", 0.09, 2.2, "Dawn (06:15) — Golden Mist & Wind-Bent Ferns"),
        ("midday", 0.33, 5.8, "Midday (12:30) — Crisp Caustics & Swimming Creek Trout"),
        ("dusk", 0.65, 9.6, "Dusk (18:45) — Amber Sunset & Emerging Bioluminescent Spores"),
        ("night", 0.87, 13.4, "Bioluminescent Night (00:30) — Moonlit Creek & Glowing Bank Flora"),
    ]
    base_opts = {
        "mode": "brook_v2",
        "w": width,
        "h": height,
        "samples": 1,
        "shot": 0,
        "staticCam": True,
        "wind": 1.15,
        "wave": 0.90,
        "clarity": 0.72,
        "foam": 0.52,
        "glisten": 1.05,
        "reflection": 1.05,
        "cycleDuration": seconds,
        "phaseOffset": 0.08,
    }

    png_paths = []
    with stage(base_opts) as (pg, srv, errors):
        t0 = time.monotonic()
        for slug, phase, anim_t, _label in tod_specs:
            # Render at exact day-night phase by driving t so ((t/cycle)+phaseOffset)%1 == phase
            target_t = ((phase - base_opts["phaseOffset"]) % 1.0) * seconds
            # Use anim_t for wind/fish offset if needed — here cycleDuration=seconds so target_t gives distinct wind/fish too!
            payload = pg.evaluate(
                """t => { frame(t); return document.querySelector('canvas').toDataURL('image/png').split(',')[1] }""",
                target_t,
            )
            if errors:
                raise RuntimeError(f"WebGL errors during {slug}: {errors}")
            out_png = PROOFS_DIR / f"fernwater_v2_{slug}.png"
            out_png.write_bytes(base64.b64decode(payload))
            png_paths.append((slug, out_png, _label))
            print(f"Saved {out_png.name} ({out_png.stat().st_size:,} bytes)", flush=True)
        print(f"4 time-of-day stills rendered in {time.monotonic() - t0:.2f}s", flush=True)

        # Build crisp 2x2 comparison contact sheet
        tw, th = 960, 540
        pad = 34
        sheet = Image.new("RGB", (tw * 2 + 24, (th + pad) * 2 + 24), (12, 16, 18))
        draw = ImageDraw.Draw(sheet)
        for idx, (_slug, pth, label) in enumerate(png_paths):
            col, row = idx % 2, idx // 2
            x = 8 + col * (tw + 8)
            y = 8 + row * (th + pad + 8)
            draw.text((x + 6, y + 8), label, fill=(210, 240, 225))
            sheet.paste(Image.open(pth).resize((tw, th), Image.Resampling.LANCZOS), (x, y + pad))
        sheet_path = PROOFS_DIR / "fernwater_v2_4phases_sheet.jpg"
        sheet.save(sheet_path, quality=93)
        print(f"Saved contact sheet: {sheet_path} ({sheet_path.stat().st_size:,} bytes)", flush=True)

        # 2) Render smooth 16s 1080p 24fps proof video sweeping Dawn -> Midday -> Dusk -> Bioluminescent Night
        total_frames = int(round(seconds * fps))
        out_mp4 = PROOFS_DIR / "fernwater_v2_proof.mp4"
        audio_src = find_creek_audio()

        ff_cmd = [
            "ffmpeg", "-v", "error", "-nostdin", "-y",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "pipe:0",
        ]
        if audio_src:
            ff_cmd += ["-stream_loop", "-1", "-i", str(audio_src), "-map", "0:v:0", "-map", "1:a:0", "-shortest",
                       "-af", f"afade=t=in:st=0:d=0.6,afade=t=out:st={seconds-1.2:.2f}:d=1.2,loudnorm=I=-16:TP=-1.5:LRA=9",
                       "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2"]
        else:
            ff_cmd += ["-map", "0:v:0", "-an"]
        ff_cmd += [
            "-c:v", "libx264", "-preset", "medium", "-b:v", "7600k", "-maxrate", "9000k", "-bufsize", "15000k", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart",
            "-metadata", "title=Fernwater V2 — 24h Day-Night Wind & Bioluminescence Proof",
            "-metadata", "artist=Night Relay",
            str(out_mp4),
        ]

        t_vid = time.monotonic()
        proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)
        assert proc.stdin is not None
        try:
            for f_idx in range(total_frames):
                t_sec = f_idx / fps
                b64 = pg.evaluate(
                    """t => { frame(t); return document.querySelector('canvas').toDataURL('image/jpeg', 0.92).split(',')[1] }""",
                    t_sec,
                )
                if errors:
                    raise RuntimeError(f"WebGL error at frame {f_idx}: {errors}")
                proc.stdin.write(base64.b64decode(b64))
                if (f_idx + 1) % 48 == 0 or f_idx == total_frames - 1:
                    print(f"  rendered {f_idx + 1}/{total_frames} frames ({time.monotonic() - t_vid:.1f}s)", flush=True)
        finally:
            proc.stdin.close()
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg exited with {ret}")

    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    probe = json.loads(subprocess.check_output(
        ["ffprobe", "-v", "error", "-of", "json", "-show_format", "-show_streams", str(out_mp4)]
    ))
    print(f"Verified Fernwater V2 Proof Video: {out_mp4} ({size_mb:.2f} MB, {probe['format']['duration']}s)", flush=True)
    if size_mb >= 20.0:
        raise RuntimeError(f"Proof video exceeded 20 MB cap: {size_mb:.2f} MB")


def render_full_hour() -> None:
    free_gib = shutil.disk_usage(CONT).free / (1024 ** 3)
    if free_gib < MIN_FREE_GIB_FOR_HOUR:
        raise SystemExit(
            f"[DISK GUARDRAIL BLOCKED] Free space on SSD is {free_gib:.2f} GiB, "
            f"below required >= {MIN_FREE_GIB_FOR_HOUR:.1f} GiB for a 60-minute native 86,400-frame render.\n"
            f"Run Drive/S3 backup offload first, then re-run:\n"
            f"  {sys.executable} {Path(__file__)} --full-hour"
        )
    from sections import run_segment, complete
    from feature import use_flow
    from finish import home

    tag = "fernwater_v2"
    title = "Fernwater V2"
    settings = dict(
        mode="brook_v2",
        continuous=True,
        w=1920,
        h=1080,
        fps=24,
        samples=1,
        wind=1.1,
        wave=0.82,
        clarity=0.74,
        foam=0.45,
        glisten=1.0,
        reflection=0.95,
        cycleDuration=1800.0,  # Two full 24h cycles across the 60-minute film!
        phaseOffset=0.08,
    )
    chunks = []
    for minute in range(60):
        use_flow(minute)
        chunks.append(run_segment(tag, minute * 60, 60, 4.85, {**settings, "minute": minute}, 2))
        print(f"Fernwater V2 finished minute {minute + 1}/60", flush=True)

    cache_dir = CONT / "cache"
    rel_dir = CONT / "releases"
    audio = cache_dir / "willow.m4a"
    if not audio.is_file():
        raise FileNotFoundError(f"Expected 1-hour stereo creek audio at {audio}; run willow_mix.py first.")
    index = cache_dir / f"{tag}-list.txt"
    index.write_text("".join(f"file '{p.name}'\n" for p in chunks))
    out_file = rel_dir / f"{tag}.mp4"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-nostdin", "-y",
            "-f", "concat", "-safe", "1", "-i", str(index),
            "-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-t", "3600",
            "-c", "copy", "-tag:v", "hvc1", "-movflags", "+faststart",
            "-metadata", f"title={title}", "-metadata", "artist=Night Relay",
            str(out_file),
        ],
        check=True,
    )
    assert complete(out_file, 86400), "Frame count verification failed"
    link = home / f"{title} — 1 hour.mp4"
    if not link.exists():
        link.hardlink_to(out_file)
    print(f"Published {link}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Fernwater V2 Proof & 1-Hour Batch Renderer")
    ap.add_argument("--proof", action="store_true", help="Render 4 time-of-day PNGs + 16s proof video (< 20 MB)")
    ap.add_argument("--full-hour", action="store_true", help="Render 60-minute Fernwater V2 (requires >= 25 GiB free)")
    ap.add_argument("--width", type=int, default=1920)
    ap.add_argument("--height", type=int, default=1080)
    ap.add_argument("--seconds", type=float, default=16.0)
    ap.add_argument("--fps", type=int, default=24)
    args = ap.parse_args()
    if args.full_hour:
        render_full_hour()
    else:
        render_proof(args.width, args.height, args.seconds, args.fps)
