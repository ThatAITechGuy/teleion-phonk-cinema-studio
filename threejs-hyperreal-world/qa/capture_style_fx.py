#!/usr/bin/env python3
"""Headless Chrome ANGLE Metal Visual QA & Photorealism Harness for StyleFXStudio.html.

Pure Python stdlib + Chrome DevTools Protocol (CDP) + FFmpeg contact sheet builder.
Zero hardcoded machine-local home paths.
"""

from __future__ import annotations

import base64
import hashlib
import json
import mimetypes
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
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

QA_DIR = Path(__file__).resolve().parent
STUDIO_DIR = QA_DIR.parent
REPO_ROOT = STUDIO_DIR.parent

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("application/javascript", ".mjs")
mimetypes.add_type("model/gltf+json", ".gltf")
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("application/octet-stream", ".hdr")
mimetypes.add_type("application/octet-stream", ".bin")

SHOT_SPECS: list[dict[str, Any]] = [
    {
        "file": "01_vision3_anamorphic_gt3.png",
        "scene": 2,
        "preset": "vision3_500t",
        "split": 0.0,
        "time": 2.4,
        "photoreal": True,
        "label": "01 · Vision3 500T Anamorphic Rain (Scene 2: Alpine GT3)",
    },
    {
        "file": "02_cinestill_halation_gt3.png",
        "scene": 2,
        "preset": "cinestill_800t",
        "split": 0.0,
        "time": 2.4,
        "photoreal": True,
        "label": "02 · Cinestill 800T Red Halation (Scene 2: Alpine GT3)",
    },
    {
        "file": "03_hasselblad_macro_ice.png",
        "scene": 1,
        "preset": "hasselblad_neutral",
        "split": 0.0,
        "time": 1.8,
        "photoreal": True,
        "label": "03 · Hasselblad Neutral Studio PBR (Scene 1: Macro Quartet)",
    },
    {
        "file": "04_velvia_fernwater_creek.png",
        "scene": 3,
        "preset": "velvia_50_emerald",
        "split": 0.0,
        "time": 2.8,
        "photoreal": True,
        "label": "04 · Fujifilm Velvia 50 Emerald (Scene 3: Fernwater Creek)",
    },
    {
        "file": "05_arcane_painterly_hybrid.png",
        "scene": 1,
        "preset": "arcane_hybrid",
        "split": 0.0,
        "time": 1.8,
        "photoreal": False,
        "label": "05 · Arcane Hand-Painted PBR Hybrid (Scene 1: Macro Quartet)",
    },
    {
        "file": "06_split_infrared_aerochrome.png",
        "scene": 3,
        "preset": "infrared_720nm",
        "split": 0.50,
        "time": 2.8,
        "photoreal": False,
        "label": "06 · 50/50 Wipe: RAW ACES vs Infrared 720nm Aerochrome",
    },
]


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
    """Serve STUDIO_DIR plus its explicitly linked asset roots (vendor/textures/hdri/models)."""
    allowed_roots = [root.resolve()]
    for sub in ("vendor", "textures", "hdri", "models"):
        p = root / sub
        if p.exists():
            allowed_roots.append(p.resolve())

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def do_GET(self) -> None:
            raw_rel = urlparse(self.path).path.lstrip("/") or "StyleFXStudio.html"
            rel_parts = Path(raw_rel).parts
            if any(part == ".." for part in rel_parts):
                self.send_error(403)
                return
            target = (root / raw_rel).resolve()
            if not target.is_file() or not any(target.is_relative_to(ar) for ar in allowed_roots):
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
        self.console_warnings: list[str] = []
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
                mask = os.urandom(4)
                hdr = bytearray([0x8A, 0x80 | len(data)])
                hdr.extend(mask)
                self.sock.sendall(bytes(hdr) + bytes(b ^ mask[i & 3] for i, b in enumerate(data)))
                continue
            if opcode in (0x1, 0x0):
                chunks.append(data)
                if fin:
                    return json.loads(b"".join(chunks).decode("utf-8"))

    def _handle_event(self, msg: dict[str, Any]) -> None:
        method = msg.get("method", "")
        params = msg.get("params", {})
        if method == "Runtime.consoleAPICalled":
            ctype = params.get("type", "")
            args = params.get("args", [])
            txt = " ".join(str(a.get("value", a.get("description", ""))) for a in args)
            if ctype == "error":
                self.console_errors.append(txt)
            elif ctype == "warning":
                self.console_warnings.append(txt)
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


