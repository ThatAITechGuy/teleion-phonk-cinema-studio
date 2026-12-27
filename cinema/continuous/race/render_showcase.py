#!/usr/bin/env python3
"""
Render Full Race Broadcast Prototype (45s 1080p@24fps H.264 CRF 24, yuv420p, +faststart, <35 MB)

Zero-Bad-TTS Audio Architecture (--audio-mode, default: `diegetic`):
  - `diegetic` (DEFAULT — ZERO robotic TTS):
      Pure roaring Ferrari GT3 flat-plane V8 + cross-plane NASCAR Cup V8 engine chorus
      synced to speed/RPM + wet rain & tire rooster-tail spray ambience + driving
      144 BPM Drift Phonk groove from phonk_layers/engine.py!
  - `human-wav` (optional `--narration-wav <human_voice.wav>`):
      Mixes a real recorded human narration WAV with broadcast EQ/compression and
      smooth sidechain ducking of the Phonk bed and engine chorus.
  - `engines-only`:
      Pure diegetic motorsport engine chorus + wet rain/tire spray wash (no music/voice).

Deletes all temporary directories immediately after FFmpeg mux & extracts 4 camera QA frames.
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import subprocess
import sys
import tempfile
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import TYPE_CHECKING, Sequence
from urllib.parse import urlparse

if TYPE_CHECKING:
    import numpy as np

HERE = Path(__file__).resolve().parent
CONTINUOUS = HERE.parent
CINEMA = CONTINUOUS.parent
PROJECT_ROOT = CINEMA.parent
OUT_MP4 = HERE / "Full-Race-Prototype.mp4"

WIDTH = 1920
HEIGHT = 1080
FPS = 24
DURATION = 45.0
TOTAL_FRAMES = int(round(DURATION * FPS))
SR = 48000

# Optional broadcast lower-third / human voice-over cue sheet (<= 2 lines, <= 165 WPM)
BROADCAST_CAPTION_CUES: list[tuple[float, float, str]] = [
    (0.4,  4.8,  "NIGHT RELAY GP · WET CIRCUIT\nFerrari #51 leads Cup #24 into Eau Rouge."),
    (11.2, 16.0, "ONBOARD · CUP #24\n170 MPH through heavy rooster-tail spray."),
    (20.0, 24.8, "BANKED SWEEPER BATTLE\nSide-by-side late braking on wet kerbs."),
    (29.0, 33.8, "BUS-STOP CHICANE\nCarbon rotors glow cherry-red into the apex."),
    (37.6, 43.2, "FINAL STRAIGHT SPRINT\nFerrari and NASCAR door-to-door to the flag."),
]


def export_caption_srt(srt_path: Path, cues: Sequence[tuple[float, float, str]] = BROADCAST_CAPTION_CUES) -> None:
    """Write broadcast-compliant <= 2-line SRT captions for silent-autoplay or human VO recording."""
    def _fmt(sec: float) -> str:
        ms = int(round(sec * 1000))
        h, rem = divmod(ms, 3600_000)
        m, rem = divmod(rem, 60_000)
        s, ms = divmod(rem, 1000)
        return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

    blocks = []
    for idx, (t0, t1, body) in enumerate(cues, start=1):
        blocks.append(f"{idx}\n{_fmt(t0)} --> {_fmt(t1)}\n{body}\n")
    srt_path.parent.mkdir(parents=True, exist_ok=True)
    srt_path.write_text("\n".join(blocks), encoding="utf-8")


def load_human_narration_track(
    narration_wav: Path,
    tmp_dir: Path,
    duration: float = DURATION,
    sr: int = SR,
) -> "np.ndarray":
    """Ingest and broadcast-EQ a real human narration WAV (highpass 130Hz, presence lift, -1 dBTP limiter)."""
    import numpy as np

    if not narration_wav.is_file():
        raise FileNotFoundError(f"Human narration WAV not found: {narration_wav}")

    n = int(round(duration * sr))
    vox = np.zeros((n, 2), dtype=np.float32)
    processed_wav = tmp_dir / "human_narration_48k.wav"

    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
            "-i", str(narration_wav),
            "-af", (
                "highpass=f=130,"
                "equalizer=f=2800:t=q:w=1.4:g=3.5,"
                "acompressor=threshold=-18dB:ratio=3.5:attack=8:release=140,"
                "alimiter=limit=0.89"
            ),
            "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le",
            str(processed_wav),
        ],
        check=True,
    )
    with wave.open(str(processed_wav), "rb") as wf:
        raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    processed_wav.unlink(missing_ok=True)

    length = min(len(raw), n)
    if length > 0:
        vox[:length, 0] = raw[:length]
        vox[:length, 1] = raw[:length]
        # Subtle broadcast booth stereo depth
        d = int(0.009 * sr)
        if length > d:
            vox[d:length, 1] += raw[: length - d] * 0.10
    return vox


def synthesize_engines_and_rain(duration: float = DURATION, sr: int = SR) -> "np.ndarray":
    """Synthesize Ferrari flat-plane V8 shriek + NASCAR V8 rumble + wet rain/spray wash."""
    import numpy as np
    if str(PROJECT_ROOT / "phonk_layers") not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT / "phonk_layers"))
    from engine import biquad_filter

    n = int(round(duration * sr))
    t = np.arange(n, dtype=np.float64) / sr
    rng = np.random.default_rng(5124)

    # Speed/RPM choreography mirroring the circuit straights, banked sweeper, and braking chicane
    speed_curve = (
        0.78
        + 0.16 * np.sin(2 * np.pi * t / 18.0)
        - 0.28 * np.exp(-((t - 29.8) / 2.6) ** 2)   # Bus-stop chicane heavy braking!
        + 0.12 * np.exp(-((t - 15.5) / 3.5) ** 2)   # Kemmel flat-out straight!
        + 0.14 * np.exp(-((t - 41.0) / 3.0) ** 2)   # Main straight sprint!
    )
    speed_curve = np.clip(speed_curve, 0.38, 1.04)

    # 1. Screaming Ferrari GT3 flat-plane V8 (fundamental ~ 210..440 Hz, crisp upper harmonics)
    fer_rpm = 4800.0 + 3900.0 * speed_curve + 280.0 * np.sin(t * 1.9)
    fer_f = (fer_rpm / 60.0) * 4.0  # 4 firing events per rev
    fer_ph = 2.0 * np.pi * np.cumsum(fer_f) / sr
    fer = (
        0.48 * np.sin(fer_ph)
        + 0.34 * np.sin(2.0 * fer_ph + 0.3)
        + 0.24 * np.sin(3.0 * fer_ph + 0.7)
        + 0.16 * np.sin(4.0 * fer_ph)
        + 0.08 * np.sin(0.5 * fer_ph)
    )
    fer = np.tanh(fer * 2.1).astype(np.float32)
    fer = biquad_filter(fer, "bandpass", 620.0, sr, q=0.65)

    # 2. Throaty NASCAR Cup V8 rumble (cross-plane low-mid roar)
    nsc_rpm = 4200.0 + 3400.0 * np.roll(speed_curve, int(0.4 * sr)) + 240.0 * np.cos(t * 1.5)
    nsc_f = (nsc_rpm / 60.0) * 2.0
    nsc_ph = 2.0 * np.pi * np.cumsum(nsc_f) / sr
    nsc = (
        0.52 * np.sin(nsc_ph)
        + 0.38 * np.sin(1.5 * nsc_ph + 0.5)
        + 0.28 * np.sin(2.0 * nsc_ph)
        + 0.18 * np.sin(3.0 * nsc_ph + 0.9)
    )
    nsc = np.tanh(nsc * 2.5).astype(np.float32)
    nsc = biquad_filter(nsc, "lowpass", 920.0, sr, q=0.75)

    # Dynamic stereo panning (simulates cars sweeping across apex camera & chasing)
    pan_f = 0.28 * np.sin(t * 0.45)
    pan_n = -0.30 * np.cos(t * 0.38)
    eng = np.zeros((n, 2), dtype=np.float32)
    eng[:, 0] = fer * (0.5 - pan_f * 0.4) * 0.32 + nsc * (0.5 - pan_n * 0.4) * 0.34
    eng[:, 1] = fer * (0.5 + pan_f * 0.4) * 0.32 + nsc * (0.5 + pan_n * 0.4) * 0.34

    # 3. Wet Rain & Tire Rooster-Tail Spray Wash
    raw = rng.standard_normal((n, 2)).astype(np.float32)
    rain_bed = biquad_filter(raw, "bandpass", 2400.0, sr, q=0.55) * 0.16
    spray_roar = biquad_filter(raw, "bandpass", 950.0, sr, q=0.8) * (0.15 * speed_curve[:, None].astype(np.float32))
    return (eng + rain_bed + spray_roar).astype(np.float32)


def build_race_soundtrack(
    tmp_dir: Path,
    wav_out: Path,
    *,
    audio_mode: str = "diegetic",
    narration_wav: Path | None = None,
    duration: float = DURATION,
    sr: int = SR,
) -> None:
    """Build stereo 48 kHz race soundtrack with ZERO robotic TTS."""
    import numpy as np
    if str(PROJECT_ROOT / "phonk_layers") not in sys.path:
        sys.path.insert(0, str(PROJECT_ROOT / "phonk_layers"))
    from engine import PRESETS, synthesize_multilayer

    if audio_mode not in {"diegetic", "human-wav", "engines-only"}:
        raise ValueError(f"Unsupported audio_mode '{audio_mode}'. Use: diegetic, human-wav, engines-only.")
    if audio_mode == "human-wav" and narration_wav is None:
        raise ValueError("--narration-wav <human_voice.wav> is required when --audio-mode human-wav.")

    eng_rain = synthesize_engines_and_rain(duration, sr)

    if audio_mode == "engines-only":
        print("Synthesizing pure diegetic V8/Ferrari engine chorus + wet rain/tire spray (engines-only)…", flush=True)
        mix = eng_rain * 1.05
    else:
        phonk_res = synthesize_multilayer(PRESETS["drift_tokyo"], duration_override=duration, seed=8851, sr=sr)
        phonk = phonk_res["master"]

        if audio_mode == "human-wav" and narration_wav is not None:
            print(f"Mixing real human narration ({narration_wav.name}) + V8/Ferrari engines + wet spray + Phonk groove…", flush=True)
            vox = load_human_narration_track(narration_wav, tmp_dir, duration=duration, sr=sr)
            # Smooth automatic sidechain speech-ducking on Phonk & engines under human commentary
            vox_mono = np.abs(vox[:, 0]) + np.abs(vox[:, 1])
            win = max(1, int(0.18 * sr))
            kernel = np.ones(win, dtype=np.float32) / win
            vox_env = np.convolve(vox_mono, kernel, mode="same")
            speech_active = np.clip(vox_env * 8.5, 0.0, 1.0)
            music_duck = (1.0 - 0.54 * speech_active)[:, None].astype(np.float32)
            eng_duck = (1.0 - 0.30 * speech_active)[:, None].astype(np.float32)
            mix = (
                vox * 0.90
                + eng_rain * 0.72 * eng_duck
                + phonk * 0.44 * music_duck
            )
        else:
            print("Synthesizing zero-TTS diegetic soundtrack (Ferrari/NASCAR V8 + wet spray + 144 BPM Drift Phonk)…", flush=True)
            mix = eng_rain * 0.86 + phonk * 0.56

    # Soft-knee bus glue with <= -1.0 dBTP true-peak ceiling (~0.89 linear)
    mix = np.tanh(mix * 1.08) * 0.88
    t = np.arange(mix.shape[0], dtype=np.float32) / sr
    # Fast 0.30s Frame-0 audio entry (zero dead opening silence) + clean 1.0s tail
    fade_in = np.minimum(1.0, 0.25 + 0.75 * (t / 0.30))
    fade_out = np.clip((duration - t) / 1.0, 0.0, 1.0)
    mix *= (fade_in * fade_out)[:, None]

    pcm = (np.clip(mix, -0.891, 0.891) * 32767.0).astype("<i2")
    with wave.open(str(wav_out), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


class RaceServer(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        loc = urlparse(self.path).path.lstrip("/")
        p = (CINEMA / loc).resolve()
        if not (p.is_file() and p.is_relative_to(CINEMA)):
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(p.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(p.stat().st_size))
        self.end_headers()
        with p.open("rb") as f:
            while blk := f.read(262144):
                self.wfile.write(blk)

    def do_POST(self):
        if self.path != "/frame":
            return self.send_error(404)
        length = int(self.headers.get("Content-Length", "0"))
        self.server.ff_stdin.write(self.rfile.read(length))
        self.send_response(204)
        self.end_headers()


ENCODE_JS = """async ({ fps, totalFrames }) => {
  const canvas = document.getElementById('composite')
  window.renderRange = async ([start, end]) => {
    for (let i = start; i < end; i++) {
      const t = i / fps
      const openExposure = Math.min(1.0, 0.35 + 0.65 * (t / 0.35))
      const tailFade = Math.min(1.0, (totalFrames / fps - t) / 0.9)
      const fade = Math.min(openExposure, tailFade)
      window.raceStudio.renderFrame(t, { camMode: 'auto', wet: true, fade })
      const dataUrl = canvas.toDataURL('image/jpeg', 0.93)
      const bin = atob(dataUrl.split(',')[1])
      const bytes = new Uint8Array(bin.length)
      for (let k = 0; k < bin.length; k++) bytes[k] = bin.charCodeAt(k)
      const resp = await fetch('/frame', { method: 'POST', body: bytes })
      if (!resp.ok) throw new Error('POST /frame failed ' + resp.status)
    }
    return end - start
  }
}"""


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Render 45s 1080p@24fps Night Relay GP Race Broadcast with Zero-Bad-TTS diegetic audio."
    )
    parser.add_argument(
        "--audio-mode",
        choices=("diegetic", "human-wav", "engines-only"),
        default="diegetic",
        help="Audio mix mode (default: diegetic — Ferrari/NASCAR V8 + wet spray + 144 BPM Drift Phonk, zero TTS).",
    )
    parser.add_argument(
        "--narration-wav",
        type=Path,
        default=None,
        help="Path to real recorded human commentary WAV (used with --audio-mode human-wav).",
    )
    parser.add_argument(
        "--out",
        type=Path,
        default=OUT_MP4,
        help="Output MP4 path (default: Full-Race-Prototype.mp4).",
    )
    parser.add_argument(
        "--export-captions",
        type=Path,
        default=None,
        help="Optional path to export <= 2-line broadcast SRT cue sheet.",
    )
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> None:
    args = parse_args(argv)
    if args.audio_mode == "human-wav" and args.narration_wav is None:
        raise SystemExit("Error: --narration-wav <human_voice.wav> is required when --audio-mode human-wav.")

    if args.export_captions is not None:
        export_caption_srt(args.export_captions)
        print(f"Exported broadcast SRT cue sheet -> {args.export_captions}", flush=True)

    from playwright.sync_api import sync_playwright

    out_mp4 = args.out.resolve()
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="race45_") as tmpdir:
        tmp = Path(tmpdir)
        wav_path = tmp / "race_audio.wav"

        build_race_soundtrack(
            tmp,
            wav_path,
            audio_mode=args.audio_mode,
            narration_wav=args.narration_wav,
            duration=DURATION,
            sr=SR,
        )

        ff_cmd = [
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "pipe:0",
            "-i", str(wav_path),
            "-vf", "scale=in_range=full:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-crf", "24", "-maxrate", "5200k", "-bufsize", "10400k", "-preset", "medium",
            "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-c:a", "aac", "-b:a", "128k", "-ar", str(SR),
            "-shortest", "-movflags", "+faststart",
            str(out_mp4),
        ]
        ff_proc = subprocess.Popen(ff_cmd, stdin=subprocess.PIPE)

        ThreadingHTTPServer.request_queue_size = 64
        with ThreadingHTTPServer(("127.0.0.1", 0), RaceServer) as srv:
            srv.ff_stdin = ff_proc.stdin
            url = f"http://127.0.0.1:{srv.server_port}/continuous/race/Open.html?headless=1"
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                with sync_playwright() as pw:
                    browser = pw.chromium.launch(channel="chrome", args=["--enable-gpu", "--disable-background-timer-throttling"])
                    pg = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
                    errors = []
                    pg.on("pageerror", lambda e: errors.append(str(e)))
                    pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                    pg.goto(url, wait_until="domcontentloaded")
                    status = pg.evaluate("opts => window.setupRaceStudio(opts)", {"w": WIDTH, "h": HEIGHT, "headless": True})
                    print("Race stage status:", status, flush=True)
                    pg.evaluate(ENCODE_JS, {"fps": FPS, "totalFrames": TOTAL_FRAMES})
                    block = FPS * 3
                    for start in range(0, TOTAL_FRAMES, block):
                        end = min(TOTAL_FRAMES, start + block)
                        pg.evaluate("r => window.renderRange(r)", [start, end])
                        if errors:
                            raise RuntimeError(f"Browser errors: {errors}")
                        dt = time.monotonic() - t0
                        print(f"Race broadcast rendered {end}/{TOTAL_FRAMES} frames ({end/dt:.1f} fps, {dt:.1f}s)", flush=True)
                    browser.close()
            finally:
                srv.shutdown()
                ff_proc.stdin.close()

        ret = ff_proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg exited with code {ret}")

    ffprobe_bin = "/opt/homebrew/bin/ffprobe" if Path("/opt/homebrew/bin/ffprobe").exists() else "ffprobe"
    probe = json.loads(subprocess.check_output([
        ffprobe_bin, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(out_mp4)
    ]))
    vstream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    astream = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    size_mb = out_mp4.stat().st_size / (1024 * 1024)
    pix_fmt = vstream.get("pix_fmt", "unknown")
    print(
        f"VERIFIED {out_mp4} (audio_mode={args.audio_mode}): {size_mb:.2f} MB | "
        f"{vstream['width']}x{vstream['height']} {vstream['codec_name']} {pix_fmt} "
        f"{float(probe['format']['duration']):.2f}s | audio={astream['codec_name']} {astream['sample_rate']}Hz",
        flush=True,
    )
    assert size_mb < 35.0, f"MP4 exceeded 35 MB budget: {size_mb:.2f} MB"
    assert size_mb > 2.0, f"MP4 suspiciously small (blank?): {size_mb:.2f} MB"
    assert pix_fmt == "yuv420p"

    qa_dir = HERE / "qa"
    qa_dir.mkdir(exist_ok=True)
    for label, ts in [("chase", "4.0"), ("onboard", "14.0"), ("apex", "23.0"), ("heli", "31.0")]:
        out_png = qa_dir / f"qa_{label}.png"
        subprocess.run([
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
            "-ss", ts, "-i", str(out_mp4), "-frames:v", "1", str(out_png)
        ], check=True)
        print(f"Extracted QA frame: {out_png} ({out_png.stat().st_size/1024:.0f} KB)", flush=True)


if __name__ == "__main__":
    main()
