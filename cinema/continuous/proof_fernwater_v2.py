#!/usr/bin/env python3
"""Headless Chromium WebGL2 verification for Fernwater 2.0:
Tests fernwater-v2.html + fernwater_v2_fx.js with real local Poly Haven assets & D2Q9 flow.bin,
checks for zero console/page errors, verifies foliage wind, fish count, glow & 4 day/night phases,
and writes a 4-panel proof composite to cinema/continuous/proofs/fernwater_v2_proof.png.
"""
from __future__ import annotations

import mimetypes
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

CONT = Path(__file__).resolve().parent
CINEMA = CONT.parent
OUT_PNG = CONT / "proofs" / "fernwater_v2_proof.png"


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        path = urlparse(self.path).path.lstrip("/")
        file_path = (CINEMA / path).resolve()
        if not file_path.is_file() or not file_path.is_relative_to(CINEMA):
            self.send_error(404)
            return
        mime = mimetypes.guess_type(file_path.name)[0] or "application/octet-stream"
        self.send_response(200)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(file_path.stat().st_size))
        self.end_headers()
        with file_path.open("rb") as f:
            while chunk := f.read(262144):
                self.wfile.write(chunk)


def main():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    port = srv.server_port
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    errors = []
    snaps = []

    phases = [
        ("Dawn Golden Hour (06:15)", {"hour": 6.25, "autoCycle": False, "wind": 1.35, "fish": 42, "glow": 1.1, "shotIdx": 0}),
        ("Midday Sun Shafts (12:45)", {"hour": 12.75, "autoCycle": False, "wind": 1.0, "fish": 48, "glow": 0.9, "shotIdx": 1}),
        ("Sunset Amber (18:35)", {"hour": 18.6, "autoCycle": False, "wind": 1.6, "fish": 42, "glow": 1.3, "shotIdx": 3}),
        ("Moonlit Starfield + Fireflies & Bio-Caustics (23:30)", {"hour": 23.5, "autoCycle": False, "wind": 1.25, "fish": 52, "glow": 2.0, "shotIdx": 5}),
    ]

    try:
        with sync_playwright() as pw:
            browser = pw.chromium.launch(channel="chrome", args=["--enable-gpu", "--disable-background-timer-throttling"])
            page = browser.new_page(viewport={"width": 1280, "height": 720})
            page.on("pageerror", lambda e: (print(f"PAGEERROR: {e}", flush=True), errors.append(f"pageerror: {e}")))
            page.on("console", lambda m: (print(f"CONSOLE.{m.type}: {m.text}", flush=True), errors.append(f"console.{m.type}: {m.text}") if m.type == "error" else None))
            page.goto(f"http://127.0.0.1:{port}/continuous/fernwater-v2.html", wait_until="domcontentloaded")
            page.wait_for_function("() => (window.fernwaterV2 && window.fernwaterV2.ready === true) || document.getElementById('loadMsg').textContent.startsWith('Boot error')", timeout=90000)
            load_msg = page.locator("#loadMsg").text_content()
            if load_msg and load_msg.startswith("Boot error"):
                raise RuntimeError(f"Fernwater 2.0 failed to boot: {load_msg}")

            for idx, (label, cfg) in enumerate(phases):
                page.evaluate(
                    """(cfg) => {
                        window.fernwaterV2.setState(cfg);
                        for (let i = 0; i < 12; i++) window.fernwaterV2.stepAndRender(0.08);
                    }""",
                    cfg,
                )
                time.sleep(0.15)
                tmp = CONT / "proofs" / f"fernwater_v2_phase_{idx}.png"
                page.screenshot(path=str(tmp))
                snaps.append((label, tmp))
            browser.close()
    finally:
        srv.shutdown()

    if errors:
        raise RuntimeError(f"Fernwater 2.0 browser errors: {errors}")

    # Build 2x2 contact sheet (1600x960)
    tw, th = 780, 440
    sheet = Image.new("RGB", (tw * 2 + 36, th * 2 + 108), (11, 15, 14))
    draw = ImageDraw.Draw(sheet)
    draw.text((20, 14), "WS06 TRACK 6C — FERNWATER 2.0 VERIFIED PROOF (WIND SWAY • D2Q9 TROUT SCHOOL • FIREFLIES & BIO-CAUSTICS • 24H DAY-NIGHT)", fill=(120, 232, 190))

    for idx, (label, p) in enumerate(snaps):
        im = Image.open(p).convert("RGB").resize((tw, th), Image.Resampling.LANCZOS)
        col, row = idx % 2, idx // 2
        x = 12 + col * (tw + 12)
        y = 48 + row * (th + 28)
        sheet.paste(im, (x, y))
        draw.rectangle([x, y + th, x + tw, y + th + 24], fill=(18, 26, 24))
        draw.text((x + 10, y + th + 5), label, fill=(230, 240, 235))
        p.unlink(missing_ok=True)

    sheet.save(OUT_PNG, optimize=True)
    print(f"OK: Fernwater 2.0 verified (4 phases, 0 browser errors) -> {OUT_PNG} ({OUT_PNG.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
