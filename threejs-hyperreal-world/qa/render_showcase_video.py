#!/usr/bin/env python3
"""Real-Time Three.js Hyperreal Showcase Video Producer (Pure Stdlib + CDP + FFmpeg).

Captures 288 deterministic 1280x720 WebGL2 frames (12.0s @ 24 fps) directly from
Headless Chrome running Open.html (ANGLE Metal primary with SwiftShader fallback),
synthesizes a synced 48 kHz stereo diegetic soundscape (pure Python math + wave,
zero synthetic voice), masters audio to EBU R128 -14 LUFS / <= -1.5 dBTP, and
muxes a crisp streaming-ready H.264 MP4 (<= 1.85 MiB, yuv420p, SAR 1:1, faststart)
plus a 3-panel contact sheet (qa/showcase_strip.jpg <= 450 KB).

3-Act 12-Second Visual Script (HUD hidden):
  - Frames   0..95  (0.0-4.0s): World 1 — Macro Optical PBR Quartet with smooth
      camera orbit around the glacial ice cube & rainbow caustics, plus live
      3D Q-Octree error-refinement overlay active from 2.4s to 3.6s.
  - Frames  96..191 (4.0-8.0s): World 2 — Fernwater Flowing-River Tank Crossing
      with animated Voronoi caustics, foam wakes, scanning 120mm turret, rolling
      bogie wheels, wind-swaying ferns, and trotting red fox on the mossy bank.
  - Frames 192..287 (8.0-12.0s): World 3 — Forza Horizon Wet-Asphalt GT3 Pass
      under AI Apex-Line driving with mirror puddle reflections, glowing carbon-
      ceramic brakes, rain streaks, and a dynamic camera cut at t = 10.0s.
"""

from __future__ import annotations

import argparse
import array
import base64
import hashlib
import json
import math
import mimetypes
import os
import re
import shutil
import socket
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.request
import wave
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

QA_DIR = Path(__file__).resolve().parent
ROOT_DIR = QA_DIR.parent

WIDTH = 1280
HEIGHT = 720
FPS = 24
DURATION_S = 12.0
TOTAL_FRAMES = int(FPS * DURATION_S)  # 288
SAMPLE_RATE = 48000

MAX_MP4_BYTES = int(1.85 * 1024 * 1024)  # 1,939,865 bytes (strict <= 1.85 MiB)
MAX_STRIP_BYTES = 450 * 1024             # 450 KB

DEFAULT_MP4_PATH = QA_DIR / "ThreeJS-Hyperreal-Worlds-Showcase.mp4"
DEFAULT_STRIP_PATH = QA_DIR / "showcase_strip.jpg"

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")
mimetypes.add_type("model/gltf+json", ".gltf")
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("application/octet-stream", ".hdr")
mimetypes.add_type("application/octet-stream", ".bin")


def find_binary(name: str) -> str:
    """Locate ffmpeg/ffprobe preferring full Homebrew/system builds."""
    for candidate in (
        Path("/opt/homebrew/bin") / name,
        Path("/usr/local/bin") / name,
        Path("/usr/bin") / name,
    ):
        if candidate.is_file() and os.access(candidate, os.X_OK):
            return str(candidate)
    found = shutil.which(name)
    if found:
        return found
    local_bin = Path.home() / ".local" / "bin" / name
    if local_bin.is_file() and os.access(local_bin, os.X_OK):
        return str(local_bin)
    raise FileNotFoundError(f"Required executable '{name}' not found on PATH.")


def find_chrome_binary() -> str:
    candidates = [
        os.environ.get("CHROME_BIN", ""),
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome") or "",
        shutil.which("chromium") or "",
        shutil.which("chromium-browser") or "",
    ]
    for c in candidates:
        if c and Path(c).is_file():
            return c
    raise FileNotFoundError("Google Chrome / Chromium executable not found.")


def pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def make_static_server(root: Path) -> tuple[ThreadingHTTPServer, int]:
    resolved_root = root.resolve()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            rel = urlparse(self.path).path.lstrip("/") or "Open.html"
            target = (resolved_root / rel).resolve()
            if not target.is_file() or not target.is_relative_to(resolved_root):
                self.send_error(404)
                return
            mime = mimetypes.guess_type(target.name)[0] or "application/octet-stream"
            data = target.read_bytes()
            self.send_response(200)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, int(srv.server_port)


