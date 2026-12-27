"""Render the 12-beat camera move to a phonk cut without rewriting the Blender file."""

from argparse import ArgumentParser
from pathlib import Path
from subprocess import run
from time import monotonic

import bpy

ROOT = Path(__file__).resolve().parent
parser = ArgumentParser()
parser.add_argument("--width", type=int, default=816)
parser.add_argument("--samples", type=int, default=3)
parser.add_argument("--fps", type=int, default=24)
parser.add_argument("--cpu", action="store_true")
parser.add_argument("--resume", action="store_true")
parser.add_argument("--audio", type=Path, default=ROOT.parent.parent / "out/01_midnight_drift.wav")
args = parser.parse_args()
if not args.audio.is_file():
    parser.error(f"Missing track {args.audio}")
if args.width % 2 or min(args.width, args.fps, args.samples) < 1:
    parser.error("Use a positive even width, positive samples and a positive frame rate")
clip = 12 * 60 / 142
frames = round(clip * args.fps)
directory = ROOT / f".slider-{args.width}-{args.samples}-{args.fps}"
directory.mkdir(exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(ROOT / "Underpass.blend"))
s = bpy.context.scene
s.cycles.device = "CPU"
if not args.cpu:
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "METAL"
    prefs.refresh_devices()
    for dev in prefs.devices:
        dev.use = dev.type == "METAL"
    s.cycles.device = "GPU"
s.render.resolution_x = args.width
s.render.resolution_y = 2 * round(args.width / 2.35 / 2)
s.cycles.samples = args.samples
s.cycles.max_bounces = 4
s.cycles.diffuse_bounces = 1
s.cycles.glossy_bounces = 2
s.cycles.use_denoising = True
s.cycles.use_animated_seed = False
s.render.use_persistent_data = True
s.render.image_settings.compression = 10
s.render.image_settings.color_mode = "RGB"
started = monotonic()
for i in range(frames):
    dest = directory / f"{i:04d}.png"
    if args.resume and dest.is_file():
        continue
    key = s.frame_start + i * (s.frame_end - s.frame_start) / (frames - 1)
    s.frame_set(int(key), subframe=key - int(key))
    s.render.filepath = str(directory / "working.png")
    bpy.ops.render.render(write_still=True)
    (directory / "working.png").replace(dest)
    print(f"{i + 1} / {frames} frames, {monotonic() - started:.2f}s elapsed", flush=True)
duration = min(clip, frames / args.fps)
run(
    [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "warning",
        "-y",
        "-framerate",
        str(args.fps),
        "-i",
        str(directory / "%04d.png"),
        "-i",
        str(args.audio),
        "-af",
        f"atrim=duration={duration},volume=-2dB,afade=t=out:st={duration - 0.25}:d=0.25",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-crf",
        "16",
        "-preset",
        "slow",
        "-threads",
        "3",
        "-c:a",
        "aac",
        "-b:a",
        "320k",
        "-movflags",
        "+faststart",
        str(ROOT / "Underpass.mp4"),
    ],
    check=True,
)
for i in range(frames):
    (directory / f"{i:04d}.png").unlink()
directory.rmdir()
