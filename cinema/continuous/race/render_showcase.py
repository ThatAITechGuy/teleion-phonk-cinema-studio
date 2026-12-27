#!/usr/bin/env python3
"""
Render Full Race Broadcast Prototype (45s 1080p@24fps H.264 CRF 23, yuv420p, +faststart, <35 MB)
mixing:
  - Timed British motorsport race commentary synthesized cleanly via macOS `say`
  - Procedural Ferrari GT3 flat-plane V8 + NASCAR V8 engine chorus synced to speed/RPM
  - Wet rain & tire rooster-tail spray ambience
  - Driving 144 BPM Drift Phonk groove from phonk_layers/engine.py (ducked cleanly under speech!)
Deletes all temporary directories immediately after FFmpeg mux & extracts 4 camera QA frames.
"""

from __future__ import annotations

import json
import math
import mimetypes
import subprocess
import sys
import tempfile
import threading
import time
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

import numpy as np
from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
CONTINUOUS = HERE.parent
CINEMA = CONTINUOUS.parent
PROJECT_ROOT = CINEMA.parent
OUT_MP4 = HERE / "Full-Race-Prototype.mp4"

sys.path.insert(0, str(PROJECT_ROOT / "phonk_layers"))
from engine import PRESETS, synthesize_multilayer, biquad_filter  # noqa: E402

WIDTH = 1920
HEIGHT = 1080
FPS = 24
DURATION = 45.0
TOTAL_FRAMES = int(round(DURATION * FPS))
SR = 48000


COMMENTARY_LINES = [
    (0.7,  "Lights out at the Night Relay Grand Prix! Rossi in the red fifty-one Ferrari leads Miller's twenty-four Cup car down into rain-soaked Eau Rouge!"),
    (11.2, "Riding onboard with Miller now — zero visibility in that rooster tail of spray climbing Raidillon at one hundred and seventy miles an hour!"),
    (20.0, "Miller pulls out of the slipstream! Side by side with the Ferrari into the banked sweeper, brave late braking on the wet painted kerb!"),
    (29.0, "Look at those carbon rotors glowing cherry red into the bus-stop chicane as Rossi fights back on the inside line!"),
    (37.6, "Out of the final hairpin onto the wet main straight — Ferrari and NASCAR door to door in a thunderous sprint to the checkered flag!"),
]