class SimpleCDPClient:
    """Minimal pure-stdlib RFC 6455 WebSocket client for Chrome DevTools Protocol."""

    def __init__(self, ws_url: str, timeout: float = 60.0) -> None:
        parsed = urlparse(ws_url)
        host = parsed.hostname or "127.0.0.1"
        port = parsed.port or 80
        path = parsed.path + (f"?{parsed.query}" if parsed.query else "")

        self.sock = socket.create_connection((host, port), timeout=timeout)
        self.sock.settimeout(timeout)
        self._buf = bytearray()
        self._cmd_id = 0
        self.console_errors: list[str] = []
        self.exceptions: list[str] = []

        key = base64.b64encode(os.urandom(16)).decode("ascii")
        handshake = (
            f"GET {path} HTTP/1.1\r\n"
            f"Host: {host}:{port}\r\n"
            f"Upgrade: websocket\r\n"
            f"Connection: Upgrade\r\n"
            f"Sec-WebSocket-Key: {key}\r\n"
            f"Sec-WebSocket-Version: 13\r\n\r\n"
        )
        self.sock.sendall(handshake.encode("ascii"))

        header = b""
        while b"\r\n\r\n" not in header:
            chunk = self.sock.recv(4096)
            if not chunk:
                raise RuntimeError("WebSocket handshake closed prematurely.")
            header += chunk
        head_part, rest = header.split(b"\r\n\r\n", 1)
        if b"101" not in head_part.splitlines()[0]:
            raise RuntimeError(f"WebSocket upgrade failed: {head_part!r}")
        expected_accept = base64.b64encode(
            hashlib.sha1((key + "258EAFA5-E914-47DA-95CA-C5AB0DC85B11").encode("ascii")).digest()
        ).decode("ascii")
        if expected_accept.encode("ascii") not in head_part:
            raise RuntimeError("Invalid WebSocket Sec-WebSocket-Accept header.")
        self._buf.extend(rest)

    def _recv_exact(self, n: int) -> bytes:
        while len(self._buf) < n:
            chunk = self.sock.recv(65536)
            if not chunk:
                raise RuntimeError("WebSocket closed while reading frame.")
            self._buf.extend(chunk)
        out = bytes(self._buf[:n])
        del self._buf[:n]
        return out

    def _send_text(self, text: str) -> None:
        payload = text.encode("utf-8")
        mask = os.urandom(4)
        header = bytearray([0x81])
        length = len(payload)
        if length < 126:
            header.append(0x80 | length)
        elif length < 65536:
            header.append(0x80 | 126)
            header.extend(struct.pack(">H", length))
        else:
            header.append(0x80 | 127)
            header.extend(struct.pack(">Q", length))
        header.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(payload))
        self.sock.sendall(bytes(header) + masked)

    def _recv_message(self) -> dict[str, Any]:
        chunks: list[bytes] = []
        while True:
            b0, b1 = self._recv_exact(2)
            fin = (b0 & 0x80) != 0
            opcode = b0 & 0x0F
            masked = (b1 & 0x80) != 0
            length = b1 & 0x7F
            if length == 126:
                length = struct.unpack(">H", self._recv_exact(2))[0]
            elif length == 127:
                length = struct.unpack(">Q", self._recv_exact(8))[0]
            mask_key = self._recv_exact(4) if masked else b""
            data = self._recv_exact(length)
            if masked:
                data = bytes(b ^ mask_key[i & 3] for i, b in enumerate(data))
            if opcode == 0x8:
                raise RuntimeError("WebSocket closed by Chrome.")
            if opcode == 0x9:
                self._send_pong(data)
                continue
            if opcode in (0x1, 0x0):
                chunks.append(data)
                if fin:
                    return json.loads(b"".join(chunks).decode("utf-8"))

    def _send_pong(self, data: bytes) -> None:
        mask = os.urandom(4)
        header = bytearray([0x8A, 0x80 | len(data)])
        header.extend(mask)
        masked = bytes(b ^ mask[i & 3] for i, b in enumerate(data))
        self.sock.sendall(bytes(header) + masked)

    def _handle_event(self, msg: dict[str, Any]) -> None:
        method = msg.get("method", "")
        params = msg.get("params", {})
        if method == "Runtime.consoleAPICalled":
            if params.get("type") == "error":
                args = params.get("args", [])
                txt = " ".join(str(a.get("value", a.get("description", ""))) for a in args)
                self.console_errors.append(txt)
        elif method == "Runtime.exceptionThrown":
            det = params.get("exceptionDetails", {})
            desc = det.get("exception", {}).get("description") or det.get("text", "Unknown JS exception")
            self.exceptions.append(str(desc))

    def call(self, method: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        self._cmd_id += 1
        cid = self._cmd_id
        self._send_text(json.dumps({"id": cid, "method": method, "params": params or {}}))
        while True:
            msg = self._recv_message()
            if "id" in msg:
                if msg["id"] == cid:
                    if "error" in msg:
                        raise RuntimeError(f"CDP {method} failed: {msg['error']}")
                    return msg.get("result", {})
            else:
                self._handle_event(msg)

    def evaluate(self, expression: str, await_promise: bool = False) -> Any:
        res = self.call(
            "Runtime.evaluate",
            {
                "expression": expression,
                "returnByValue": True,
                "awaitPromise": await_promise,
            },
        )
        if "exceptionDetails" in res:
            desc = res["exceptionDetails"].get("exception", {}).get("description") or res["exceptionDetails"].get("text")
            self.exceptions.append(str(desc))
            raise RuntimeError(f"JS evaluation error: {desc}")
        return res.get("result", {}).get("value")

    def close(self) -> None:
        try:
            self.sock.close()
        except OSError:
            pass


def _step_and_sync(cdp: SimpleCDPClient, dt: float, steps: int = 1) -> None:
    cdp.evaluate(
        f"""(async () => {{
            window.__HYPERREAL__.stepAndRender({dt:.8f}, {steps});
            await new Promise(r => requestAnimationFrame(r));
            return true;
        }})()""",
        await_promise=True,
    )


def capture_showcase_frames(
    frames_dir: Path,
    *,
    use_swiftshader: bool = False,
    world3_cut_mode: int = 1,
) -> dict[str, Any]:
    """Drive Open.html via Headless Chrome WebGL2 and capture 288 sequential 1280x720 PNGs."""
    chrome_bin = find_chrome_binary()
    srv, http_port = make_static_server(ROOT_DIR)
    cdp_port = pick_free_port()
    profile_dir = tempfile.mkdtemp(prefix="teleion_showcase_chrome_")

    gl_args = (
        ["--use-gl=angle", "--use-angle=swiftshader", "--enable-unsafe-swiftshader"]
        if use_swiftshader
        else ["--use-gl=angle", "--use-angle=metal"]
    )
    cmd = [
        chrome_bin,
        "--headless=new",
        *gl_args,
        "--enable-webgl",
        "--ignore-gpu-blocklist",
        "--disable-background-timer-throttling",
        "--disable-renderer-backgrounding",
        "--no-first-run",
        "--no-default-browser-check",
        f"--window-size={WIDTH},{HEIGHT}",
        f"--remote-debugging-port={cdp_port}",
        f"--user-data-dir={profile_dir}",
        "about:blank",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    cdp: SimpleCDPClient | None = None
    t_start = time.monotonic()

    try:
        ws_url = ""
        deadline = time.time() + 20.0
        while time.time() < deadline:
            try:
                with urllib.request.urlopen(f"http://127.0.0.1:{cdp_port}/json/list", timeout=2.0) as resp:
                    targets = json.loads(resp.read().decode("utf-8"))
                page_targets = [t for t in targets if t.get("type") == "page" and t.get("webSocketDebuggerUrl")]
                if page_targets:
                    ws_url = page_targets[0]["webSocketDebuggerUrl"]
                    break
            except Exception:
                time.sleep(0.2)
        if not ws_url:
            raise RuntimeError("Chrome DevTools target did not appear in time.")

        cdp = SimpleCDPClient(ws_url, timeout=90.0)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": WIDTH, "height": HEIGHT, "deviceScaleFactor": 1, "mobile": False},
        )

        url = f"http://127.0.0.1:{http_port}/Open.html?hud=0"
        cdp.call("Page.navigate", {"url": url})

        wait_until = time.time() + 45.0
        ready = False
        while time.time() < wait_until:
            state = cdp.evaluate(
                "window.__HYPERREAL__ ? {ready: window.__HYPERREAL__.ready, error: window.__HYPERREAL__.error} : null"
            )
            if state and state.get("error"):
                raise RuntimeError(f"App boot error: {state['error']}")
            if state and state.get("ready") is True:
                ready = True
                break
            time.sleep(0.2)
        if not ready:
            raise RuntimeError("Timed out waiting for window.__HYPERREAL__.ready.")

        # Disable autonomous rAF loop & hide HUD immediately (bypassing 0.28s CSS opacity fade on Frame 0)
        cdp.evaluate(
            """(() => {
                window.__HYPERREAL__.setAutoLoop(false);
                window.__HYPERREAL__.setHudVisible(false);
                for (const id of ['hudTop', 'hudBottom', 'loader']) {
                    const el = document.getElementById(id);
                    if (el) { el.style.transition = 'none'; el.style.opacity = '0'; el.style.visibility = 'hidden'; }
                }
                return true;
            })()"""
        )
        dt = 1.0 / FPS
        act_diags: dict[str, Any] = {}

        # ------------------------------------------------------------------
        # ACT 1 (Frames 0..95, 0.0-4.0s): World 1 — Macro Optical PBR Quartet
        # ------------------------------------------------------------------
        cdp.evaluate("window.__HYPERREAL__.setHeroPoseForQA(1);")
        _step_and_sync(cdp, 0.016, 1)

        # Start smooth OrbitControls camera sweep via native CDP mouse drag
        drag_x = 640.0
        drag_y = 360.0
        cdp.call(
            "Input.dispatchMouseEvent",
            {
                "type": "mousePressed",
                "x": drag_x,
                "y": drag_y,
                "button": "left",
                "buttons": 1,
                "clickCount": 1,
            },
        )

        for f in range(0, 96):
            if f > 0:
                # Smoothly orbit around glacial ice block + caustics with subtle elevation arc
                u = f / 95.0
                drag_x += 0.82
                drag_y = 360.0 + math.sin(u * math.pi) * 22.0
                cdp.call(
                    "Input.dispatchMouseEvent",
                    {
                        "type": "mouseMoved",
                        "x": drag_x,
                        "y": drag_y,
                        "button": "left",
                        "buttons": 1,
                    },
                )
            # Toggle 3D Q-Octree overlay cleanly ON at t = 2.4s (frame 58) and OFF at t = 3.6s (frame 87)
            if f == 58 or f == 87:
                cdp.evaluate("window.dispatchEvent(new KeyboardEvent('keydown', { key: 'o' }));")
            if f > 0:
                _step_and_sync(cdp, dt, 1)
            shot = cdp.call("Page.captureScreenshot", {"format": "png"})
            (frames_dir / f"frame_{f:04d}.png").write_bytes(base64.b64decode(shot["data"]))
            if f == 24:
                act_diags["act1_world1"] = cdp.evaluate("window.__HYPERREAL__.getDiagnostics()")

        cdp.call(
            "Input.dispatchMouseEvent",
            {
                "type": "mouseReleased",
                "x": drag_x,
                "y": drag_y,
                "button": "left",
                "buttons": 0,
                "clickCount": 1,
            },
        )
        print(f"Captured Act 1 (frames 0..95) in {time.monotonic() - t_start:.1f}s")

        # ------------------------------------------------------------------
        # ACT 2 (Frames 96..191, 4.0-8.0s): World 2 — Fernwater River Crossing
        # ------------------------------------------------------------------
        cdp.evaluate("window.__HYPERREAL__.setHeroPoseForQA(2);")
        _step_and_sync(cdp, dt, 1)

        # Unobstructed riverside crane orbit (frames 96..136) followed by smooth
        # elevated right-drag pan downstream (frames 137..191) so the fording MBT tank,
        # Voronoi caustics, foam wakes, and red fox remain hero-framed across all 4.0s.
        w2_x = 640.0
        w2_y = 360.0
        cdp.call(
            "Input.dispatchMouseEvent",
            {
                "type": "mousePressed",
                "x": w2_x,
                "y": w2_y,
                "button": "left",
                "buttons": 1,
                "clickCount": 1,
            },
        )

        pan_x = 640.0
        pan_y = 360.0
        for f in range(96, 192):
            if 96 < f <= 136:
                w2_x -= 0.72
                w2_y += 0.44
                cdp.call(
                    "Input.dispatchMouseEvent",
                    {
                        "type": "mouseMoved",
                        "x": w2_x,
                        "y": w2_y,
                        "button": "left",
                        "buttons": 1,
                    },
                )
                if (f - 96) % 4 == 0:
                    cdp.call(
                        "Input.dispatchMouseEvent",
                        {
                            "type": "mouseWheel",
                            "x": w2_x,
                            "y": w2_y,
                            "deltaX": 0.0,
                            "deltaY": 28.0,
                        },
                    )
                _step_and_sync(cdp, dt, 1)
            elif f == 137:
                cdp.call(
                    "Input.dispatchMouseEvent",
                    {
                        "type": "mouseReleased",
                        "x": w2_x,
                        "y": w2_y,
                        "button": "left",
                        "buttons": 0,
                        "clickCount": 1,
                    },
                )
                cdp.call(
                    "Input.dispatchMouseEvent",
                    {
                        "type": "mousePressed",
                        "x": pan_x,
                        "y": pan_y,
                        "button": "right",
                        "buttons": 2,
                        "clickCount": 1,
                    },
                )
                pan_x -= 1.85
                pan_y -= 2.45
                cdp.call(
                    "Input.dispatchMouseEvent",
                    {
                        "type": "mouseMoved",
                        "x": pan_x,
                        "y": pan_y,
                        "button": "right",
                        "buttons": 2,
                    },
                )
                _step_and_sync(cdp, dt, 1)
            elif f > 137:
                pan_x -= 1.85
                pan_y -= 2.45
                cdp.call(
                    "Input.dispatchMouseEvent",
                    {
                        "type": "mouseMoved",
                        "x": pan_x,
                        "y": pan_y,
                        "button": "right",
                        "buttons": 2,
                    },
                )
                _step_and_sync(cdp, dt, 1)
            shot = cdp.call("Page.captureScreenshot", {"format": "png"})
            (frames_dir / f"frame_{f:04d}.png").write_bytes(base64.b64decode(shot["data"]))
            if f == 132:
                act_diags["act2_world2"] = cdp.evaluate("window.__HYPERREAL__.getDiagnostics()")

        cdp.call(
            "Input.dispatchMouseEvent",
            {
                "type": "mouseReleased",
                "x": pan_x,
                "y": pan_y,
                "button": "right",
                "buttons": 0,
                "clickCount": 1,
            },
        )
        print(f"Captured Act 2 (frames 96..191) in {time.monotonic() - t_start:.1f}s")

        # ------------------------------------------------------------------
        # ACT 3 (Frames 192..287, 8.0-12.0s): World 3 — Forza Wet Mountain Pass
        # ------------------------------------------------------------------
        cdp.evaluate("window.__HYPERREAL__.setHeroPoseForQA(3);")
        _step_and_sync(cdp, dt, 1)

        for f in range(192, TOTAL_FRAMES):
            # Dynamic camera cut right on the upshift into t = 10.0s (frame 235 -> settles cleanly by frame 240)
            if f == 235:
                presses = max(1, int(world3_cut_mode))
                cdp.evaluate(
                    f"""(() => {{
                        for (let i = 0; i < {presses}; i++) {{
                            window.dispatchEvent(new KeyboardEvent('keydown', {{ key: 'c' }}));
                        }}
                        return true;
                    }})()"""
                )
            if f > 192:
                _step_and_sync(cdp, dt, 1)
            shot = cdp.call("Page.captureScreenshot", {"format": "png"})
            (frames_dir / f"frame_{f:04d}.png").write_bytes(base64.b64decode(shot["data"]))
            if f == 240:
                act_diags["act3_world3"] = cdp.evaluate("window.__HYPERREAL__.getDiagnostics()")

        print(f"Captured Act 3 (frames 192..287) in {time.monotonic() - t_start:.1f}s")

        if cdp.console_errors or cdp.exceptions:
            raise RuntimeError(
                f"Runtime JS errors during capture: console={cdp.console_errors} exceptions={cdp.exceptions}"
            )

        return {
            "backend": "swiftshader" if use_swiftshader else "angle_metal",
            "frames": TOTAL_FRAMES,
            "capture_seconds": round(time.monotonic() - t_start, 2),
            "console_errors": cdp.console_errors,
            "exceptions": cdp.exceptions,
            "acts": act_diags,
        }
    finally:
        if cdp is not None:
            cdp.close()
        proc.terminate()
        try:
            proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            proc.kill()
        srv.shutdown()
        shutil.rmtree(profile_dir, ignore_errors=True)


def synthesize_diegetic_audio(wav_path: Path) -> None:
    """Synthesize a rich 12.0s 48 kHz stereo diegetic soundscape using pure Python stdlib.

    Act 1 (0.0-4.0s): Crystalline ice transient click at t=0.08s (Frame-0 acoustic anchor),
        warm studio room resonance, subtle harmonic shimmer, and soft optical octree bloom at 2.4s.
    Act 2 (4.0-8.0s): Stereo pink-noise rushing mountain brook + Minnaert bubbling water
        ripples + mono-safe muffled diesel armor idle/ford rumble (52-78 Hz).
    Act 3 (8.0-12.0s): Wet-asphalt tire rain hiss + multi-harmonic flat-six GT3 engine
        climbing smoothly through a sequential upshift (180 -> 340 -> 240 -> 420 Hz).
    """
    n_samples = int(SAMPLE_RATE * DURATION_S)
    dt = 1.0 / SAMPLE_RATE
    two_pi = 2.0 * math.pi

    # Deterministic LCG PRNGs for independent L/R stereo noise beds
    seed_l = 0x5A17C3D1
    seed_r = 0x9E3779B9

    # Paul Kellet pink-noise filter state (L & R)
    pL0 = pL1 = pL2 = pL3 = pL4 = pL5 = pL6 = 0.0
    pR0 = pR1 = pR2 = pR3 = pR4 = pR5 = pR6 = 0.0

    # 1-pole filter states for Act 1 studio air, Act 2 brook/diesel, Act 3 rain/exhaust
    air_l = air_r = 0.0
    brook_lo_l = brook_lo_r = 0.0
    brook_hi_l = brook_hi_r = 0.0
    rain_hp_l = rain_hp_r = 0.0
    rain_lp_l = rain_lp_r = 0.0
    eng_lp = 0.0
    diesel_lp = 0.0

    # Pre-scheduled natural bubbling water droplets across Act 2 (4.0-8.0s)
    bubbles: list[tuple[float, float, float, float, float, float]] = []
    b_seed = 410921
    for _ in range(54):
        b_seed = (b_seed * 1664525 + 1013904223) & 0xFFFFFFFF
        t0 = 4.06 + (b_seed / 4294967296.0) * 3.84
        b_seed = (b_seed * 1664525 + 1013904223) & 0xFFFFFFFF
        dur = 0.026 + (b_seed / 4294967296.0) * 0.036
        b_seed = (b_seed * 1664525 + 1013904223) & 0xFFFFFFFF
        f0 = 480.0 + (b_seed / 4294967296.0) * 760.0
        b_seed = (b_seed * 1664525 + 1013904223) & 0xFFFFFFFF
        pan = (b_seed / 4294967296.0) * 2.0 - 1.0  # -1..+1
        b_seed = (b_seed * 1664525 + 1013904223) & 0xFFFFFFFF
        amp = 0.035 + (b_seed / 4294967296.0) * 0.045
        bubbles.append((t0, t0 + dur, dur, f0, pan, amp))
    bubbles.sort(key=lambda x: x[0])
    bubble_ptr = 0
    active_bubbles: list[tuple[float, float, float, float, float, float]] = []

    # Ice crystal modal resonance table: (freq_Hz, amp, decay_s, pan)
    ice_modes = (
        (1685.0, 0.24, 0.145, -0.18),
        (2420.0, 0.20, 0.115, 0.22),
        (3590.0, 0.16, 0.085, -0.12),
        (4940.0, 0.12, 0.055, 0.28),
        (6860.0, 0.08, 0.034, -0.25),
        (9120.0, 0.05, 0.020, 0.16),
    )

    # Engine phase accumulators for glitch-free continuous frequency sweeps
    eng_phase = 0.0
    diesel_phase = 0.0

    # Output interleaved 16-bit signed PCM buffer
    pcm = array.array("h", [0]) * (n_samples * 2)
    xfade = 0.045  # 45ms smooth crossfade between acts

    sin = math.sin
    cos = math.cos
    exp = math.exp
    tanh = math.tanh

    for i in range(n_samples):
        t = i * dt

        # Stereo uncorrelated white noise [-1, 1]
        seed_l = (seed_l * 1664525 + 1013904223) & 0xFFFFFFFF
        wl = (seed_l / 2147483648.0) - 1.0
        seed_r = (seed_r * 1664525 + 1013904223) & 0xFFFFFFFF
        wr = (seed_r / 2147483648.0) - 1.0

        # Stereo pink noise (Paul Kellet approximation)
        pL0 = 0.99886 * pL0 + wl * 0.0555179
        pL1 = 0.99332 * pL1 + wl * 0.0750759
        pL2 = 0.96900 * pL2 + wl * 0.1538520
        pL3 = 0.86650 * pL3 + wl * 0.3104856
        pL4 = 0.55000 * pL4 + wl * 0.5329522
        pL5 = -0.7616 * pL5 - wl * 0.0168980
        pink_l = (pL0 + pL1 + pL2 + pL3 + pL4 + pL5 + pL6 + wl * 0.5362) * 0.11
        pL6 = wl * 0.115926

        pR0 = 0.99886 * pR0 + wr * 0.0555179
        pR1 = 0.99332 * pR1 + wr * 0.0750759
        pR2 = 0.96900 * pR2 + wr * 0.1538520
        pR3 = 0.86650 * pR3 + wr * 0.3104856
        pR4 = 0.55000 * pR4 + wr * 0.5329522
        pR5 = -0.7616 * pR5 - wr * 0.0168980
        pink_r = (pR0 + pR1 + pR2 + pR3 + pR4 + pR5 + pR6 + wr * 0.5362) * 0.11
        pR6 = wr * 0.115926

        # Smooth act envelopes (crossfaded cleanly at 4.0s and 8.0s)
        w1 = 0.0
        if t < 4.0 + xfade:
            w1 = 1.0 if t <= 4.0 - xfade else 0.5 * (1.0 + cos(math.pi * (t - (4.0 - xfade)) / (2.0 * xfade)))

        w2 = 0.0
        if 4.0 - xfade < t < 8.0 + xfade:
            if t < 4.0 + xfade:
                w2 = 0.5 * (1.0 - cos(math.pi * (t - (4.0 - xfade)) / (2.0 * xfade)))
            elif t > 8.0 - xfade:
                w2 = 0.5 * (1.0 + cos(math.pi * (t - (8.0 - xfade)) / (2.0 * xfade)))
            else:
                w2 = 1.0

        w3 = 0.0
        if t > 8.0 - xfade:
            w3 = 1.0 if t >= 8.0 + xfade else 0.5 * (1.0 - cos(math.pi * (t - (8.0 - xfade)) / (2.0 * xfade)))

        out_l = 0.0
        out_r = 0.0

        # ------------------------------------------------------------------
        # ACT 1 (0.0-4.0s): Crystalline Ice Click + Warm Studio Room Resonance
        # ------------------------------------------------------------------
        if w1 > 0.0:
            # Mono-safe warm analog studio resonance (< 120 Hz centered)
            swell = 0.82 + 0.18 * sin(two_pi * 0.25 * t)
            room_low = (
                0.22 * sin(two_pi * 55.0 * t)
                + 0.14 * sin(two_pi * 82.41 * t + 0.4)
                + 0.10 * sin(two_pi * 110.0 * t + 1.1)
            ) * swell

            # Soft studio air ambience
            air_l += 0.042 * (pink_l - air_l)
            air_r += 0.042 * (pink_r - air_r)

            # Subtle optical caustic harmonic shimmer (stereo slow breath)
            shim_env = 0.65 + 0.35 * sin(two_pi * 0.38 * t)
            shim_l = (
                0.042 * sin(two_pi * 329.63 * t + 0.15 * sin(two_pi * 0.6 * t))
                + 0.032 * sin(two_pi * 493.88 * t)
                + 0.020 * sin(two_pi * 659.25 * t + 0.6)
                + 0.012 * sin(two_pi * 1318.5 * t)
            ) * shim_env
            shim_r = (
                0.042 * sin(two_pi * 329.63 * t + 0.22 + 0.15 * cos(two_pi * 0.6 * t))
                + 0.032 * sin(two_pi * 494.15 * t + 0.35)
                + 0.020 * sin(two_pi * 659.60 * t)
                + 0.012 * sin(two_pi * 1319.2 * t + 0.5)
            ) * shim_env

            # Frame-0 Acoustic Anchor: Crisp crystalline glacial ice click at t = 0.08s
            ice_l = 0.0
            ice_r = 0.0
            dt_click = t - 0.08
            if 0.0 <= dt_click < 0.85:
                att = 1.0 - exp(-dt_click / 0.0016)
                for freq, amp, tau, pan in ice_modes:
                    s_mode = sin(two_pi * freq * dt_click) * exp(-dt_click / tau) * att * amp
                    ice_l += s_mode * (1.0 - 0.35 * pan)
                    ice_r += s_mode * (1.0 + 0.35 * pan)
                if dt_click < 0.018:
                    crack = exp(-dt_click / 0.0045) * 0.24
                    ice_l += wl * crack
                    ice_r += wr * crack

            # Secondary gentle internal ice micro-crackle at t = 1.45s
            dt_crack2 = t - 1.45
            if 0.0 <= dt_crack2 < 0.22:
                att2 = 1.0 - exp(-dt_crack2 / 0.0012)
                c2 = (
                    sin(two_pi * 3120.0 * dt_crack2) * exp(-dt_crack2 / 0.038)
                    + 0.6 * sin(two_pi * 5480.0 * dt_crack2) * exp(-dt_crack2 / 0.022)
                ) * att2 * 0.12
                ice_l += c2 * 1.15
                ice_r += c2 * 0.85

            # Subtle clean glass-harmonic bloom when 3D Q-Octree engages at t = 2.40s
            dt_oct = t - 2.40
            if 0.0 <= dt_oct < 1.25:
                oct_env = (1.0 - exp(-dt_oct / 0.018)) * exp(-dt_oct / 0.42)
                oct_tone = (
                    0.075 * sin(two_pi * 880.0 * dt_oct)
                    + 0.055 * sin(two_pi * 1318.51 * dt_oct)
                    + 0.032 * sin(two_pi * 1760.0 * dt_oct)
                ) * oct_env
                ice_l += oct_tone * 0.92
                ice_r += oct_tone * 1.08

            a1_l = room_low + air_l * 0.42 + shim_l + ice_l
            a1_r = room_low + air_r * 0.42 + shim_r + ice_r
            out_l += a1_l * w1
            out_r += a1_r * w1

        # ------------------------------------------------------------------
        # ACT 2 (4.0-8.0s): Mountain Brook Rapids + Bubbles + Diesel Armor Rumble
        # ------------------------------------------------------------------
        if w2 > 0.0:
            t2 = max(0.0, t - 4.0)
            # Layered stereo mountain rapids from independent pink noise streams
            brook_lo_l += 0.085 * (pink_l - brook_lo_l)
            brook_lo_r += 0.085 * (pink_r - brook_lo_r)
            brook_hi_l += 0.32 * (pink_l - brook_hi_l)
            brook_hi_r += 0.32 * (pink_r - brook_hi_r)
            mid_l = brook_hi_l - brook_lo_l
            mid_r = brook_hi_r - brook_lo_r
            foam_l = pink_l - brook_hi_l
            foam_r = pink_r - brook_hi_r

            surge_l = 0.84 + 0.16 * sin(two_pi * 0.52 * t2 + 0.3) + 0.08 * sin(two_pi * 1.31 * t2)
            surge_r = 0.84 + 0.16 * sin(two_pi * 0.47 * t2 + 1.9) + 0.08 * cos(two_pi * 1.18 * t2)
            water_l = (brook_lo_l * 0.72 + mid_l * 1.25 + foam_l * 0.55) * surge_l
            water_r = (brook_lo_r * 0.72 + mid_r * 1.25 + foam_r * 0.55) * surge_r

            # Minnaert bubbling stream ripples
            while bubble_ptr < len(bubbles) and bubbles[bubble_ptr][0] <= t:
                active_bubbles.append(bubbles[bubble_ptr])
                bubble_ptr += 1
            if active_bubbles:
                kept = []
                bub_l = 0.0
                bub_r = 0.0
                for b in active_bubbles:
                    bt0, bt1, bdur, bf0, bpan, bamp = b
                    if t <= bt1:
                        u = (t - bt0) / bdur
                        # Rising frequency chirp typical of collapsing/oscillating water bubbles
                        inst_f = bf0 * (1.0 + 0.65 * u)
                        env = sin(math.pi * u) * exp(-2.1 * u) * bamp
                        sig = sin(two_pi * inst_f * (t - bt0)) * env
                        bub_l += sig * (0.5 - 0.42 * bpan)
                        bub_r += sig * (0.5 + 0.42 * bpan)
                        kept.append(b)
                active_bubbles = kept
                water_l += bub_l
                water_r += bub_r

            # Deep muffled V12 diesel armor idle & water-fording rumble (52-78 Hz, mono-safe!)
            diesel_f = 56.0 + 14.0 * (0.5 + 0.5 * sin(two_pi * 0.22 * t2)) + 3.5 * sin(two_pi * 0.75 * t2)
            diesel_phase += two_pi * diesel_f * dt
            if diesel_phase > two_pi:
                diesel_phase -= two_pi
            chug = 0.86 + 0.14 * sin(two_pi * 6.4 * t2)
            diesel_raw = (
                0.24 * sin(diesel_phase)
                + 0.15 * sin(diesel_phase * 1.333)
                + 0.11 * sin(diesel_phase * 2.0)
                + 0.06 * sin(diesel_phase * 3.0)
                + 0.025 * (pink_l + pink_r)
            ) * chug
            # Muffle diesel through low-pass (~190 Hz) so it sits warmly beneath the water
            diesel_lp += 0.025 * (diesel_raw - diesel_lp)

            out_l += (water_l * 0.64 + diesel_lp * 1.15) * w2
            out_r += (water_r * 0.64 + diesel_lp * 1.15) * w2

        # ------------------------------------------------------------------
        # ACT 3 (8.0-12.0s): Wet-Asphalt Rain Spray + Flat-Six GT3 Engine Revs
        # ------------------------------------------------------------------
        if w3 > 0.0:
            t3 = max(0.0, t - 8.0)

            # Wet-asphalt tire spray & rain hiss (band-shaped stereo noise)
            rain_hp_l += 0.095 * (pink_l - rain_hp_l)
            rain_hp_r += 0.095 * (pink_r - rain_hp_r)
            hiss_l = (pink_l - rain_hp_l) * 0.85 + wl * 0.055
            hiss_r = (pink_r - rain_hp_r) * 0.85 + wr * 0.055
            rain_lp_l += 0.45 * (hiss_l - rain_lp_l)
            rain_lp_r += 0.45 * (hiss_r - rain_lp_r)

            # Speed-coupled tire spray intensity + subtle stereo road contour modulation
            spray_gain = 0.46 + 0.14 * (t3 / 4.0)
            tire_l = rain_lp_l * spray_gain * (0.94 + 0.08 * sin(two_pi * 0.8 * t3))
            tire_r = rain_lp_r * spray_gain * (0.94 - 0.08 * sin(two_pi * 0.8 * t3))

            # Flat-six GT3 firing fundamental sweeping cleanly through a gear shift at t = 10.0s:
            # 8.00-9.84s: 3rd gear pull 180 -> 340 Hz
            # 9.84-10.00s: crisp 160ms sequential upshift drop 340 -> 240 Hz
            # 10.00-12.00s: 4th gear charge 240 -> 420 Hz
            throttle_cut = 1.0
            shift_pop = 0.0
            if t3 < 1.84:
                u = t3 / 1.84
                gt3_f = 180.0 + 160.0 * (u ** 0.92)
            elif t3 < 2.00:
                u = (t3 - 1.84) / 0.16
                gt3_f = 340.0 - 100.0 * (0.5 - 0.5 * cos(math.pi * u))
                throttle_cut = 0.42 + 0.58 * abs(2.0 * u - 1.0)
                if 0.03 <= (t3 - 1.84) <= 0.11:
                    shift_pop = sin(two_pi * 128.0 * t3) * exp(-((t3 - 1.89) / 0.018) ** 2) * 0.24
            else:
                u = min(1.0, (t3 - 2.00) / 2.00)
                gt3_f = 240.0 + 180.0 * (u ** 0.88)

            eng_phase += two_pi * gt3_f * dt
            if eng_phase > two_pi * 6.0:
                eng_phase -= two_pi * 6.0

            # Multi-harmonic flat-six exhaust voice + mono-safe sub-exhaust body
            sub_body = 0.19 * sin(eng_phase * 0.5)
            harm_core = (
                0.34 * sin(eng_phase)
                + 0.18 * sin(eng_phase * 1.5 + 0.3)
                + 0.22 * sin(eng_phase * 2.0 + 0.7)
                + 0.12 * sin(eng_phase * 3.0 + 1.1)
                + 0.07 * sin(eng_phase * 4.0 + 0.4)
                + 0.04 * sin(eng_phase * 5.0)
            )
            # Warm analog saturation + low-pass exhaust resonance shaping
            eng_sat = tanh(harm_core * 1.55) * 0.52 * throttle_cut
            eng_lp += 0.24 * (eng_sat - eng_lp)
            eng_mono = (sub_body * throttle_cut + eng_lp + shift_pop) * 0.58

            # Slight stereo exhaust width on upper harmonics (keeping < 120 Hz mono-safe!)
            eng_hi = (eng_sat - eng_lp) * 0.26
            out_l += (tire_l + eng_mono + eng_hi * 0.92) * w3
            out_r += (tire_r + eng_mono + eng_hi * 1.08) * w3

        # Smooth 80ms end-of-clip release fade (zero click at EOF; Frame 0 stays immediate!)
        if t > DURATION_S - 0.08:
            rel = max(0.0, (DURATION_S - t) / 0.08)
            out_l *= rel
            out_r *= rel

        # Soft safety limiter before 16-bit PCM quantization
        sl = int(max(-32767, min(32767, tanh(out_l * 1.15) * 28500.0)))
        sr = int(max(-32767, min(32767, tanh(out_r * 1.15) * 28500.0)))
        idx = i * 2
        pcm[idx] = sl
        pcm[idx + 1] = sr

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())


