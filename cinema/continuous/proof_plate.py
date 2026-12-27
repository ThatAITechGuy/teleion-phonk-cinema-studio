#!/usr/bin/env python3
"""Render a 4-panel BEFORE vs AFTER PBR close-up proof of the fixed license plates."""
import base64
import threading
import mimetypes
from pathlib import Path
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from urllib.parse import urlparse
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
PROOFS = ROOT / "proofs"
PROOFS.mkdir(exist_ok=True)
OUT_PNG = PROOFS / "plate-fixed.png"

PROOF_HTML = """<!doctype html>
<meta charset="utf-8">
<title>License Plate Before/After PBR Proof</title>
<link rel="icon" href="data:,">
<style>
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { background: #0a0c10; overflow: hidden; }
  canvas { display: block; width: 1920px; height: 1080px; }
</style>
<script type="importmap">
{"imports":{"three":"../vendor/three.module.min.js","three/addons/":"../vendor/addons/"}}
</script>
<canvas id="out" width="1920" height="1080"></canvas>
<script type="module">
import * as THREE from 'three'
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'
import { createLicensePlate } from './plate.js'
import { createPlateAssembly } from './plate_gen.js'
import { createCar } from '../car.js'

function oldPlateGroup() {
  const c = document.createElement('canvas'); c.width = 768; c.height = 384
  const g = c.getContext('2d'); g.fillStyle = '#d7d9ca'; g.fillRect(0, 0, 768, 384)
  g.strokeStyle = '#888d85'; g.lineWidth = 5; g.strokeRect(11, 11, 746, 362)
  g.fillStyle = '#102f2c'; g.textAlign = 'center'; g.font = 'bold 82px sans-serif'
  g.fillText('品 川  3 6 1', 384, 99, 478)
  g.font = 'bold 82px sans-serif'; g.fillText('せ', 85, 263)
  g.save(); g.scale(1, 1.36); g.font = 'bold 180px Helvetica Neue,Arial'
  g.fillText('27-86', 441, 243, 566); g.restore()
  for (const a of [81, 688]) {
    g.beginPath(); g.arc(a, 65, 19, 0, Math.PI * 2); g.fillStyle = '#8a9497'; g.fill()
    g.beginPath(); g.arc(a, 63, 12, 0, Math.PI * 2); g.fillStyle = '#d9e1e2'; g.fill()
  }
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8
  const frame = new THREE.Group()
  const pad = new THREE.Mesh(
    new RoundedBoxGeometry(.35, .185, .016, 2, .012),
    new THREE.MeshStandardMaterial({ color: 0x191d1e, roughness: .55 })
  )
  const surface = new THREE.Mesh(
    new THREE.PlaneGeometry(.332, .165),
    new THREE.MeshStandardMaterial({ map: tex, roughness: .53, emissive: 0x46443d, emissiveMap: tex, emissiveIntensity: .30 })
  )
  surface.position.z = .0086
  frame.add(pad, surface)
  return frame
}

window.renderProof = async () => {
  const W = 960, H = 540
  const glCanvas = document.createElement('canvas')
  glCanvas.width = W; glCanvas.height = H
  const renderer = new THREE.WebGLRenderer({ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true })
  renderer.setSize(W, H, false)
  renderer.toneMapping = THREE.ACESFilmicToneMapping
  renderer.toneMappingExposure = 1.12

  const env = await new RGBELoader().loadAsync('./assets/modern_buildings_night_1k.hdr')
  env.mapping = THREE.EquirectangularReflectionMapping

  const out = document.getElementById('out')
  const ctx = out.getContext('2d')
  ctx.fillStyle = '#0b0e14'
  ctx.fillRect(0, 0, 1920, 1080)

  function makeStudioScene() {
    const scene = new THREE.Scene()
    scene.background = new THREE.Color(0x0f131a)
    scene.environment = env
    scene.environmentIntensity = 0.85
    const key = new THREE.DirectionalLight(0xfff1dc, 2.4)
    key.position.set(0.9, 0.75, 1.1)
    const rim = new THREE.DirectionalLight(0x88bfff, 1.35)
    rim.position.set(-1.1, 0.45, 0.65)
    const amb = new THREE.HemisphereLight(0xdce8ff, 0x1c212b, 0.55)
    scene.add(key, rim, amb)
    // Subtle dark brushed car trunk backdrop
    const bg = new THREE.Mesh(
      new THREE.PlaneGeometry(3, 2),
      new THREE.MeshPhysicalMaterial({ color: 0x1b2029, metalness: 0.72, roughness: 0.24, clearcoat: 0.9 })
    )
    bg.position.z = -0.025
    scene.add(bg)
    return scene
  }

  function snapPanel(scene, camPos, lookAt, px, py, badge, title, subtitle, badgeColor) {
    const cam = new THREE.PerspectiveCamera(26, W / H, 0.02, 50)
    cam.position.set(...camPos)
    cam.lookAt(...lookAt)
    renderer.render(scene, cam)
    ctx.drawImage(glCanvas, px, py, W, H)

    // Subtle crisp divider & annotation header
    ctx.fillStyle = 'rgba(8, 11, 16, 0.78)'
    ctx.fillRect(px, py, W, 62)
    ctx.fillStyle = badgeColor
    ctx.fillRect(px + 18, py + 15, 112, 30)
    ctx.fillStyle = '#ffffff'
    ctx.font = '800 16px "Helvetica Neue", system-ui, sans-serif'
    ctx.textAlign = 'center'
    ctx.textBaseline = 'middle'
    ctx.fillText(badge, px + 74, py + 30)

    ctx.textAlign = 'left'
    ctx.fillStyle = '#f8fafc'
    ctx.font = '700 20px "Helvetica Neue", system-ui, sans-serif'
    ctx.fillText(title, px + 146, py + 24)
    ctx.fillStyle = '#94a3b8'
    ctx.font = '500 14px "Helvetica Neue", system-ui, sans-serif'
    ctx.fillText(subtitle, px + 146, py + 45)
  }

  // Panel 1: BEFORE (old film.js stretched plate)
  const s1 = makeStudioScene()
  s1.add(oldPlateGroup())
  snapPanel(s1, [0.10, 0.04, 0.52], [0, 0, 0], 0, 0,
    'BEFORE', 'Old film.js plate() — Stretched & Flat',
    '768×384 generic Helvetica scale(1, 1.36) distortion • flat PlaneGeometry • no emboss normal map',
    '#b91c1c')

  // Panel 2: AFTER (new film.js JP embossed JIS plate via live production plate_gen.js!)
  const s2 = makeStudioScene()
  const jp = createPlateAssembly({ style: 'jp', prefecture: '品川', classCode: '361', hiragana: 'せ', number: '27-86', rearSeal: true, sealKanji: '東', emissiveIntensity: 0.14 })
  s2.add(jp.frame)
  snapPanel(s2, [0.10, 0.04, 0.52], [0, 0, 0], 960, 0,
    'AFTER • JP', 'Fixed film.js JIS 330×165mm Embossed Plate',
    'Unstretched authentic JIS typography • embossed height/normal/roughness • 3D bezel & 封印 seal',
    '#15803d')

  // Panel 3: AFTER (Customizable US Plate — California Black/Gold & Classic White side-by-side)
  const s3 = makeStudioScene()
  const usWhite = createLicensePlate({ style: 'us', theme: 'us-cali', region: 'CALIFORNIA', number: '7NRL286', footer: 'NIGHT RELAY • DEC 26' })
  usWhite.group.position.set(-0.185, 0.005, 0)
  usWhite.group.rotation.y = 0.08
  const usBlack = createLicensePlate({ style: 'us', theme: 'us-black', region: 'CALIFORNIA', number: 'PHNK808', footer: 'MIDNIGHT EDITION' })
  usBlack.group.position.set(0.185, 0.005, 0)
  usBlack.group.rotation.y = -0.08
  s3.add(usWhite.group, usBlack.group)
  snapPanel(s3, [0, 0.04, 0.94], [0, 0.0, 0], 0, 540,
    'AFTER • US', 'Customizable US 12"×6" Plates (White & Black/Gold)',
    'Dynamic character kerning • registration stickers • 4× 3D bolts • anisotropic 16× mipmapping',
    '#1d4ed8')

  // Panel 4: AFTER (Mounted on cinema/car.js rear fascia close-up!)
  const s4 = new THREE.Scene()
  s4.background = new THREE.Color(0x0b0e15)
  s4.environment = env
  s4.environmentIntensity = 0.95
  const k4 = new THREE.DirectionalLight(0xffe9cc, 2.3); k4.position.set(2.2, 2.4, 4.5)
  const r4 = new THREE.DirectionalLight(0x8bc2ff, 1.4); r4.position.set(-2.5, 1.5, 3.0)
  s4.add(k4, r4, new THREE.HemisphereLight(0xd0e2ff, 0x161a24, 0.6))
  const car = createCar(false)
  s4.add(car.root)
  snapPanel(s4, [0.42, 0.64, 3.45], [0, 0.56, 2.28], 960, 540,
    'AFTER • CAR', 'Mounted Live in cinema/car.js Rear Fascia',
    'Touring Class 09 stamped plate recessed in bumper garnish with twin LED rings & rear aero',
    '#7c3aed')

  // Crisp grid divider lines
  ctx.strokeStyle = '#334155'
  ctx.lineWidth = 3
  ctx.beginPath()
  ctx.moveTo(960, 0); ctx.lineTo(960, 1080)
  ctx.moveTo(0, 540); ctx.lineTo(1920, 540)
  ctx.stroke()

  return out.toDataURL('image/png').split(',')[1]
}
</script>
"""

