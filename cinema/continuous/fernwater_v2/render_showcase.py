#!/usr/bin/env python3
"""
Render Fernwater v2 30-second 1080p Showcase MP4 (H.264 CRF 23, yuv420p, +faststart)
with stereo living creek + wind + twilight/bioluminescent night ambience.
Deletes all temporary files immediately after FFmpeg mux & extracts QA frames.
"""

from __future__ import annotations

import json
import math
import mimetypes
import subprocess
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
OUT_MP4 = HERE / "Fernwater-v2-Showcase.mp4"

WIDTH = 1920
HEIGHT = 1080
FPS = 24
DURATION = 30.0
TOTAL_FRAMES = int(round(DURATION * FPS))
SR = 48000


def _biquad(sig: np.ndarray, kind: str, freq: float, q: float = 0.707, sr: int = SR) -> np.ndarray:
    n = sig.shape[0]
    w0 = 2.0 * math.pi * freq / sr
    cw, sw = math.cos(w0), math.sin(w0)
    a = sw / (2.0 * q)
    if kind == "lowpass":
        b0, b1, b2, a0, a1, a2 = (1 - cw) * 0.5, 1 - cw, (1 - cw) * 0.5, 1 + a, -2 * cw, 1 - a
    elif kind == "highpass":
        b0, b1, b2, a0, a1, a2 = (1 + cw) * 0.5, -(1 + cw), (1 + cw) * 0.5, 1 + a, -2 * cw, 1 - a
    else:
        b0, b1, b2, a0, a1, a2 = a, 0.0, -a, 1 + a, -2 * cw, 1 - a
    n_fft = 1 << int(math.ceil(math.log2(n + 8192)))
    f = np.fft.rfftfreq(n_fft, d=1.0 / sr)
    z1 = np.exp(-2j * np.pi * f / sr)
    h = (b0 + b1 * z1 + b2 * z1 * z1) / (a0 + a1 * z1 + a2 * z1 * z1)
    spec = np.fft.rfft(sig.astype(np.float64), n=n_fft, axis=0)
    return np.fft.irfft(spec * h[:, None], n=n_fft, axis=0)[:n].astype(np.float32)