def master_audio_loudnorm(ffmpeg: str, raw_wav: Path, mastered_wav: Path) -> dict[str, Any]:
    """Run two-pass EBU R128 loudness normalization to -14 LUFS / <= -1.5 dBTP."""
    pass1 = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-nostdin",
            "-i",
            str(raw_wav),
            "-af",
            "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    json_blocks = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", pass1.stderr, flags=re.DOTALL)
    if not json_blocks:
        raise RuntimeError(f"loudnorm pass 1 did not emit JSON stats: {pass1.stderr[-400:]}")
    stats = json.loads(json_blocks[-1])

    af_pass2 = (
        f"loudnorm=I=-14:TP=-1.5:LRA=11:linear=true:"
        f"measured_I={stats['input_i']}:"
        f"measured_LRA={stats['input_lra']}:"
        f"measured_TP={stats['input_tp']}:"
        f"measured_thresh={stats['input_thresh']}:"
        f"offset={stats['target_offset']}:print_format=json,"
        f"alimiter=limit=-1.5dB:level=false:attack=5:release=50"
    )
    pass2 = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-nostdin",
            "-i",
            str(raw_wav),
            "-af",
            af_pass2,
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            "-c:a",
            "pcm_s16le",
            str(mastered_wav),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    blocks2 = re.findall(r"\{[^{}]*\"output_i\"[^{}]*\}", pass2.stderr, flags=re.DOTALL)
    return json.loads(blocks2[-1]) if blocks2 else stats


