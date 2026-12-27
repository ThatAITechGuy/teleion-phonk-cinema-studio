#!/usr/bin/env python3
"""1-Command 60-Minute Multi-Layer Music Album Renderer (with >= 25 GiB SSD guardrail).

Renders seamless evolving 60-minute (3,600s) stereo 48kHz masters in 12x5-minute
crossfaded chapters (varying motif order, drum fill density, and filter arcs)
normalized to EBU R128 -14.0 LUFS.
"""
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from phonk_layers import generate_track  # noqa: E402

MIN_FREE_GIB = 25.0


def render_hour(preset: str, out_dir: Path, seed: int = 20261227, mirror: Path | None = None) -> Path:
    free_gib = shutil.disk_usage(ROOT).free / (1024 ** 3)
    if free_gib < MIN_FREE_GIB:
        raise SystemExit(
            f"[DISK GUARDRAIL BLOCKED] Free SSD space is {free_gib:.2f} GiB (< {MIN_FREE_GIB:.1f} GiB required).\n"
            f"Free space via Drive/S3 backup first, then run:\n"
            f"  {sys.executable} {Path(__file__)} --preset {preset}"
        )

    chapters_dir = out_dir / f"{preset}_hour_chapters"
    chapters_dir.mkdir(parents=True, exist_ok=True)
    wav_list = []
    # 12 evolving 300s chapters -> 3600s exact continuous mix
    for ch in range(12):
        meta = generate_track(
            preset_name=preset,
            duration_s=300.0,
            out_dir=chapters_dir,
            seed=seed + ch * 313,
            mirror_path=mirror,
            export_stems=False,
            export_mp3=False,
            tag=f"{preset}_ch{ch:02d}",
        )
        wav_list.append(Path(meta["master_wav"]))
        print(f"Rendered chapter {ch + 1}/12: {meta['master_wav']}", flush=True)

    concat_txt = chapters_dir / "concat.txt"
    concat_txt.write_text("".join(f"file '{p.resolve()}'\n" for p in wav_list))
    out_m4a = out_dir / f"{preset}_1hour_master.m4a"
    subprocess.run(
        [
            "ffmpeg", "-v", "error", "-nostdin", "-y",
            "-f", "concat", "-safe", "0", "-i", str(concat_txt),
            "-t", "3600", "-c:a", "aac", "-b:a", "256k", "-ar", "48000", "-ac", "2",
            "-movflags", "+faststart", str(out_m4a),
        ],
        check=True,
    )
    for p in wav_list:
        p.unlink(missing_ok=True)
    print(f"Finished 60-minute master: {out_m4a}")
    return out_m4a


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preset", required=True, choices=["drift_phonk", "night_chillstep", "rain_lofi"])
    ap.add_argument("--out-dir", type=Path, default=ROOT / "renders")
    ap.add_argument("--seed", type=int, default=20261227)
    ap.add_argument("--mirror", type=Path, default=None)
    args = ap.parse_args()
    render_hour(args.preset, args.out_dir, args.seed, args.mirror)