class ProofHandler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/continuous/plate_proof.html":
            data = PROOF_HTML.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)
            return
        p = (ROOT.parent / path.lstrip("/")).resolve()
        if not p.is_file() or not p.is_relative_to(ROOT.parent):
            print("404:", path, "->", p, flush=True)
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mimetypes.guess_type(p.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(p.stat().st_size))
        self.end_headers()
        self.wfile.write(p.read_bytes())

def main():
    with ThreadingHTTPServer(("127.0.0.1", 0), ProofHandler) as srv:
        url = f"http://127.0.0.1:{srv.server_port}/continuous/plate_proof.html"
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        try:
            with sync_playwright() as pw:
                browser = pw.chromium.launch(channel="chrome", args=["--enable-gpu"])
                pg = browser.new_page(viewport={"width": 1920, "height": 1080})
                errors = []
                pg.on("pageerror", lambda e: errors.append(str(e)))
                pg.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
                pg.goto(url, wait_until="networkidle")
                b64 = pg.evaluate("window.renderProof()")
                browser.close()
                if errors:
                    raise RuntimeError(f"Browser errors: {errors}")
                OUT_PNG.write_bytes(base64.b64decode(b64))
                print(f"Wrote {OUT_PNG} ({OUT_PNG.stat().st_size} bytes)")
        finally:
            srv.shutdown()

if __name__ == "__main__":
    main()