def encode_mp4_within_budget(
    ffmpeg: str,
    frames_dir: Path,
    mastered_wav: Path,
    out_mp4: Path,
) -> dict[str, Any]:
    """Encode 1280x720 24fps H.264 MP4 + stereo AAC strictly <= 1.85 MiB with faststart."""
    # Try crisp CRF + VBV cap ladder first; stays at native 1280x720 for zero WARN in antipattern_gate!
    ladder = [
        {"crf": 25, "maxrate": "1150k", "bufsize": "2300k", "audio_br": "128k"},
        {"crf": 26, "maxrate": "1040k", "bufsize": "2080k", "audio_br": "112k"},
        {"crf": 27, "maxrate": "960k", "bufsize": "1920k", "audio_br": "112k"},
        {"crf": 28, "maxrate": "880k", "bufsize": "1760k", "audio_br": "96k"},
    ]

    chosen: dict[str, Any] = {}
    for tier in ladder:
        cmd = [
            ffmpeg,
            "-y",
            "-nostdin",
            "-framerate",
            str(FPS),
            "-i",
            str(frames_dir / "frame_%04d.png"),
            "-i",
            str(mastered_wav),
            "-vf",
            "setsar=1:1",
            "-c:v",
            "libx264",
            "-preset",
            "slow",
            "-profile:v",
            "high",
            "-level",
            "4.0",
            "-crf",
            str(tier["crf"]),
            "-maxrate",
            str(tier["maxrate"]),
            "-bufsize",
            str(tier["bufsize"]),
            "-pix_fmt",
            "yuv420p",
            "-color_range",
            "tv",
            "-r",
            str(FPS),
            "-c:a",
            "aac",
            "-b:a",
            str(tier["audio_br"]),
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            "2",
            "-shortest",
            "-movflags",
            "+faststart",
            str(out_mp4),
        ]
        subprocess.run(cmd, capture_output=True, text=True, check=True)
        size_bytes = out_mp4.stat().st_size
        chosen = {**tier, "size_bytes": size_bytes, "size_mib": round(size_bytes / (1024 * 1024), 3)}
        print(
            f"Encoded {out_mp4.name} (CRF {tier['crf']}, maxrate {tier['maxrate']}) -> "
            f"{size_bytes:,} bytes ({chosen['size_mib']:.3f} MiB)"
        )
        if size_bytes <= MAX_MP4_BYTES:
            return chosen

    raise RuntimeError(
        f"Encoded MP4 ({out_mp4.stat().st_size:,} bytes) exceeded strict 1.85 MiB cap ({MAX_MP4_BYTES:,} bytes)."
    )


