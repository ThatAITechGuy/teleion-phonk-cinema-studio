#!/usr/bin/env python3
"""Render before/after close-up proof PNGs of both license plates:
1. BMW M4 Japanese plate (cinema/continuous/film.js)
2. Coupe TOURING / 09 plate (cinema/car.js)
"""
from __future__ import annotations

import argparse
import base64
import mimetypes
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse

from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

CONT = Path(__file__).resolve().parent
CINEMA = CONT.parent
OUT = CONT / "proofs" / "plates"
OUT.mkdir(parents=True, exist_ok=True)

HTML = r"""<!doctype html>
<meta charset="utf-8">
<title>Plate Close-up Verifier</title>
<link rel="icon" href="data:,">
<script type="importmap">
{
  "imports": {
    "three": "/vendor/three.module.min.js",
    "three/addons/": "/vendor/addons/"
  }
}
</script>
<style>*{margin:0;padding:0}body{background:#0b0d12}</style>
<canvas id="c"></canvas>
<script type="module">
import * as T from 'three'
import {RGBELoader} from 'three/addons/loaders/RGBELoader.js'
import {vehicle} from '/continuous/vehicle.js'
import {production} from '/continuous/film.js'
import {createCar} from '/car.js'

window.renderPlates = async () => {
  const w = 1280, h = 720
  const canvas = document.getElementById('c')
  const renderer = new T.WebGLRenderer({canvas, preserveDrawingBuffer: true, antialias: true, powerPreference: 'high-performance'})
  renderer.setSize(w, h, false)
  renderer.toneMapping = T.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.08

  // 1) M4 Japanese Plate — mounted by film.js production(renderer, car, opts)
  const car = await vehicle({color: 'pearl'})
  // Call production() solely so film.js executes its exact plate(car.shell, ...) code!
  const filmFrame = await production(renderer, car, {w, h, samples: 1, cube: 64, mirror: 0.25})
  // Render one real film frame first so license.material.emissiveIntensity is set as in production
  filmFrame(12.0)

  // Move car.root into a clean calibrated night-street macro inspection studio
  const s1 = new T.Scene()
  const env = await new RGBELoader().loadAsync('/continuous/assets/modern_buildings_night_1k.hdr')
  env.mapping = T.EquirectangularReflectionMapping
  s1.environment = env
  s1.environmentIntensity = 0.72
  s1.background = new T.Color(0x0b0e14)
  car.root.position.set(0, 0, 0)
  car.root.rotation.set(0, 0, 0)
  car.shell.rotation.set(0, 0, 0)
  s1.add(car.root)

  const hemi1 = new T.HemisphereLight(0xdcebff, 0x262930, 0.85)
  const key1 = new T.DirectionalLight(0xfff1dc, 1.45)
  key1.position.set(1.4, 2.2, 3.8)
  const rim1 = new T.DirectionalLight(0x88b8ff, 0.85)
  rim1.position.set(-2.0, 1.4, 2.2)
  const plateLamp = new T.PointLight(0xfff6e5, 0.75, 1.5, 2)
  plateLamp.position.set(0, 0.94, 2.38)
  s1.add(hemi1, key1, rim1, plateLamp)

  // Tight macro camera centered on the M4 rear license plate (0, 0.799, 2.273)
  const cam1 = new T.PerspectiveCamera(26, w / h, 0.02, 50)
  cam1.position.set(0.06, 0.88, 2.98)
  cam1.lookAt(0, 0.79, 2.27)
  renderer.setRenderTarget(null)
  renderer.render(s1, cam1)
  const m4Macro = canvas.toDataURL('image/png').split(',')[1]

  // Slightly wider rear 3/4 view showing plate + taillights + bumper context
  cam1.position.set(0.55, 0.92, 3.65)
  cam1.lookAt(0, 0.72, 2.25)
  renderer.render(s1, cam1)
  const m4Context = canvas.toDataURL('image/png').split(',')[1]

  // 2) Coupe TOURING / 09 Plate from cinema/car.js
  const s2 = new T.Scene()
  s2.environment = env
  s2.environmentIntensity = 0.75
  s2.background = new T.Color(0x0b0e14)
  const coupe = createCar(false)
  s2.add(coupe.root)
  const hemi2 = new T.HemisphereLight(0xdcebff, 0x262930, 0.85)
  const key2 = new T.DirectionalLight(0xfff1dc, 1.45)
  key2.position.set(1.2, 1.8, 3.8)
  const rim2 = new T.DirectionalLight(0x88b8ff, 0.75)
  rim2.position.set(-1.8, 1.2, 2.4)
  const lamp2 = new T.PointLight(0xfff4df, 0.65, 1.4, 2)
  lamp2.position.set(0, 0.62, 2.42)
  s2.add(hemi2, key2, rim2, lamp2)

  const cam2 = new T.PerspectiveCamera(24, w / h, 0.02, 50)
  cam2.position.set(0.05, 0.50, 3.12)
  cam2.lookAt(0, 0.47, 2.29)
  renderer.render(s2, cam2)
  const coupeMacro = canvas.toDataURL('image/png').split(',')[1]

  return {m4Macro, m4Context, coupeMacro}
}
</script>
"""