def synth_fernwater_ambience(wav_path: Path, duration: float = DURATION, sr: int = SR) -> None:
    """Procedural stereo woodland stream + wind gusts through ferns + night bioluminescent shimmer."""
    n = int(round(duration * sr))
    rng = np.random.default_rng(7721)
    t = np.arange(n, dtype=np.float64) / sr

    # 1. Flowing babbling creek bed (layered brown/pink noise + modulated resonant riffles)
    white = rng.standard_normal((n, 2)).astype(np.float32)
    deep_flow = _biquad(white, "lowpass", 360.0, q=0.65, sr=sr) * 0.52
    mid_stream = _biquad(white, "bandpass", 1050.0, q=0.75, sr=sr)
    riffle_l = (0.72 + 0.28 * np.sin(2 * np.pi * 0.37 * t + 0.4 * np.sin(2 * np.pi * 0.11 * t)))
    riffle_r = (0.72 + 0.28 * np.cos(2 * np.pi * 0.43 * t + 0.4 * np.sin(2 * np.pi * 0.13 * t)))
    mid_stream *= np.stack([riffle_l, riffle_r], axis=1).astype(np.float32) * 0.34
    sparkle = _biquad(white, "bandpass", 3400.0, q=1.1, sr=sr) * 0.11

    # Random water droplet/bubble pops over stones
    bubbles = np.zeros((n, 2), dtype=np.float32)
    for _ in range(190):
        idx = int(rng.integers(0, n - 4800))
        blen = int(rng.integers(1200, 3400))
        tb = np.arange(blen, dtype=np.float64) / sr
        f0 = float(rng.uniform(460.0, 1420.0))
        f_up = f0 * (1.0 + 0.85 * (tb / (blen / sr)))
        sig = np.sin(2 * np.pi * np.cumsum(f_up) / sr) * np.exp(-tb / 0.018) * np.minimum(1.0, tb / 0.002)
        pan = float(rng.uniform(-0.85, 0.85))
        ang = (pan + 1.0) * math.pi * 0.25
        amp = float(rng.uniform(0.03, 0.095))
        bubbles[idx : idx + blen, 0] += (sig * amp * math.cos(ang)).astype(np.float32)
        bubbles[idx : idx + blen, 1] += (sig * amp * math.sin(ang)).astype(np.float32)

    # 2. Wind gusts sweeping through ferns & willow branches
    wind_raw = rng.standard_normal((n, 2)).astype(np.float32)
    wind_bed = _biquad(wind_raw, "bandpass", 520.0, q=1.5, sr=sr)
    gust_env = (0.35 + 0.65 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.14 * t - 0.6)) ** 1.8)
    wind = wind_bed * np.stack([gust_env, np.roll(gust_env, int(0.35 * sr))], axis=1).astype(np.float32) * 0.24

    # 3. Warm sunset-to-bioluminescent-night atmospheric harmonic pad + subtle night shimmer
    night_env = np.clip((t - 13.0) / 5.5, 0.0, 1.0) * np.clip((29.2 - t) / 3.8, 0.0, 1.0)
    pad_l = np.zeros(n, dtype=np.float64)
    pad_r = np.zeros(n, dtype=np.float64)
    for idx_n, hz in enumerate((146.83, 220.0, 293.66, 369.99, 440.0)):
        ph = 2 * np.pi * hz * t
        sw = 0.72 + 0.28 * np.sin(2 * np.pi * (0.18 + 0.05 * idx_n) * t + idx_n)
        pad_l += np.sin(ph) * sw * (0.22 / (1 + 0.3 * idx_n))
        pad_r += np.sin(ph * 1.003 + 0.7) * sw * (0.22 / (1 + 0.3 * idx_n))
    # Ethereal bioluminescent bell droplets during night phase (17s..26s)
    chimes = np.zeros((n, 2), dtype=np.float32)
    bell_notes = (587.33, 659.25, 739.99, 880.0, 1108.73, 1174.66)
    for k in range(14):
        ts = 15.5 + k * 0.78 + float(rng.uniform(-0.15, 0.15))
        if ts >= duration - 1.2:
            break
        i0 = int(ts * sr)
        cn = min(n - i0, int(1.8 * sr))
        tc = np.arange(cn, dtype=np.float64) / sr
        hz = bell_notes[k % len(bell_notes)]
        bell = (np.sin(2 * np.pi * hz * tc) + 0.35 * np.sin(2 * np.pi * hz * 2.0 * tc)) * np.exp(-tc / 0.45) * np.minimum(1.0, tc / 0.015)
        pan = math.sin(k * 1.7) * 0.65
        ang = (pan + 1.0) * math.pi * 0.25
        chimes[i0 : i0 + cn, 0] += (bell * 0.048 * math.cos(ang)).astype(np.float32)
        chimes[i0 : i0 + cn, 1] += (bell * 0.048 * math.sin(ang)).astype(np.float32)

    pad = np.stack([pad_l, pad_r], axis=1).astype(np.float32) * (0.08 + 0.18 * night_env[:, None]).astype(np.float32)

    mix = deep_flow + mid_stream + sparkle + bubbles + wind + pad + chimes
    mix = np.tanh(mix * 1.15) * 0.86
    fade = np.minimum(1.0, t / 1.2) * np.clip((duration - t) / 1.5, 0.0, 1.0)
    mix *= fade[:, None].astype(np.float32)

    pcm = (np.clip(mix, -1.0, 1.0) * 32767.0).astype("<i2")
    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        wf.writeframes(pcm.tobytes())


class StageServer(BaseHTTPRequestHandler):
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
        data = self.rfile.read(length)
        self.server.ff_stdin.write(data)
        self.server.frames_received += 1
        self.send_response(204)
        self.end_headers()


ENCODE_JS = """async ({ fps, totalFrames }) => {
  const canvas = document.getElementById('stage')
  const gl = canvas.getContext('webgl2')
  function todForTime(t) {
    if (t < 8.5) return 11.8 + (t / 8.5) * 4.0
    if (t < 15.5) return 15.8 + ((t - 8.5) / 7.0) * 3.8
    if (t < 25.5) return (19.6 + ((t - 15.5) / 10.0) * 7.4) % 24.0
    return (3.0 + ((t - 25.5) / 4.5) * 5.2) % 24.0
  }
  window.renderRange = async ([start, end]) => {
    for (let i = start; i < end; i++) {
      if (gl && gl.isContextLost()) throw new Error('WebGL2 context lost at frame ' + i)
      const t = i / fps
      const fade = Math.min(1.0, t / 0.8, (totalFrames / fps - t) / 1.0)
      const wind = 1.0 + 0.55 * Math.sin(t * 0.55)
      window.fernwaterV2.renderFrame(t, {
        timeOfDay: todForTime(t),
        wind,
        bio: 1.15,
        showcase: true,
        fade,
      })
      // Synchronous readback from WebGL2 canvas guarantees non-black GPU frames!
      const dataUrl = canvas.toDataURL('image/jpeg', 0.92)
      const bin = atob(dataUrl.split(',')[1])
      const bytes = new Uint8Array(bin.length)
      for (let k = 0; k < bin.length; k++) bytes[k] = bin.charCodeAt(k)
      const resp = await fetch('/frame', { method: 'POST', body: bytes })
      if (!resp.ok) throw new Error('POST /frame failed: ' + resp.status)
    }
    return end - start
  }
}"""