def synthesize_commentary_track(tmp_dir: Path, duration: float = DURATION, sr: int = SR) -> np.ndarray:
    """Synthesize broadcast-EQ'd commentary lines using macOS `say` (Daniel UK)."""
    n = int(round(duration * sr))
    vox = np.zeros((n, 2), dtype=np.float32)

    for idx, (start_s, text) in enumerate(COMMENTARY_LINES):
        aiff = tmp_dir / f"comm_{idx}.aiff"
        wav = tmp_dir / f"comm_{idx}.wav"
        subprocess.run(
            ["say", "-v", "Daniel (English (UK))", "-r", "188", "-o", str(aiff), text],
            check=True,
        )
        # Convert to 48 kHz mono WAV with crisp broadcast commentary voice EQ & compression
        subprocess.run([
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
            "-i", str(aiff),
            "-af", "highpass=f=130,equalizer=f=2800:t=q:w=1.4:g=4.5,acompressor=threshold=-18dB:ratio=4:attack=5:release=60,alimiter=limit=0.92",
            "-ar", str(sr), "-ac", "1", "-c:a", "pcm_s16le",
            str(wav),
        ], check=True)
        with wave.open(str(wav), "rb") as wf:
            raw = np.frombuffer(wf.readframes(wf.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
        i0 = int(round(start_s * sr))
        length = min(len(raw), n - i0)
        if length > 0:
            # Slight stereo room presence (center-locked announcer)
            vox[i0 : i0 + length, 0] += raw[:length]
            vox[i0 : i0 + length, 1] += raw[:length]
            d = int(0.011 * sr)
            if length > d:
                vox[i0 + d : i0 + length, 1] += raw[: length - d] * 0.14
        aiff.unlink(missing_ok=True)
        wav.unlink(missing_ok=True)
    return vox


def synthesize_engines_and_rain(duration: float = DURATION, sr: int = SR) -> np.ndarray:
    """Synthesize Ferrari flat-plane V8 shriek + NASCAR V8 rumble + wet rain/spray wash."""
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
    eng[:, 0] = fer * (0.5 - pan_f * 0.4) * 0.28 + nsc * (0.5 - pan_n * 0.4) * 0.30
    eng[:, 1] = fer * (0.5 + pan_f * 0.4) * 0.28 + nsc * (0.5 + pan_n * 0.4) * 0.30

    # 3. Wet Rain & Tire Rooster-Tail Spray Wash
    raw = rng.standard_normal((n, 2)).astype(np.float32)
    rain_bed = biquad_filter(raw, "bandpass", 2400.0, sr, q=0.55) * 0.16
    spray_roar = biquad_filter(raw, "bandpass", 950.0, sr, q=0.8) * (0.14 * speed_curve[:, None].astype(np.float32))
    return (eng + rain_bed + spray_roar).astype(np.float32)


def build_race_soundtrack(tmp_dir: Path, wav_out: Path) -> None:
    print("Synthesizing race commentary (macOS Daniel UK) + V8/Ferrari engines + wet spray + Phonk groove…", flush=True)
    vox = synthesize_commentary_track(tmp_dir, DURATION, SR)
    eng_rain = synthesize_engines_and_rain(DURATION, SR)

    # Synthesize 45s driving Drift Phonk bed (slightly tighter low-mid so commentary cuts through!)
    phonk_res = synthesize_multilayer(PRESETS["drift_tokyo"], duration_override=DURATION, seed=8851, sr=SR)
    phonk = phonk_res["master"]

    # Smooth automatic speech-ducking envelope on Phonk music & engine bed whenever announcer speaks
    vox_mono = np.abs(vox[:, 0]) + np.abs(vox[:, 1])
    win = int(0.18 * SR)
    kernel = np.ones(win, dtype=np.float32) / win
    vox_env = np.convolve(vox_mono, kernel, mode="same")
    speech_active = np.clip(vox_env * 8.5, 0.0, 1.0)
    music_duck = (1.0 - 0.56 * speech_active)[:, None].astype(np.float32)
    eng_duck = (1.0 - 0.32 * speech_active)[:, None].astype(np.float32)

    mix = (
        vox * 0.92
        + eng_rain * 0.72 * eng_duck
        + phonk * 0.44 * music_duck
    )
    mix = np.tanh(mix * 1.12) * 0.92
    t = np.arange(mix.shape[0], dtype=np.float32) / SR
    fade = np.minimum(1.0, t / 0.8) * np.clip((DURATION - t) / 1.2, 0.0, 1.0)
    mix *= fade[:, None]

    pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(wav_out), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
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
      const fade = Math.min(1.0, t / 0.7, (totalFrames / fps - t) / 1.0)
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


def main():
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="race45_") as tmpdir:
        tmp = Path(tmpdir)
        wav_path = tmp / "race_audio.wav"

        build_race_soundtrack(tmp, wav_path)

        ff_cmd = [
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(FPS), "-i", "pipe:0",
            "-i", str(wav_path),
            "-vf", "scale=in_range=full:out_range=tv,format=yuv420p",
            "-c:v", "libx264", "-crf", "24", "-maxrate", "5200k", "-bufsize", "10400k", "-preset", "medium",
            "-pix_fmt", "yuv420p", "-color_range", "tv",
            "-c:a", "aac", "-b:a", "128k", "-ar", str(SR),
            "-shortest", "-movflags", "+faststart",
            str(OUT_MP4),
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
        # All temp files deleted automatically on exit of TemporaryDirectory!

    ffprobe_bin = "/opt/homebrew/bin/ffprobe" if Path("/opt/homebrew/bin/ffprobe").exists() else "ffprobe"
    probe = json.loads(subprocess.check_output([
        ffprobe_bin, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(OUT_MP4)
    ]))
    vstream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    astream = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    pix_fmt = vstream.get("pix_fmt", "unknown")
    print(f"VERIFIED {OUT_MP4}: {size_mb:.2f} MB | {vstream['width']}x{vstream['height']} {vstream['codec_name']} {pix_fmt} {float(probe['format']['duration']):.2f}s | audio={astream['codec_name']} {astream['sample_rate']}Hz", flush=True)
    assert size_mb < 35.0, f"MP4 exceeded 35 MB budget: {size_mb:.2f} MB"
    assert size_mb > 2.0, f"MP4 suspiciously small (blank?): {size_mb:.2f} MB"
    assert pix_fmt == "yuv420p"

    qa_dir = HERE / "qa"
    qa_dir.mkdir(exist_ok=True)
    for label, ts in [("chase", "4.0"), ("onboard", "14.0"), ("apex", "23.0"), ("heli", "31.0")]:
        out_png = qa_dir / f"qa_{label}.png"
        subprocess.run([
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
            "-ss", ts, "-i", str(OUT_MP4), "-frames:v", "1", str(out_png)
        ], check=True)
        print(f"Extracted QA frame: {out_png} ({out_png.stat().st_size/1024:.0f} KB)", flush=True)


if __name__ == "__main__":
    main()
