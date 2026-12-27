#!/usr/bin/env python3
"""
CLI entrypoint for Teleion Phonk Studio.

Usage examples:
  render_phonk.py --list-presets
  render_phonk.py --preset presets/01_midnight_drift.json
  render_phonk.py --all
  render_phonk.py --preset presets/01_midnight_drift.json --fast-preview
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

from phonk_audio import generate_phonk_audio
from phonk_engine import FFMPEG_BIN, render_phonk_video

PROJECT_ROOT = Path(__file__).resolve().parent
PRESETS_DIR = PROJECT_ROOT / "presets"
OUT_DIR = PROJECT_ROOT / "out"
FFPROBE_BIN = "/Users/taylor/.local/bin/ffprobe"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def probe_media(mp4_path: Path) -> Dict[str, Any]:
    """Run ffprobe + ffmpeg volumedetect on rendered MP4 to collect verified telemetry."""
    probe_cmd = [
        FFPROBE_BIN,
        "-v",
        "error",
        "-print_format",
        "json",
        "-show_format",
        "-show_streams",
        str(mp4_path),
    ]
    res = subprocess.run(probe_cmd, capture_output=True, text=True, check=True)
    info = json.loads(res.stdout)

    v_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    a_stream = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), {})
    fmt = info.get("format", {})

    # Volume check via ffmpeg volumedetect
    vol_cmd = [
        FFMPEG_BIN,
        "-hide_banner",
        "-i",
        str(mp4_path),
        "-af",
        "volumedetect",
        "-f",
        "null",
        "-",
    ]
    vres = subprocess.run(vol_cmd, capture_output=True, text=True, check=True)
    mean_match = re.search(r"mean_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", vres.stderr)
    max_match = re.search(r"max_volume:\s*(-?\d+(?:\.\d+)?)\s*dB", vres.stderr)

    size_bytes = mp4_path.stat().st_size
    duration_s = round(float(fmt.get("duration", 0.0)), 3)
    raw_br = float(fmt.get("bit_rate", 0.0) or 0.0)
    bitrate_kbps = round(raw_br / 1000.0, 1) if raw_br > 0.0 else round((size_bytes * 8.0) / max(0.01, duration_s) / 1000.0, 1)

    return {
        "width": int(v_stream.get("width", 0)),
        "height": int(v_stream.get("height", 0)),
        "video_codec": v_stream.get("codec_name", ""),
        "fps_raw": v_stream.get("r_frame_rate", ""),
        "audio_codec": a_stream.get("codec_name", ""),
        "audio_sample_rate": int(a_stream.get("sample_rate", 0)),
        "audio_channels": int(a_stream.get("channels", 0)),
        "duration_s": duration_s,
        "bitrate_kbps": bitrate_kbps,
        "size_bytes": size_bytes,
        "mean_volume_db": float(mean_match.group(1)) if mean_match else None,
        "max_volume_db": float(max_match.group(1)) if max_match else None,
    }


def load_preset(preset_path: Path) -> Dict[str, Any]:
    path = preset_path if preset_path.is_absolute() else (PROJECT_ROOT / preset_path)
    if not path.exists():
        # Allow bare preset name like 01_midnight_drift
        alt = PRESETS_DIR / f"{preset_path.stem}.json"
        if alt.exists():
            path = alt
        else:
            raise FileNotFoundError(f"Preset not found: {preset_path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    data["_preset_path"] = str(path)
    return data


def list_presets() -> List[Path]:
    return sorted(PRESETS_DIR.glob("*.json"))


def render_preset(
    preset_path: Path,
    out_dir: Path,
    fps_override: Optional[float] = None,
    duration_override: Optional[float] = None,
    fast_preview: bool = False,
    no_assets: bool = False,
    landscape: bool = False,
) -> Dict[str, Any]:
    preset = load_preset(preset_path)
    stem = str(preset["id"])

    if landscape:
        preset["resolution"] = [1920, 1080]
    if fast_preview:
        w, h = preset["resolution"]
        preset["resolution"] = [w // 2, h // 2]
        preset["fps"] = int(fps_override or 24)
        crf = 25
        maxrate_kbps = 4500
        ff_preset = "veryfast"
    else:
        if fps_override is not None:
            preset["fps"] = fps_override
        crf = 23
        maxrate_kbps = 9500
        ff_preset = "medium"

    if duration_override is not None:
        preset["duration_s"] = float(duration_override)

    out_dir.mkdir(parents=True, exist_ok=True)
    wav_path = out_dir / f"{stem}.wav"
    grid_path = out_dir / f"{stem}_beat_grid.json"
    mp4_path = out_dir / f"{stem}.mp4"
    sheet_path = out_dir / f"{stem}_contact_sheet.png"
    poster_path = out_dir / f"{stem}_poster.png"

    print(
        f"[{stem}] Synthesizing audio ({preset['audio_preset']}, "
        f"{preset['bpm']} BPM, {preset['duration_s']}s)..."
    )
    beat_grid = generate_phonk_audio(
        preset_name=str(preset["audio_preset"]),
        wav_path=wav_path,
        beat_grid_path=grid_path,
        duration_override=float(preset["duration_s"]),
        bpm_override=float(preset["bpm"]),
        fps=float(preset["fps"]),
        seed=int(preset.get("seed", 1337)),
    )

    print(
        f"[{stem}] Streaming {beat_grid['num_frames']} frames "
        f"({preset['resolution'][0]}x{preset['resolution'][1]} @ {preset['fps']}fps) -> {mp4_path.name}..."
    )
    render_info = render_phonk_video(
        preset=preset,
        beat_grid=beat_grid,
        wav_path=wav_path,
        out_mp4=mp4_path,
        project_root=PROJECT_ROOT,
        use_assets=not no_assets,
        crf=crf,
        maxrate_kbps=maxrate_kbps,
        ffmpeg_preset=ff_preset,
        contact_sheet_path=sheet_path,
        poster_path=poster_path,
    )

    probe = probe_media(mp4_path)
    print(
        f"[{stem}] DONE in {render_info['render_seconds']}s ({render_info['avg_fps_speed']} fps) | "
        f"{probe['width']}x{probe['height']} {probe['video_codec']}/{probe['audio_codec']} | "
        f"{probe['duration_s']}s @ {probe['bitrate_kbps']} kbps | "
        f"RMS {probe['mean_volume_db']} dB / Peak {probe['max_volume_db']} dB | "
        f"asset={'PNG' if render_info['used_asset'] else 'PROCEDURAL'}"
    )

    entry = {
        "id": stem,
        "title": preset["title"],
        "style_label": preset["style_label"],
        "audio_preset": preset["audio_preset"],
        "bpm": preset["bpm"],
        "used_asset": render_info["used_asset"],
        "asset": preset.get("asset"),
        "render_seconds": render_info["render_seconds"],
        "drop_times_s": beat_grid["drop_times_s"],
        "audio_stats": beat_grid["audio_stats"],
        "probe": probe,
        "files": {
            "mp4": {"path": mp4_path.name, "size_bytes": mp4_path.stat().st_size, "sha256": sha256_file(mp4_path)},
            "wav": {"path": wav_path.name, "size_bytes": wav_path.stat().st_size, "sha256": sha256_file(wav_path)},
            "beat_grid": {"path": grid_path.name, "size_bytes": grid_path.stat().st_size, "sha256": sha256_file(grid_path)},
            "contact_sheet": {"path": sheet_path.name, "size_bytes": sheet_path.stat().st_size, "sha256": sha256_file(sheet_path)},
            "poster": {"path": poster_path.name, "size_bytes": poster_path.stat().st_size, "sha256": sha256_file(poster_path)},
        },
    }
    return entry


def write_manifest_and_sums(entries: List[Dict[str, Any]], out_dir: Path) -> None:
    manifest = {
        "studio": "Teleion Phonk Studio",
        "reel_count": len(entries),
        "reels": entries,
    }
    manifest_path = out_dir / "MANIFEST.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")

    # Write SHA256SUMS.txt covering all MP4, WAV, contact sheets, posters, and beat grids
    lines: List[str] = []
    for entry in entries:
        for key in ("mp4", "wav", "contact_sheet", "poster", "beat_grid"):
            finfo = entry["files"][key]
            lines.append(f"{finfo['sha256']}  {finfo['path']}")
    sums_path = out_dir / "SHA256SUMS.txt"
    sums_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {manifest_path} and {sums_path}")


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(description="Teleion Phonk Studio - Beat-synced Phonk Reel Renderer")
    parser.add_argument("--preset", type=Path, default=None, help="Path to a preset JSON file")
    parser.add_argument("--all", action="store_true", help="Render all presets in presets/")
    parser.add_argument("--list-presets", action="store_true", help="List available presets and exit")
    parser.add_argument("--out-dir", type=Path, default=OUT_DIR, help="Output directory (default: out/)")
    parser.add_argument("--fps", type=float, default=None, help="Override video FPS")
    parser.add_argument("--duration", type=float, default=None, help="Override duration in seconds")
    parser.add_argument("--fast-preview", action="store_true", help="Render half-res 24fps fast preview")
    parser.add_argument("--no-assets", action="store_true", help="Use procedural dark-neon geometric art")
    parser.add_argument("--landscape", action="store_true", help="Render in 16:9 (1920x1080) instead of 9:16")
    args = parser.parse_args(argv)

    if args.list_presets:
        for p in list_presets():
            data = json.loads(p.read_text(encoding="utf-8"))
            print(
                f"  {p.name:36s} | {data['bpm']:>3} BPM | {data['duration_s']:>4.1f}s | "
                f"{data['style_label']:22s} | {data['title']}"
            )
        return 0

    targets: List[Path] = []
    if args.all:
        targets = list_presets()
    elif args.preset is not None:
        targets = [args.preset]
    else:
        parser.error("Provide --preset <path>, --all, or --list-presets")

    entries: List[Dict[str, Any]] = []
    for p in targets:
        entry = render_preset(
            preset_path=p,
            out_dir=args.out_dir,
            fps_override=args.fps,
            duration_override=args.duration,
            fast_preview=args.fast_preview,
            no_assets=args.no_assets,
            landscape=args.landscape,
        )
        entries.append(entry)

    if args.all or len(entries) >= 1:
        write_manifest_and_sums(entries, args.out_dir)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