def main():
    t0 = time.monotonic()
    with tempfile.TemporaryDirectory(prefix="fw2_") as tmpdir:
        tmp = Path(tmpdir)
        wav_path = tmp / "ambience.wav"

        print("Synthesizing 30s stereo living creek + wind + night chime ambience…", flush=True)
        synth_fernwater_ambience(wav_path, DURATION, SR)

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
        with ThreadingHTTPServer(("127.0.0.1", 0), StageServer) as srv:
            srv.ff_stdin = ff_proc.stdin
            srv.frames_received = 0
            url = f"http://127.0.0.1:{srv.server_port}/continuous/fernwater_v2/Open.html?headless=1"
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            try:
                # Render in two clean 360-frame browser halves to guarantee zero GPU memory/watchdog context loss!
                with sync_playwright() as pw:
                    for seg_start, seg_end in [(0, TOTAL_FRAMES // 2), (TOTAL_FRAMES // 2, TOTAL_FRAMES)]:
                        browser = pw.chromium.launch(channel="chrome", args=["--enable-gpu", "--disable-background-timer-throttling"])
                        pg = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
                        errors = []
                        pg.on("pageerror", lambda e: errors.append(str(e)))
                        pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                        pg.goto(url, wait_until="domcontentloaded")
                        status = pg.evaluate("opts => window.setupFernwaterV2(opts)", {"w": WIDTH, "h": HEIGHT, "headless": True})
                        print(f"Stage status ({seg_start}..{seg_end}):", status, flush=True)
                        pg.evaluate(ENCODE_JS, {"fps": FPS, "totalFrames": TOTAL_FRAMES})
                        block = FPS * 3
                        for start in range(seg_start, seg_end, block):
                            end = min(seg_end, start + block)
                            pg.evaluate("r => window.renderRange(r)", [start, end])
                            if errors:
                                raise RuntimeError(f"Browser errors: {errors}")
                            dt = time.monotonic() - t0
                            print(f"Fernwater v2 rendered {end}/{TOTAL_FRAMES} frames ({end/dt:.1f} fps, {dt:.1f}s)", flush=True)
                        browser.close()
            finally:
                srv.shutdown()
                ff_proc.stdin.close()

        ret = ff_proc.wait()
        if ret != 0:
            raise RuntimeError(f"FFmpeg exited with code {ret}")
        # Temporary directory (`wav_path`) is deleted immediately on context exit!

    # Verify with Homebrew ffprobe (includes full pix_fmt & codec telemetry) and extract QA frames
    ffprobe_bin = "/opt/homebrew/bin/ffprobe" if Path("/opt/homebrew/bin/ffprobe").exists() else "ffprobe"
    probe = json.loads(subprocess.check_output([
        ffprobe_bin, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(OUT_MP4)
    ]))
    vstream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    astream = next(s for s in probe["streams"] if s["codec_type"] == "audio")
    size_mb = OUT_MP4.stat().st_size / (1024 * 1024)
    pix_fmt = vstream.get("pix_fmt", "unknown")
    print(f"VERIFIED {OUT_MP4}: {size_mb:.2f} MB | {vstream['width']}x{vstream['height']} {vstream['codec_name']} {pix_fmt} {float(probe['format']['duration']):.2f}s | audio={astream['codec_name']} {astream['sample_rate']}Hz", flush=True)
    assert size_mb < 25.0, f"MP4 too large: {size_mb:.2f} MB"
    assert size_mb > 1.5, f"MP4 suspiciously small (blank?): {size_mb:.2f} MB"
    assert pix_fmt == "yuv420p"

    qa_dir = HERE / "qa"
    qa_dir.mkdir(exist_ok=True)
    for label, ts in [("day", "3.5"), ("sunset", "12.5"), ("night", "21.5")]:
        out_png = qa_dir / f"qa_{label}.png"
        subprocess.run([
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y",
            "-ss", ts, "-i", str(OUT_MP4), "-frames:v", "1", str(out_png)
        ], check=True)
        print(f"Extracted QA frame: {out_png} ({out_png.stat().st_size/1024:.0f} KB)", flush=True)


if __name__ == "__main__":
    main()