def build_contact_strip(ffmpeg: str, frames_dir: Path, out_strip: Path) -> dict[str, Any]:
    """Build 3-panel contact sheet at t=1.0s (f24), t=5.5s (f132), t=10.0s (f240) <= 450 KB."""
    f1 = frames_dir / "frame_0024.png"
    f2 = frames_dir / "frame_0132.png"
    f3 = frames_dir / "frame_0240.png"
    for fpath in (f1, f2, f3):
        if not fpath.is_file():
            raise FileNotFoundError(f"Missing frame for contact strip: {fpath}")

    for qv in (3, 4, 5, 6):
        subprocess.run(
            [
                ffmpeg,
                "-y",
                "-nostdin",
                "-i",
                str(f1),
                "-i",
                str(f2),
                "-i",
                str(f3),
                "-filter_complex",
                "[0:v]scale=640:360:flags=lanczos[a];"
                "[1:v]scale=640:360:flags=lanczos[b];"
                "[2:v]scale=640:360:flags=lanczos[c];"
                "[a][b][c]hstack=inputs=3,setsar=1:1[out]",
                "-map",
                "[out]",
                "-frames:v",
                "1",
                "-q:v",
                str(qv),
                str(out_strip),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        sz = out_strip.stat().st_size
        if sz <= MAX_STRIP_BYTES:
            return {"path": out_strip.name, "width": 1920, "height": 360, "size_bytes": sz, "q": qv}

    raise RuntimeError(f"Contact strip {out_strip.name} exceeded 450 KB ({out_strip.stat().st_size} bytes).")


def probe_media(ffprobe: str, mp4_path: Path) -> dict[str, Any]:
    raw = subprocess.check_output(
        [ffprobe, "-v", "error", "-show_format", "-show_streams", "-of", "json", str(mp4_path)],
        stderr=subprocess.STDOUT,
    )
    info = json.loads(raw.decode("utf-8", errors="replace"))
    v = next((s for s in info.get("streams", []) if s.get("codec_type") == "video"), {})
    a = next((s for s in info.get("streams", []) if s.get("codec_type") == "audio"), {})
    return {
        "duration_s": round(float(info.get("format", {}).get("duration", 0.0) or 0.0), 3),
        "bit_rate_kbps": round(float(info.get("format", {}).get("bit_rate", 0.0) or 0.0) / 1000.0, 1),
        "width": int(v.get("width", 0) or 0),
        "height": int(v.get("height", 0) or 0),
        "fps": str(v.get("avg_frame_rate") or v.get("r_frame_rate") or ""),
        "video_codec": v.get("codec_name", ""),
        "pix_fmt": v.get("pix_fmt", ""),
        "sar": v.get("sample_aspect_ratio", ""),
        "audio_codec": a.get("codec_name", ""),
        "audio_sample_rate": int(a.get("sample_rate", 0) or 0),
        "audio_channels": int(a.get("channels", 0) or 0),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Render 12s 1280x720 24fps Three.js Hyperreal Showcase MP4.")
    parser.add_argument("--out-mp4", type=Path, default=DEFAULT_MP4_PATH, help="Output MP4 path.")
    parser.add_argument("--out-strip", type=Path, default=DEFAULT_STRIP_PATH, help="Output 3-panel contact sheet JPG.")
    parser.add_argument(
        "--world3-cut-mode",
        type=int,
        default=1,
        choices=(1, 2),
        help="Camera presses at t=10.0s in World 3 (1=Wheel-Well Action, 2=Helicopter Orbit).",
    )
    parser.add_argument("--swiftshader", action="store_true", help="Force SwiftShader instead of ANGLE Metal.")
    args = parser.parse_args(argv)

    ffmpeg = find_binary("ffmpeg")
    ffprobe = find_binary("ffprobe")
    args.out_mp4.parent.mkdir(parents=True, exist_ok=True)
    args.out_strip.parent.mkdir(parents=True, exist_ok=True)

    work_dir = Path(tempfile.mkdtemp(prefix="teleion_showcase_build_"))
    frames_dir = work_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)
    raw_wav = work_dir / "soundscape_raw.wav"
    mastered_wav = work_dir / "soundscape_mastered.wav"

    try:
        try:
            capture_info = capture_showcase_frames(
                frames_dir,
                use_swiftshader=args.swiftshader,
                world3_cut_mode=args.world3_cut_mode,
            )
        except Exception as exc:
            if args.swiftshader:
                raise
            print(f"ANGLE Metal capture failed ({exc}); retrying with SwiftShader fallback...")
            capture_info = capture_showcase_frames(
                frames_dir,
                use_swiftshader=True,
                world3_cut_mode=args.world3_cut_mode,
            )

        t_aud = time.monotonic()
        synthesize_diegetic_audio(raw_wav)
        loud_stats = master_audio_loudnorm(ffmpeg, raw_wav, mastered_wav)
        print(
            f"Synthesized & mastered 12s stereo audio in {time.monotonic() - t_aud:.2f}s | "
            f"output_i={loud_stats.get('output_i')} LUFS, output_tp={loud_stats.get('output_tp')} dBTP"
        )

        encode_info = encode_mp4_within_budget(ffmpeg, frames_dir, mastered_wav, args.out_mp4)
        strip_info = build_contact_strip(ffmpeg, frames_dir, args.out_strip)
        probe_info = probe_media(ffprobe, args.out_mp4)

        summary = {
            "status": "PASS",
            "capture": capture_info,
            "audio_loudnorm": {
                "output_i": loud_stats.get("output_i"),
                "output_tp": loud_stats.get("output_tp"),
                "output_lra": loud_stats.get("output_lra"),
            },
            "encode": encode_info,
            "strip": strip_info,
            "probe": probe_info,
        }
        print(json.dumps(summary, indent=2))
        return 0
    finally:
        # Always remove temporary PNG frames & intermediate WAVs so disk stays lean
        shutil.rmtree(work_dir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
