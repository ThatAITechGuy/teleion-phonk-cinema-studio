#!/usr/bin/env python3
"""Teleion 10-Minute 1080p Hyperreal Rain-Over-Leaves & Fernwater Cinema Renderer.

Combines:
  - Live Headless Chrome ANGLE Metal WebGL2 (Three.js r185 + 26 CC0 Poly Haven PBR maps + 2 HDRIs + scanned 3D ferns/rocks)
  - 4 exact-periodic 10.0s 1920x1080 24fps Cinema Acts (Misty Dawn Macro Leaves -> Midday Creek Ripples -> Golden Forest Shower -> Twilight Bio-Rain)
  - True non-repeating 600.0-second (10:00) spatial stereo procedural rain, leaf-drop plinks, flowing brook & distant thunder soundscape (ZERO TTS!)
  - Hardware-accelerated H.264 yuv420p +faststart 10-minute 1080p master + <1.80 MiB 12s 720p GitHub preview MP4
"""

from __future__ import annotations

import argparse
import base64
import functools
import hashlib
import http.server
import json
import math
import os
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

ROOT = Path(__file__).resolve().parent
CHROME_BIN = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"


class MinimalCDP:
    """Zero-dependency pure-stdlib RFC 6455 WebSocket CDP client."""

    def __init__(self, ws_url: str):
        assert ws_url.startswith("ws://")
        rest = ws_url[5:]
        host_port, _, path = rest.partition("/")
        host, _, port_s = host_port.partition(":")
        self.sock = socket.create_connection((host, int(port_s)), timeout=30)
        key = base64.b64encode(os.urandom(16)).decode()
        req = (
            f"GET /{path} HTTP/1.1\r\n"
            f"Host: {host_port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(req.encode())
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WebSocket handshake closed")
            buf += chunk
        self._extra = buf.split(b"\r\n\r\n", 1)[1]
        self._id = 0

    def _recv_exact(self, n: int) -> bytes:
        out = bytearray()
        if self._extra:
            take = min(n, len(self._extra))
            out.extend(self._extra[:take])
            self._extra = self._extra[take:]
        while len(out) < n:
            chunk = self.sock.recv(n - len(out))
            if not chunk:
                raise RuntimeError("WebSocket closed mid-frame")
            out.extend(chunk)
        return bytes(out)

    def _send_text(self, text: str) -> None:
        data = text.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        L = len(data)
        if L < 126:
            header.append(0x80 | L)
        elif L < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack("!H", L))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack("!Q", L))
        header.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        self.sock.sendall(bytes(header) + masked)

    def _recv_frame(self) -> Optional[str]:
        while True:
            b1, b2 = self._recv_exact(2)
            opcode = b1 & 0x0F
            masked = (b2 & 0x80) != 0
            length = b2 & 0x7F
            if length == 126:
                length = struct.unpack("!H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack("!Q", self._recv_exact(8))[0]
            mask = self._recv_exact(4) if masked else b""
            payload = self._recv_exact(length)
            if masked:
                payload = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
            if opcode == 0x8:
                return None
            if opcode == 0x9:  # ping -> pong
                continue
            if opcode == 0x1:
                return payload.decode("utf-8")

    def call(self, method: str, params: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        self._id += 1
        cid = self._id
        self._send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg_s = self._recv_frame()
            if msg_s is None:
                raise RuntimeError("CDP connection closed")
            msg = json.loads(msg_s)
            if msg.get("id") == cid:
                if "error" in msg:
                    raise RuntimeError(f"CDP error {method}: {msg['error']}")
                return msg.get("result", {})

    def close(self) -> None:
        try:
            self.sock.close()
        except Exception:
            pass


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, fmt: str, *args: Any) -> None:
        pass


def start_server(directory: Path) -> tuple[http.server.ThreadingHTTPServer, int]:
    handler = functools.partial(QuietHandler, directory=str(directory))
    srv = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, port


def find_free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def launch_chrome_cdp(url: str, width: int, height: int):
    dbg_port = find_free_port()
    user_dir = tempfile.mkdtemp(prefix="teleion_cinema_chrome_")
    cmd = [
        CHROME_BIN,
        "--headless=new",
        f"--remote-debugging-port={dbg_port}",
        f"--user-data-dir={user_dir}",
        f"--window-size={width},{height}",
        "--use-gl=angle",
        "--use-angle=metal",
        "--enable-webgl",
        "--ignore-gpu-blocklist",
        "--hide-scrollbars",
        "--disable-background-timer-throttling",
        "--no-first-run",
        url,
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ws_url = None
    for _ in range(80):
        try:
            targets = json.loads(urllib.request.urlopen(f"http://127.0.0.1:{dbg_port}/json", timeout=2).read().decode())
            page = next((t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")), None)
            if page:
                ws_url = page["webSocketDebuggerUrl"]
                break
        except Exception:
            time.sleep(0.15)
    if not ws_url:
        proc.kill()
        raise RuntimeError("Chrome CDP failed to expose page target")
    cdp = MinimalCDP(ws_url)
    cdp.call("Emulation.setDeviceMetricsOverride", {"width": width, "height": height, "deviceScaleFactor": 1, "mobile": False})
    # Wait for window.__CINEMA__.isReady()
    for _ in range(150):
        res = cdp.call("Runtime.evaluate", {"expression": "Boolean(window.__CINEMA__ && window.__CINEMA__.isReady())", "returnByValue": True})
        if res.get("result", {}).get("value") is True:
            break
        time.sleep(0.15)
    cdp.call("Runtime.evaluate", {"expression": "window.__CINEMA__.setHud(false)", "returnByValue": True})
    return proc, cdp, user_dir


def synth_rain_fernwater_audio(wav_path: Path, duration_sec: float, sr: int = 48000) -> None:
    """Synthesize a rich, non-repeating spatial stereo rain-over-leaves + Fernwater brook soundscape (ZERO TTS)."""
    code = f"""
import wave, numpy as np
sr = {sr}
dur = {duration_sec}
n = int(sr * dur)
rng = np.random.default_rng(20261227)
t = np.arange(n, dtype=np.float32) / sr

# 1. Organic evolving pink-ish canopy rain stereo bed (independent L/R decorrelated filtered noise)
def pink_bed(seed_off):
    r = np.random.default_rng(2026 + seed_off)
    w = r.standard_normal(n).astype(np.float32)
    # Multi-pole smoothing approximating soft 1/f forest rain spectrum
    b1 = np.convolve(w, np.ones(5, dtype=np.float32) / 5.0, mode='same')
    b2 = np.convolve(w, np.ones(23, dtype=np.float32) / 23.0, mode='same')
    b3 = np.convolve(w, np.ones(95, dtype=np.float32) / 95.0, mode='same')
    return 0.28 * b1 + 0.42 * b2 + 0.55 * b3

rain_L = pink_bed(1)
rain_R = pink_bed(2)

# Slow natural breeze & shower intensity envelope across 4 acts
swell_L = 0.72 + 0.22 * np.sin(2*np.pi*0.017*t) + 0.10 * np.sin(2*np.pi*0.043*t + 1.1)
swell_R = 0.72 + 0.22 * np.sin(2*np.pi*0.019*t + 0.7) + 0.10 * np.sin(2*np.pi*0.039*t + 2.3)

# 2. Flowing Fernwater mountain creek low-mid water rush (strongest in Act 2, steady across all acts)
brook_raw = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(55, dtype=np.float32) / 55.0, mode='same')
brook_mod = 0.65 + 0.35 * np.sin(2*np.pi*(0.22*t + 0.12*np.sin(2*np.pi*0.05*t)))
brook = brook_raw * brook_mod * 0.48

L = rain_L * swell_L * 0.34 + brook * 0.85
R = rain_R * swell_R * 0.34 + np.roll(brook, 140) * 0.85

# 3. Stochastic stereo-panned broadleaf water-droplet plinks & creek Minnaert bubbles!
num_drops = int(dur * 6.5)  # ~6.5 crisp organic droplets/sec across full stereo canopy
drop_times = rng.uniform(0.05, max(0.2, dur - 0.15), size=num_drops)
# Plant a crisp acoustic anchor droplet right at t=0.12s (Frame-0 audio rule!)
drop_times[0] = 0.12
for dt in drop_times:
    idx = int(dt * sr)
    dlen = min(int(0.065 * sr), n - idx)
    if dlen < 32:
        continue
    td = np.arange(dlen, dtype=np.float32) / sr
    # Rising pitch bubble/droplet resonance (Minnaert physics)
    f0 = float(rng.uniform(680.0, 2200.0))
    chirp = f0 * (1.0 + 0.35 * (td / 0.065))
    env = np.exp(-td * float(rng.uniform(55.0, 115.0))) * (1.0 - np.exp(-td * 900.0))
    sig = np.sin(2.0 * np.pi * chirp * td) * env * float(rng.uniform(0.045, 0.14))
    pan = float(rng.uniform(0.15, 0.85))
    L[idx:idx+dlen] += sig * (1.0 - pan) * 1.35
    R[idx:idx+dlen] += sig * pan * 1.35

# 4. Gentle warm distant thunder swells in Acts 3 & 4 (mono-safe low frequency < 90 Hz)
if dur >= 60.0:
    for th_t in [dur * 0.56, dur * 0.72, dur * 0.86]:
        idx = int(th_t * sr)
        tlen = min(int(6.5 * sr), n - idx)
        if tlen > 1000:
            tt = np.arange(tlen, dtype=np.float32) / sr
            rumble = np.convolve(rng.standard_normal(tlen).astype(np.float32), np.ones(420, dtype=np.float32)/420.0, mode='same')
            env = np.sin(np.pi * (tt / 6.5)) ** 2 * np.exp(-tt * 0.25)
            th = rumble * env * 1.45
            L[idx:idx+tlen] += th
            R[idx:idx+tlen] += th

# Soft fade-in (0.15s) and gentle fade-out (2.0s)
fi = min(int(0.15 * sr), n)
fo = min(int(min(2.0, dur * 0.1) * sr), n)
L[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
R[:fi] *= np.linspace(0.0, 1.0, fi, dtype=np.float32)
L[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
R[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

peak = max(float(np.max(np.abs(L))), float(np.max(np.abs(R))), 1e-6)
scale = 0.72 / peak
stereo = np.stack([L * scale, R * scale], axis=1)
pcm = np.clip(stereo * 32767.0, -32767, 32767).astype(np.int16)
with wave.open({str(wav_path)!r}, 'wb') as wf:
    wf.setnchannels(2)
    wf.setsampwidth(2)
    wf.setframerate(sr)
    wf.writeframes(pcm.tobytes())
print("Synthesized stereo rain+leaf+brook WAV:", {str(wav_path)!r}, f"({{dur:.1f}}s)")
"""
    subprocess.run([shutil.which("uv") or "uv", "run", "--with", "numpy", "python3", "-c", code], check=True)


def capture_act_clip(cdp: MinimalCDP, act: int, frames: int, fps: int, out_mp4: Path, width: int, height: int) -> None:
    cdp.call("Runtime.evaluate", {"expression": f"window.__CINEMA__.setAct({act})", "returnByValue": True})
    # Warm-up 2 frames so textures/IBL settle cleanly
    for w in range(2):
        cdp.call("Runtime.evaluate", {"expression": "window.__CINEMA__.renderFrame(0.0)", "returnByValue": True})
    ff = subprocess.Popen(
        [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "image2pipe", "-vcodec", "mjpeg", "-framerate", str(fps), "-i", "-",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
            "-pix_fmt", "yuv420p", "-color_range", "tv",
            str(out_mp4),
        ],
        stdin=subprocess.PIPE,
    )
    assert ff.stdin is not None
    for f in range(frames):
        t_sec = f / float(fps)
        cdp.call("Runtime.evaluate", {"expression": f"window.__CINEMA__.renderFrame({t_sec:.6f})", "returnByValue": True})
        res = cdp.call("Page.captureScreenshot", {"format": "jpeg", "quality": 93})
        ff.stdin.write(base64.b64decode(res["data"]))
    ff.stdin.close()
    rc = ff.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed for Act {act} (rc={rc})")


def main() -> int:
    parser = argparse.ArgumentParser(description="Render 10-Minute 1080p Rain-Over-Leaves & Fernwater Hyperreal Film")
    parser.add_argument("--preview-only", action="store_true", help="Capture 4 1080p still frames + 4-act contact sheet for visual QA")
    parser.add_argument("--render-10min", action="store_true", help="Render full 600.0s (10:00) 1920x1080 24fps film + 12s 720p GitHub preview")
    parser.add_argument("--width", type=int, default=1920)
    parser.add_argument("--height", type=int, default=1080)
    parser.add_argument("--fps", type=int, default=24)
    args = parser.parse_args()

    srv, port = start_server(ROOT)
    url = f"http://127.0.0.1:{port}/Rain-Fernwater-1080p.html"
    proc, cdp, user_dir = launch_chrome_cdp(url, args.width, args.height)
    qa_dir = ROOT / "qa"
    qa_dir.mkdir(exist_ok=True)

    try:
        if args.preview_only or not args.render_10min:
            stills = []
            for act in (1, 2, 3, 4):
                cdp.call("Runtime.evaluate", {"expression": f"window.__CINEMA__.setAct({act})", "returnByValue": True})
                cdp.call("Runtime.evaluate", {"expression": "window.__CINEMA__.renderFrame(2.5)", "returnByValue": True})
                cdp.call("Runtime.evaluate", {"expression": "window.__CINEMA__.renderFrame(2.5)", "returnByValue": True})
                res = cdp.call("Page.captureScreenshot", {"format": "png"})
                out_p = qa_dir / f"act{act}_1080p.png"
                out_p.write_bytes(base64.b64decode(res["data"]))
                stats = cdp.call("Runtime.evaluate", {"expression": "window.__CINEMA__.getStats()", "returnByValue": True})["result"]["value"]
                print(f"[STILL] Act {act} -> {out_p.name} ({out_p.stat().st_size/1024:.0f} KB) stats={stats}")
                stills.append(out_p)
            # Tile 2x2 contact sheet
            subprocess.run(
                [
                    "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
                    "-i", str(stills[0]), "-i", str(stills[1]), "-i", str(stills[2]), "-i", str(stills[3]),
                    "-filter_complex", "[0:v]scale=960:540[a];[1:v]scale=960:540[b];[2:v]scale=960:540[c];[3:v]scale=960:540[d];[a][b]hstack[t];[c][d]hstack[bot];[t][bot]vstack",
                    "-q:v", "3", str(qa_dir / "rain_10min_4act_sheet.jpg"),
                ],
                check=True,
            )
            print("Saved 4-act contact sheet:", qa_dir / "rain_10min_4act_sheet.jpg")

        if args.render_10min:
            tmp = Path(tempfile.mkdtemp(prefix="teleion_10min_clips_"))
            try:
                frames_per_loop = args.fps * 10  # Exact 10.000s periodic loop (240 frames @ 24 fps)
                act_clips = []
                for act in (1, 2, 3, 4):
                    t0 = time.time()
                    clip = tmp / f"act{act}_10s.mp4"
                    capture_act_clip(cdp, act, frames_per_loop, args.fps, clip, args.width, args.height)
                    print(f"[CAPTURE] Act {act} (240 1080p frames) in {time.time()-t0:.1f}s -> {clip.stat().st_size/1e6:.2f} MB")
                    act_clips.append(clip)

                # Close Chrome before heavy FFmpeg master encode to free Metal GPU RAM
                cdp.close()
                proc.terminate()

                # 1. Synthesize TRUE NON-REPEATING 600.0s (10:00) Stereo Rain/Leaf/Brook Audio
                wav_600 = tmp / "rain_fernwater_600s.wav"
                synth_rain_fernwater_audio(wav_600, 600.0, sr=48000)

                # 2. Assemble FULL 600.0s (10:00) 1920x1080 24fps H.264 Master with 4s crossfades + subtle 35mm grain!
                # Each act looped to 153s (overlap 4s x 3 = 12s -> 153*4 - 12 = 600.0s EXACT!)
                master_mp4 = ROOT / "Rain-Over-Leaves-And-Fernwater-10min-1080p.mp4"
                t_enc = time.time()
                fc = (
                    "[0:v]setpts=PTS-STARTPTS,trim=duration=153[v0];"
                    "[1:v]setpts=PTS-STARTPTS,trim=duration=153[v1];"
                    "[2:v]setpts=PTS-STARTPTS,trim=duration=153[v2];"
                    "[3:v]setpts=PTS-STARTPTS,trim=duration=153[v3];"
                    "[v0][v1]xfade=transition=fade:duration=4:offset=149[x01];"
                    "[x01][v2]xfade=transition=fade:duration=4:offset=298[x012];"
                    "[x012][v3]xfade=transition=fade:duration=4:offset=447,noise=alls=3:allf=t+u,setsar=1:1[vout];"
                    "[4:a]loudnorm=I=-16:TP=-1.5:LRA=11[aout]"
                )
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
                        "-stream_loop", "15", "-i", str(act_clips[0]),
                        "-stream_loop", "15", "-i", str(act_clips[1]),
                        "-stream_loop", "15", "-i", str(act_clips[2]),
                        "-stream_loop", "15", "-i", str(act_clips[3]),
                        "-i", str(wav_600),
                        "-filter_complex", fc,
                        "-map", "[vout]", "-map", "[aout]",
                        "-t", "600",
                        "-c:v", "h264_videotoolbox", "-b:v", "4200k", "-maxrate", "5500k", "-bufsize", "8400k",
                        "-pix_fmt", "yuv420p", "-color_range", "tv",
                        "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-ac", "2",
                        "-movflags", "+faststart",
                        str(master_mp4),
                    ],
                    check=True,
                )
                print(f"[MASTER 10-MIN 1080p] Rendered in {time.time()-t_enc:.1f}s -> {master_mp4} ({master_mp4.stat().st_size/1e6:.2f} MB)")

                # 3. Also produce a crisp 12-second 720p (<1.80 MiB) GitHub highlight reel of all 4 acts!
                wav_12 = tmp / "rain_preview_12s.wav"
                synth_rain_fernwater_audio(wav_12, 12.0, sr=48000)
                preview_mp4 = qa_dir / "Rain-Over-Leaves-Preview.mp4"
                fc_prev = (
                    "[0:v]trim=duration=3.5,setpts=PTS-STARTPTS,scale=1280:720[p0];"
                    "[1:v]trim=duration=3.5,setpts=PTS-STARTPTS,scale=1280:720[p1];"
                    "[2:v]trim=duration=3.5,setpts=PTS-STARTPTS,scale=1280:720[p2];"
                    "[3:v]trim=duration=3.5,setpts=PTS-STARTPTS,scale=1280:720[p3];"
                    "[p0][p1]xfade=transition=fade:duration=0.6:offset=2.9[px1];"
                    "[px1][p2]xfade=transition=fade:duration=0.6:offset=5.8[px2];"
                    "[px2][p3]xfade=transition=fade:duration=0.6:offset=8.7,setsar=1:1[pvout];"
                    "[4:a]loudnorm=I=-14:TP=-1.5:LRA=11[paout]"
                )
                subprocess.run(
                    [
                        "ffmpeg", "-y", "-hide_banner", "-loglevel", "warning",
                        "-i", str(act_clips[0]), "-i", str(act_clips[1]),
                        "-i", str(act_clips[2]), "-i", str(act_clips[3]),
                        "-i", str(wav_12),
                        "-filter_complex", fc_prev,
                        "-map", "[pvout]", "-map", "[paout]",
                        "-t", "12",
                        "-c:v", "libx264", "-preset", "slow", "-crf", "26", "-maxrate", "1050k", "-bufsize", "2100k",
                        "-pix_fmt", "yuv420p", "-color_range", "tv",
                        "-c:a", "aac", "-b:a", "112k", "-ar", "48000", "-ac", "2",
                        "-movflags", "+faststart",
                        str(preview_mp4),
                    ],
                    check=True,
                )
                print(f"[GITHUB PREVIEW 12s 720p] -> {preview_mp4} ({preview_mp4.stat().st_size/1e6:.2f} MB)")
            finally:
                shutil.rmtree(tmp, ignore_errors=True)
    finally:
        cdp.close()
        try:
            proc.terminate()
        except Exception:
            pass
        srv.shutdown()
        shutil.rmtree(user_dir, ignore_errors=True)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