class PlateServer(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/continuous/plate_verify.html":
            data = HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        rel = path.lstrip("/")
        p = (CINEMA / rel).resolve()
        if not p.is_file() or not p.is_relative_to(CINEMA):
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(p.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(p.stat().st_size))
        self.end_headers()
        with p.open("rb") as f:
            while block := f.read(262144):
                self.wfile.write(block)


def capture(phase: str) -> None:
    with ThreadingHTTPServer(("127.0.0.1", 0), PlateServer) as srv:
        url = f"http://127.0.0.1:{srv.server_port}/continuous/plate_verify.html"
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(
                    channel="chrome",
                    args=["--enable-gpu", "--disable-background-timer-throttling"],
                )
                pg = browser.new_page(viewport={"width": 1280, "height": 720})
                errors = []
                pg.on("pageerror", lambda e: errors.append(str(e)))
                pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                pg.goto(url, wait_until="networkidle")
                result = pg.evaluate("() => window.renderPlates()")
                if errors:
                    raise RuntimeError(f"Page errors: {errors}")
                for key, fname in [
                    ("m4Macro", f"plate_{phase}_m4_jp.png"),
                    ("m4Context", f"plate_{phase}_m4_context.png"),
                    ("coupeMacro", f"plate_{phase}_coupe_touring.png"),
                ]:
                    out_path = OUT / fname
                    out_path.write_bytes(base64.b64decode(result[key]))
                    print("Saved", out_path, out_path.stat().st_size, "bytes")
                browser.close()
        finally:
            srv.shutdown()


def make_comparison() -> None:
    pairs = [
        ("BMW M4 Japanese Plate (film.js)", "plate_before_m4_jp.png", "plate_after_m4_jp.png"),
        ("Coupe Touring Plate (car.js)", "plate_before_coupe_touring.png", "plate_after_coupe_touring.png"),
    ]
    w, h = 640, 360
    pad_top = 38
    sheet = Image.new("RGB", (w * 2 + 24, (h + pad_top) * 2 + 24), (16, 18, 22))
    draw = ImageDraw.Draw(sheet)
    for row, (title, bname, aname) in enumerate(pairs):
        y = 12 + row * (h + pad_top)
        b_img = Image.open(OUT / bname).resize((w, h), Image.Resampling.LANCZOS)
        a_img = Image.open(OUT / aname).resize((w, h), Image.Resampling.LANCZOS)
        draw.text((16, y + 10), f"BEFORE — {title}", fill=(255, 130, 110))
        draw.text((w + 24, y + 10), f"AFTER (2048px Embossed Metallic High-DPI) — {title}", fill=(120, 245, 175))
        sheet.paste(b_img, (8, y + pad_top))
        sheet.paste(a_img, (w + 16, y + pad_top))
    out_path = OUT / "plate_before_after_comparison.png"
    sheet.save(out_path)
    print("Saved comparison:", out_path, out_path.stat().st_size, "bytes")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("phase", choices=["before", "after", "compare"])
    args = ap.parse_args()
    if args.phase == "compare":
        make_comparison()
    else:
        capture(args.phase)