def run_chrome_captures(use_swiftshader: bool = False) -> dict[str, Any]:
    chrome_bin = find_chrome_binary()
    srv, http_port = make_static_server(STUDIO_DIR)
    cdp_port = pick_free_port()
    profile_dir = tempfile.mkdtemp(prefix="teleion_stylefx_qa_")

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
        "--window-size=1280,720",
        f"--remote-debugging-port={cdp_port}",
        f"--user-data-dir={profile_dir}",
        "about:blank",
    ]
    proc = subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    cdp: SimpleCDPClient | None = None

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
                time.sleep(0.25)
        if not ws_url:
            raise RuntimeError("Chrome DevTools target did not appear in time.")

        cdp = SimpleCDPClient(ws_url, timeout=60.0)
        cdp.call("Page.enable")
        cdp.call("Runtime.enable")
        cdp.call(
            "Emulation.setDeviceMetricsOverride",
            {"width": 1280, "height": 720, "deviceScaleFactor": 1, "mobile": False},
        )

        url = f"http://127.0.0.1:{http_port}/StyleFXStudio.html?hud=0"
        cdp.call("Page.navigate", {"url": url})

        wait_until = time.time() + 45.0
        ready = False
        while time.time() < wait_until:
            state = cdp.evaluate(
                "window.__STYLEFX__ ? {ready: window.__STYLEFX__.isReady(), error: window.__STYLEFX__.getError()} : null"
            )
            if state and state.get("error"):
                raise RuntimeError(f"App boot error: {state['error']}")
            if state and state.get("ready") is True:
                ready = True
                break
            time.sleep(0.25)
        if not ready:
            raise RuntimeError("Timed out waiting for window.__STYLEFX__.isReady().")

        cdp.evaluate("window.__STYLEFX__.setAutoLoop(false); window.__STYLEFX__.setHud(false);")

        # Exercise all 24 presets quickly to prove zero GLSL compile/runtime errors across every mode
        all_preset_count = cdp.evaluate(
            """(() => {
                const list = window.__STYLEFX__.getPresets();
                for (const p of list) {
                  window.__STYLEFX__.setPreset(p.id);
                  window.__STYLEFX__.renderAt(2.0);
                }
                return list.length;
            })()"""
        )

        shots_meta: dict[str, Any] = {}
        for spec in SHOT_SPECS:
            cdp.evaluate(
                f"""(async () => {{
                    window.__STYLEFX__.setScene({spec['scene']});
                    window.__STYLEFX__.setPreset({json.dumps(spec['preset'])});
                    window.__STYLEFX__.setSplit({spec['split']});
                    window.__STYLEFX__.setHud(false);
                    window.__STYLEFX__.renderAt({spec['time']});
                    await new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
                    return true;
                }})()""",
                await_promise=True,
            )
            time.sleep(0.12)
            shot = cdp.call("Page.captureScreenshot", {"format": "png"})
            out_path = QA_DIR / spec["file"]
            out_path.write_bytes(base64.b64decode(shot["data"]))
            diag = cdp.evaluate("window.__STYLEFX__.getDiagnostics()")
            shots_meta[spec["file"]] = diag
            print(
                f"Captured qa/{spec['file']} ({out_path.stat().st_size // 1024} KB) | "
                f"scene={diag['scene']} preset={diag['presetId']} tris={diag['triangles']} calls={diag['calls']}"
            )

        # Verify HUD on/off toggle & split-screen interactive controls cleanly without errors
        cdp.evaluate(
            """(() => {
                window.__STYLEFX__.setHud(true);
                window.__STYLEFX__.setSplit(0.5);
                window.__STYLEFX__.renderAt(2.5);
                window.__STYLEFX__.setSplit(0.0);
                window.__STYLEFX__.setHud(false);
                return true;
            })()"""
        )

        return {
            "status": "PASS" if (not cdp.console_errors and not cdp.exceptions) else "FAIL",
            "backend": "swiftshader" if use_swiftshader else "angle_metal",
            "presets_verified": all_preset_count,
            "console_errors": cdp.console_errors,
            "console_warnings": cdp.console_warnings,
            "exceptions": cdp.exceptions,
            "shots": shots_meta,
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


def build_contact_sheet(chrome_bin: str) -> dict[str, Any]:
    """Assemble crisp 2x3 JPEG showcase contact sheet <= 650 KB using Chrome SF Pro typography + FFmpeg JPEG."""
    ffmpeg_bin = shutil.which("ffmpeg")
    if not ffmpeg_bin:
        raise FileNotFoundError("ffmpeg not found for JPEG encoding.")

    out_jpg = QA_DIR / "style_fx_6look_gallery.jpg"
    tmp_dir = Path(tempfile.mkdtemp(prefix="teleion_sheet_"))
    sheet_png = tmp_dir / "sheet.png"

    cards_html = []
    for spec in SHOT_SPECS:
        b64 = base64.b64encode((QA_DIR / spec["file"]).read_bytes()).decode("ascii")
        badge = "PHOTOREAL" if spec["photoreal"] else "STYLE / SPLIT"
        cards_html.append(
            f"""<div class="card">
              <img src="data:image/png;base64,{b64}" alt="{spec['label']}" />
              <div class="bar"><span class="lbl">{spec['label']}</span><span class="tag">{badge}</span></div>
            </div>"""
        )

    html = f"""<!DOCTYPE html>
<html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{width:1920px;height:760px;background:#0a0e14;font-family:-apple-system,BlinkMacSystemFont,"SF Pro Display","Helvetica Neue",sans-serif;overflow:hidden;padding:12px}}
.hdr{{display:flex;justify-content:space-between;align-items:baseline;padding:0 6px 8px 6px;color:#f3f7fc}}
.hdr h1{{font-size:17px;font-weight:700;letter-spacing:0.06em;text-transform:uppercase;color:#5ad4ee}}
.hdr span{{font-size:12px;color:#b8c8dc;letter-spacing:0.04em}}
.grid{{display:grid;grid-template-columns:repeat(3,1fr);gap:10px}}
.card{{position:relative;border-radius:8px;overflow:hidden;border:1px solid rgba(255,255,255,0.14);background:#0f141d;height:350px}}
.card img{{width:100%;height:100%;object-fit:cover;display:block}}
.bar{{position:absolute;left:0;right:0;bottom:0;padding:6px 10px;background:linear-gradient(180deg,rgba(8,12,18,0.0),rgba(8,12,18,0.86) 35%);display:flex;justify-content:space-between;align-items:center;gap:8px}}
.lbl{{font-size:12.5px;font-weight:700;color:#ffffff;text-shadow:0 1px 4px rgba(0,0,0,0.85)}}
.tag{{font-size:9.5px;font-weight:700;letter-spacing:0.08em;padding:2px 6px;border-radius:4px;background:rgba(90,212,238,0.22);border:1px solid rgba(90,212,238,0.5);color:#e4f9ff;white-space:nowrap}}
</style></head><body>
<div class="hdr"><h1>Teleion StyleFX Studio — Live 60 FPS WebGL2 6-Look Showcase</h1><span>Three.js r185 · Linear HDR Multi-Pass GLSL · 24 Presets · 3 Scenes · 100% Offline CC0 PBR &amp; HDRI</span></div>
<div class="grid">{"".join(cards_html)}</div>
</body></html>"""

    sheet_html = tmp_dir / "sheet.html"
    sheet_html.write_text(html, encoding="utf-8")

    try:
        subprocess.run(
            [
                chrome_bin,
                "--headless=new",
                "--disable-gpu",
                "--no-first-run",
                "--no-default-browser-check",
                "--hide-scrollbars",
                "--window-size=1920,760",
                f"--screenshot={sheet_png}",
                sheet_html.as_uri(),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        for qv in (3, 5, 7, 9):
            subprocess.run(
                [ffmpeg_bin, "-y", "-i", str(sheet_png), "-frames:v", "1", "-q:v", str(qv), str(out_jpg)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            size_kb = out_jpg.stat().st_size / 1024.0
            if size_kb <= 650.0:
                print(f"Built qa/style_fx_6look_gallery.jpg ({size_kb:.1f} KB, q={qv})")
                return {"file": "qa/style_fx_6look_gallery.jpg", "bytes": out_jpg.stat().st_size, "kb": round(size_kb, 1)}
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    return {"file": "qa/style_fx_6look_gallery.jpg", "bytes": out_jpg.stat().st_size, "kb": round(out_jpg.stat().st_size / 1024.0, 1)}


def run_photoreal_and_gates(chrome_meta: dict[str, Any], gallery_meta: dict[str, Any]) -> dict[str, Any]:
    projects_dir = Path.home() / "projects"
    eval_script = projects_dir / "teleion-photoreal-lab" / "engine" / "photoreal_setpoint_evaluator.py"
    gate_script = projects_dir / "teleion-creative-qa" / "engine" / "antipattern_gate.py"
    san_script = projects_dir / "github-teleion-publisher" / "sanitizer.py"

    # 1. Photorealism Setpoint Evaluator on the 4 photoreal captures (01, 02, 03, 04)
    photoreal_results: dict[str, Any] = {}
    scores: list[float] = []
    all_ultrareal = True
    if eval_script.is_file():
        sys.path.insert(0, str(eval_script.parent))
        import photoreal_setpoint_evaluator as pse  # type: ignore

        for spec in SHOT_SPECS:
            if not spec["photoreal"]:
                continue
            p = QA_DIR / spec["file"]
            res = pse.evaluate_image(p, label=spec["file"])
            photoreal_results[spec["file"]] = res
            scores.append(float(res["photoreal_score"]))
            if res["verdict"] != "PASS_ULTRAREAL":
                all_ultrareal = False
            print(
                f"Photoreal [{spec['file']}]: {res['photoreal_score']:.2f}/100 ({res['verdict']}) | "
                f"beta={res['natural_spectral_slope']} R2={res['spectral_fit_r2']} "
                f"lowpoly={res['lowpoly_facet_risk']} fractal={res['synthetic_fractal_risk']} aces={res['exposure_and_aces_score']}"
            )

    # 2. Cinema Antipattern Gate (--scan-code on StyleFXStudio.html & studio/)
    gate_summary: dict[str, Any] = {"status": "SKIPPED"}
    if gate_script.is_file():
        gate_out = QA_DIR / "antipattern_audit.json"
        gp = subprocess.run(
            [sys.executable, str(gate_script), "--scan-code", str(STUDIO_DIR), "--out", str(gate_out)],
            capture_output=True,
            text=True,
        )
        if gate_out.is_file():
            gdata = json.loads(gate_out.read_text(encoding="utf-8"))
            gate_summary = {
                "status": gdata.get("status"),
                "block_count": gdata.get("block_count"),
                "warn_count": gdata.get("warn_count"),
                "targets_scanned_count": gdata.get("targets_scanned_count"),
                "findings": gdata.get("findings", []),
            }
            gate_out.unlink(missing_ok=True)
        print(f"Antipattern Gate: {gate_summary.get('status')} (blocks={gate_summary.get('block_count')}, warns={gate_summary.get('warn_count')})")

    # 3. Strict Path & Secret Sanitizer (--strict-paths on STUDIO_DIR)
    san_summary: dict[str, Any] = {"status": "SKIPPED"}
    if san_script.is_file():
        sp = subprocess.run(
            [sys.executable, str(san_script), "--strict-paths", str(STUDIO_DIR), "--json"],
            capture_output=True,
            text=True,
        )
        try:
            sdata = json.loads(sp.stdout)
            san_summary = {
                "returncode": sp.returncode,
                "status": "PASS" if sp.returncode == 0 and len(sdata.get("findings", [])) == 0 else "FAIL",
                "files_scanned": sdata.get("files_scanned"),
                "files_blocked": sdata.get("files_blocked"),
                "findings_count": len(sdata.get("findings", [])),
                "findings": sdata.get("findings", []),
            }
        except json.JSONDecodeError:
            san_summary = {
                "returncode": sp.returncode,
                "status": "PASS" if sp.returncode == 0 else "FAIL",
                "findings_count": 0 if sp.returncode == 0 else -1,
            }
        print(f"Sanitizer (--strict-paths): {san_summary.get('status')} (findings={san_summary.get('findings_count')})")

    studio_html_bytes = (STUDIO_DIR / "StyleFXStudio.html").stat().st_size
    overall_ok = (
        chrome_meta["status"] == "PASS"
        and all_ultrareal
        and gate_summary.get("block_count", 1) == 0
        and gate_summary.get("warn_count", 1) == 0
        and san_summary.get("status") == "PASS"
        and gallery_meta["kb"] <= 650.0
    )

    report = {
        "project": "teleion-styles-and-effects-lexicon/studio",
        "overall_status": "PASS" if overall_ok else "NEEDS_ITERATION",
        "studio_html_bytes": studio_html_bytes,
        "studio_html_kb": round(studio_html_bytes / 1024.0, 1),
        "chrome_visual_qa": chrome_meta,
        "contact_sheet": gallery_meta,
        "photorealism": {
            "mean_score": round(sum(scores) / max(1, len(scores)), 2) if scores else 0.0,
            "all_ultrareal": all_ultrareal,
            "shots": photoreal_results,
        },
        "antipattern_gate": gate_summary,
        "sanitizer": san_summary,
    }
    (QA_DIR / "qa_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def main() -> int:
    QA_DIR.mkdir(parents=True, exist_ok=True)
    try:
        chrome_meta = run_chrome_captures(use_swiftshader=False)
    except Exception as exc:
        print(f"ANGLE Metal capture failed ({exc}), retrying with SwiftShader...")
        chrome_meta = run_chrome_captures(use_swiftshader=True)

    gallery_meta = build_contact_sheet(find_chrome_binary())
    report = run_photoreal_and_gates(chrome_meta, gallery_meta)
    print(f"\nOVERALL QA STATUS: {report['overall_status']} | Mean Photoreal: {report['photorealism']['mean_score']}/100")
    return 0 if report["overall_status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
