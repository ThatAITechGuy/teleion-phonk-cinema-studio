#!/usr/bin/env python3
"""Build interactive Three.js WebGL2 12-World × 8-Physics × 10-PostFX Lab:
`racing/world_variations_lab.html`.

Embeds `world_recipes_24.json` directly and uses local vendored Three.js
(`../cinema/vendor/three.module.min.js`) for 100% offline execution.
"""
from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def build() -> Path:
    data = json.loads((ROOT / "world_recipes_24.json").read_text())
    embedded_json = json.dumps(data)

    html = f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Night Relay — 12-World × 8-Physics × 10-PostFX Composable 3D Lab</title>
<link rel="icon" href="data:,">
<script type="importmap">
{{
  "imports": {{
    "three": "../cinema/vendor/three.module.min.js",
    "three/addons/": "../cinema/vendor/addons/"
  }}
}}
</script>
<style>
  :root {{
    --bg: #05070c;
    --panel: rgba(10, 14, 24, 0.90);
    --card: rgba(20, 27, 44, 0.92);
    --border: rgba(130, 175, 255, 0.18);
    --text: #eef4ff;
    --muted: #8ea3c4;
    --cyan: #22e6d6;
    --accent: #ff2e63;
    --amber: #ffb830;
    --violet: #9d6bff;
  }}
  * {{ margin: 0; padding: 0; box-sizing: border-box; }}
  html, body {{
    width: 100%; height: 100%; overflow: hidden;
    background: var(--bg); color: var(--text);
    font-family: -apple-system, BlinkMacSystemFont, "SF Pro Display", "Helvetica Neue", Arial, sans-serif;
  }}
  #stage {{ position: fixed; inset: 0; background: #04060b; }}
  #gl {{ position: absolute; inset: 0; width: 100%; height: 100%; display: block; visibility: hidden; }}
  #fx {{ position: absolute; inset: 0; width: 100%; height: 100%; object-fit: contain; display: block; }}
  #sidebar {{
    position: fixed; top: 12px; left: 12px; bottom: 12px; width: 356px; z-index: 25;
    background: var(--panel); backdrop-filter: blur(12px);
    border: 1px solid var(--border); border-radius: 14px;
    padding: 12px; overflow-y: auto; display: flex; flex-direction: column; gap: 10px;
    box-shadow: 0 16px 40px rgba(0,0,0,0.55);
  }}
  #sidebar.hidden {{ display: none; }}
  #toggleBtn {{
    position: fixed; top: 12px; right: 12px; z-index: 30;
    border: 1px solid var(--border); background: var(--panel); color: var(--text);
    border-radius: 9px; padding: 7px 11px; font: 700 12px/1 inherit; cursor: pointer;
  }}
  #toggleBtn.hidden {{ display: none; }}
  .hdr h1 {{ font-size: 14.5px; letter-spacing: 0.02em; display: flex; align-items: center; gap: 6px; }}
  .badge {{ font: 800 9.5px/1 Menlo, monospace; padding: 3px 6px; border-radius: 99px; background: rgba(34,230,214,0.16); color: var(--cyan); border: 1px solid rgba(34,230,214,0.35); }}
  .hdr small {{ color: var(--muted); font-size: 11px; display: block; margin-top: 2px; }}
  .sec {{ background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 9px; display: flex; flex-direction: column; gap: 7px; }}
  .sec-title {{ font: 800 10px/1 Menlo, monospace; text-transform: uppercase; letter-spacing: 0.09em; color: var(--cyan); display: flex; justify-content: space-between; }}
  select, input[type="number"] {{
    width: 100%; background: #090e1a; color: var(--text);
    border: 1px solid var(--border); border-radius: 7px; padding: 6px 8px; font-size: 12px;
  }}
  .row {{ display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }}
  .btn {{
    border: 1px solid var(--border); background: rgba(255,255,255,0.07); color: var(--text);
    border-radius: 7px; padding: 6px 10px; font-size: 11.5px; font-weight: 700; cursor: pointer;
    transition: all 0.12s ease;
  }}
  .btn:hover {{ background: rgba(255,255,255,0.16); }}
  .btn.mutate {{ background: linear-gradient(135deg, #ff2e63, #9d6bff); border-color: #ff7ba0; color: #fff; flex: 1; }}
  .btn.cyan {{ background: rgba(34,230,214,0.16); border-color: rgba(34,230,214,0.45); color: #96fff6; }}
  .btn.amber {{ background: rgba(255,184,48,0.16); border-color: rgba(255,184,48,0.45); color: #ffe09e; }}
  .btn.tiny {{ padding: 3px 6px; font-size: 10.5px; border-radius: 5px; }}
  .btn.active {{ background: var(--accent); border-color: #ff6987; color: #fff; }}
  .fx-item {{
    background: rgba(8, 12, 22, 0.85); border: 1px solid rgba(157,107,255,0.34);
    border-radius: 8px; padding: 6px 7px; display: flex; flex-direction: column; gap: 5px;
  }}
  .fx-item.off {{ opacity: 0.48; border-style: dashed; }}
  .fx-top {{ display: flex; justify-content: space-between; align-items: center; gap: 4px; }}
  .fx-name {{ font-size: 11.5px; font-weight: 700; color: #e4d8ff; }}
  .slider-row {{ display: flex; align-items: center; gap: 6px; font-size: 10.5px; color: var(--muted); }}
  .slider-row input {{ flex: 1; accent-color: var(--cyan); }}
  .phys-readout {{
    display: grid; grid-template-columns: 1fr 1fr; gap: 4px;
    font: 10.5px/1.35 Menlo, monospace; color: #b9d2f5;
    background: rgba(6,10,18,0.75); border-radius: 7px; padding: 6px 8px;
  }}
  .modal-bg {{
    display: none; position: fixed; inset: 0; z-index: 60;
    background: rgba(4, 6, 12, 0.84); backdrop-filter: blur(6px);
    align-items: center; justify-content: center; padding: 20px;
  }}
  .modal-bg.open {{ display: flex; }}
  .modal {{
    width: min(760px, 94vw); background: #0e1422; border: 1px solid var(--border);
    border-radius: 13px; padding: 14px; display: flex; flex-direction: column; gap: 9px;
  }}
  textarea {{
    width: 100%; height: 280px; background: #050810; color: #96f8d4;
    border: 1px solid var(--border); border-radius: 8px; padding: 9px;
    font: 11.5px/1.4 Menlo, monospace;
  }}
  #file-warning {{
    display: none; position: fixed; inset: 0; z-index: 80;
    background: rgba(5, 8, 14, 0.94); align-items: center; justify-content: center; padding: 24px;
  }}
  #file-warning .box {{
    max-width: 560px; background: #101624; border: 1px solid #2b3a55;
    border-radius: 14px; padding: 22px; line-height: 1.55; text-align: center;
  }}
  #file-warning code {{ display: block; margin-top: 10px; padding: 10px; border-radius: 8px; background: #070b12; color: #7ef7a8; font-family: Menlo, monospace; font-size: 12px; }}
</style>
</head>
<body>
<div id="stage">
  <canvas id="gl"></canvas>
  <canvas id="fx"></canvas>
</div>

<button id="toggleBtn" title="Press H to toggle panel">Hide Controls (H)</button>

<aside id="sidebar">
  <div class="hdr">
    <h1>WORLD VARIATIONS LAB <span class="badge">12 × 8 × 10</span></h1>
    <small>Three.js WebGL2 · Mix ANY Biome × ANY Physics Law × Ordered Post-FX Stack</small>
  </div>

  <div class="sec">
    <div class="sec-title"><span>24 Curated Recipes</span><span id="recipeBadge">1 / 24</span></div>
    <select id="recipeSelect"></select>
    <div class="row">
      <button id="mutateBtn" class="btn mutate">🧬 Mutate World</button>
      <button id="playBtn" class="btn tiny">Pause</button>
      <button id="jsonBtn" class="btn tiny cyan">JSON</button>
    </div>
  </div>

  <div class="sec">
    <div class="sec-title"><span>1. Biome / World (12)</span><span id="worldTag"></span></div>
    <select id="worldSelect"></select>
  </div>

  <div class="sec">
    <div class="sec-title"><span>2. Physics Law (8)</span><span id="physTag"></span></div>
    <select id="physicsSelect"></select>
    <div id="physReadout" class="phys-readout"></div>
  </div>

  <div class="sec">
    <div class="sec-title"><span>3. Camera Angle</span></div>
    <div class="row" id="camBtns">
      <button class="btn tiny active" data-cam="CHASE">Chase</button>
      <button class="btn tiny" data-cam="LOW_HERO">Low Hero</button>
      <button class="btn tiny" data-cam="ORBIT">Orbit</button>
      <button class="btn tiny" data-cam="HELICAM">Helicam</button>
      <button class="btn tiny" data-cam="HOOD">Hood</button>
    </div>
  </div>

  <div class="sec">
    <div class="sec-title"><span>4. Ordered Post-FX Stack (10 Layers)</span><span id="fxCount">0</span></div>
    <div class="row">
      <select id="addFxSelect" style="flex:1"></select>
      <button id="addFxBtn" class="btn tiny cyan">+ Insert</button>
    </div>
    <div id="fxList" style="display:flex;flex-direction:column;gap:6px"></div>
  </div>
</aside>

<div id="jsonModal" class="modal-bg">
  <div class="modal">
    <div class="row" style="justify-content:space-between">
      <strong>World Variations Recipe JSON (Export / Import)</strong>
      <button id="closeJsonBtn" class="btn tiny">Close ✕</button>
    </div>
    <textarea id="jsonArea" spellcheck="false"></textarea>
    <div class="row">
      <button id="copyJsonBtn" class="btn cyan">Copy JSON</button>
      <button id="downloadJsonBtn" class="btn amber">Download .json</button>
      <button id="applyJsonBtn" class="btn mutate" style="flex:0">Apply JSON</button>
      <span id="jsonStatus" style="font-size:12px;color:var(--cyan)"></span>
    </div>
  </div>
</div>

<div id="file-warning">
  <div class="box">
    <h2>Launch via Local Studio Server</h2>
    <p style="margin-top:8px;color:#b8c7dc">Safari requires localhost HTTP for ES module Three.js imports. Run:</p>
    <code>python3 <WORKSPACE>/projects/phonk-studio/racing/serve_race_studio.py --page racing/world_variations_lab.html</code>
  </div>
</div>

<script type="module">
import * as T from 'three'

if (location.protocol === 'file:') {{
  document.getElementById('file-warning').style.display = 'flex'
}}

const CATALOG = {embedded_json}
const WORLDS = CATALOG.worlds
const PHYSICS = CATALOG.physics
const POSTFX = CATALOG.postfx
const RECIPES_24 = CATALOG.recipes
const WORLD_KEYS = Object.keys(WORLDS)
const PHYS_KEYS = Object.keys(PHYSICS)
const FX_KEYS = Object.keys(POSTFX)
const deepClone = o => JSON.parse(JSON.stringify(o))

const params = new URLSearchParams(location.search)
const captureMode = params.get('capture') === '1'
const W = parseInt(params.get('w') || (captureMode ? '1280' : String(Math.min(1600, Math.max(1024, window.innerWidth)))), 10)
const H = parseInt(params.get('h') || (captureMode ? '720' : String(Math.min(900, Math.max(600, window.innerHeight)))), 10)

const glCanvas = document.getElementById('gl')
const fxCanvas = document.getElementById('fx')
glCanvas.width = W; glCanvas.height = H
fxCanvas.width = W; fxCanvas.height = H
const fxCtx = fxCanvas.getContext('2d', {{ willReadFrequently: true }})

// Reusable offscreen buffers for bloom, sobel, thermal & chromatic passes
const tmpCanvas = document.createElement('canvas')
tmpCanvas.width = W; tmpCanvas.height = H
const tmpCtx = tmpCanvas.getContext('2d', {{ willReadFrequently: true }})

const lowW = Math.floor(W / 4), lowH = Math.floor(H / 4)
const lowCanvas = document.createElement('canvas')
lowCanvas.width = lowW; lowCanvas.height = lowH
const lowCtx = lowCanvas.getContext('2d', {{ willReadFrequently: true }})

// Precomputed 256-entry FLIR Ironbow Thermal Palette LUT
const THERMAL_LUT = new Uint8Array(256 * 3)
for (let i = 0; i < 256; i++) {{
  const t = i / 255
  let r, g, b
  if (t < 0.22) {{
    const u = t / 0.22; r = 8 + u * 55; g = 4 + u * 12; b = 36 + u * 110
  }} else if (t < 0.48) {{
    const u = (t - 0.22) / 0.26; r = 63 + u * 145; g = 16 + u * 20; b = 146 - u * 46
  }} else if (t < 0.74) {{
    const u = (t - 0.48) / 0.26; r = 208 + u * 47; g = 36 + u * 140; b = 100 - u * 85
  }} else {{
    const u = (t - 0.74) / 0.26; r = 255; g = 176 + u * 79; b = 15 + u * 235
  }}
  THERMAL_LUT[i * 3] = Math.min(255, Math.round(r))
  THERMAL_LUT[i * 3 + 1] = Math.min(255, Math.round(g))
  THERMAL_LUT[i * 3 + 2] = Math.min(255, Math.round(b))
}}

// ---------------------------------------------------------------------------
// Three.js WebGL2 Renderer & Core Scene
// ---------------------------------------------------------------------------
const renderer = new T.WebGLRenderer({{ canvas: glCanvas, antialias: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' }})
renderer.setSize(W, H, false)
renderer.setPixelRatio(1)
renderer.toneMapping = T.ACESFilmicToneMapping
renderer.toneMappingExposure = 1.18

const scene = new T.Scene()
const camera = new T.PerspectiveCamera(58, W / H, 0.3, 1800)

// Seeded PRNG
function makeRng(seed) {{
  let s = (seed >>> 0) || 1337
  return () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296)
}}

// Sky Dome Shader (Crisp Gradient + Sun/Nebula Disk + Procedural Stars)
const skyGeo = new T.SphereGeometry(900, 32, 20)
const skyUniforms = {{
  uTop: {{ value: new T.Color('#040814') }},
  uHorizon: {{ value: new T.Color('#152a48') }},
  uSunCol: {{ value: new T.Color('#ffaa55') }},
  uSunDir: {{ value: new T.Vector3(0.4, 0.25, -0.85).normalize() }},
  uStars: {{ value: 0.4 }},
  uSunSize: {{ value: 0.045 }},
  uFlash: {{ value: 0.0 }},
}}
const skyMat = new T.ShaderMaterial({{
  side: T.BackSide,
  depthWrite: false,
  uniforms: skyUniforms,
  vertexShader: `
    varying vec3 vDir;
    void main() {{
      vDir = normalize(position);
      gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
    }}
  `,
  fragmentShader: `
    varying vec3 vDir;
    uniform vec3 uTop;
    uniform vec3 uHorizon;
    uniform vec3 uSunCol;
    uniform vec3 uSunDir;
    uniform float uStars;
    uniform float uSunSize;
    uniform float uFlash;
    float hash(vec3 p) {{
      p = fract(p * 0.3183099 + 0.1);
      p *= 17.0;
      return fract(p.x * p.y * p.z * (p.x + p.y + p.z));
    }}
    void main() {{
      vec3 d = normalize(vDir);
      float h = clamp(d.y * 1.45 + 0.08, 0.0, 1.0);
      vec3 col = mix(uHorizon, uTop, pow(h, 0.62));
      // Sun / moon glow & disk
      float sd = max(0.0, dot(d, normalize(uSunDir)));
      col += uSunCol * pow(sd, 16.0) * 0.55;
      col += uSunCol * smoothstep(1.0 - uSunSize * 0.08, 1.0 - uSunSize * 0.02, sd) * 1.35;
      // Stars in upper sky
      if (uStars > 0.05 && d.y > 0.04) {{
        float st = hash(floor(d * 260.0));
        if (st > 0.9945) col += vec3(0.85, 0.92, 1.0) * uStars * ((st - 0.9945) / 0.0055);
      }}
      col += vec3(0.55, 0.72, 1.0) * uFlash;
      gl_FragColor = vec4(col, 1.0);
    }}
  `,
}})
const skyMesh = new T.Mesh(skyGeo, skyMat)
scene.add(skyMesh)

// Lights
const hemiLight = new T.HemisphereLight(0xaac8ff, 0x1a2030, 0.95)
const dirLight = new T.DirectionalLight(0xffe8c8, 2.2)
dirLight.position.set(80, 110, -90)
scene.add(hemiLight, dirLight)

// ---------------------------------------------------------------------------
// Procedural Road Texture Generator per World
// ---------------------------------------------------------------------------
function makeRoadTexture(world) {{
  const c = document.createElement('canvas')
  c.width = 512; c.height = 512
  const g = c.getContext('2d')
  g.fillStyle = world.road_color
  g.fillRect(0, 0, 512, 512)
  const rng = makeRng(world.id.length * 9173 + 42)

  if (world.theme === 'fernwater_creek') {{
    const grd = g.createLinearGradient(0, 0, 512, 0)
    grd.addColorStop(0, '#072a2e'); grd.addColorStop(0.5, '#12707a'); grd.addColorStop(1, '#072a2e')
    g.fillStyle = grd; g.fillRect(0, 0, 512, 512)
    g.fillStyle = 'rgba(64,255,214,0.34)'
    for (let i = 0; i < 65; i++) {{
      g.fillRect(40 + rng() * 432, rng() * 512, 4 + rng() * 14, 24 + rng() * 64)
    }}
  }} else if (world.theme === 'orbital_galaxy') {{
    g.fillStyle = '#0c132d'; g.fillRect(0, 0, 512, 512)
    g.strokeStyle = 'rgba(69,233,255,0.45)'; g.lineWidth = 3
    for (let y = 0; y < 512; y += 64) {{ g.beginPath(); g.moveTo(0, y); g.lineTo(512, y); g.stroke() }}
    g.fillStyle = '#45e9ff'; g.fillRect(10, 0, 14, 512); g.fillRect(488, 0, 14, 512)
    g.fillStyle = '#c084fc'; g.fillRect(248, 0, 16, 512)
  }} else if (world.theme === 'volcanic_canyon') {{
    g.fillStyle = '#1b1619'; g.fillRect(0, 0, 512, 512)
    g.fillStyle = '#ff5900'; g.fillRect(6, 0, 18, 512); g.fillRect(488, 0, 18, 512)
    g.fillStyle = '#ffcf24'; g.fillRect(10, 0, 6, 512); g.fillRect(496, 0, 6, 512)
    g.fillStyle = 'rgba(255,115,20,0.45)'
    for (let y = 0; y < 512; y += 64) g.fillRect(250, y, 12, 34)
  }} else if (world.theme === 'ocean_trench') {{
    g.fillStyle = '#072238'; g.fillRect(0, 0, 512, 512)
    g.fillStyle = 'rgba(0,240,255,0.28)'
    for (let i = 0; i < 45; i++) {{
      g.beginPath(); g.arc(rng() * 512, rng() * 512, 8 + rng() * 26, 0, Math.PI * 2); g.fill()
    }}
    g.fillStyle = '#00f0ff'; g.fillRect(12, 0, 12, 512); g.fillRect(488, 0, 12, 512)
  }} else {{
    for (let i = 0; i < 6500; i++) {{
      const v = rng() > 0.5 ? 255 : 0
      g.fillStyle = `rgba(${{v}},${{v}},${{v}},0.055)`
      g.fillRect(rng() * 512, rng() * 512, 2, 2)
    }}
    // Kerbs / edge glow stripes
    const isKerb = world.theme === 'monza_sunset' || world.theme === 'daytona_oval' || world.theme === 'suzuka_storm'
    if (isKerb) {{
      for (let y = 0; y < 512; y += 64) {{
        g.fillStyle = ((y / 64) % 2 === 0) ? world.accent_color : world.accent_alt
        g.fillRect(0, y, 22, 64); g.fillRect(490, y, 22, 64)
      }}
    }} else {{
      g.fillStyle = world.accent_color
      g.fillRect(12, 0, 12, 512); g.fillRect(488, 0, 12, 512)
    }}
    g.fillStyle = 'rgba(255,255,255,0.68)'
    for (let y = 0; y < 512; y += 64) g.fillRect(252, y, 8, 30)
  }}
  const tex = new T.CanvasTexture(c)
  tex.wrapS = tex.wrapT = T.RepeatWrapping
  tex.repeat.set(1, 56)
  tex.colorSpace = T.SRGBColorSpace
  tex.anisotropy = 8
  return tex
}}

// ---------------------------------------------------------------------------
// Detailed Procedural 3D Sports / GT Hypercar Builder
// ---------------------------------------------------------------------------
function buildHeroCar(bodyHex, accentHex, isHero = true) {{
  const car = new T.Group()
  const bodyMat = new T.MeshStandardMaterial({{ color: bodyHex, metalness: 0.62, roughness: 0.22 }})
  const darkMat = new T.MeshStandardMaterial({{ color: 0x11151d, metalness: 0.35, roughness: 0.42 }})
  const glassMat = new T.MeshStandardMaterial({{ color: 0x0c192a, metalness: 0.9, roughness: 0.08 }})
  const glowFront = new T.MeshBasicMaterial({{ color: 0xecfbff }})
  const glowRear = new T.MeshBasicMaterial({{ color: 0xff193c }})
  const accentMat = new T.MeshBasicMaterial({{ color: accentHex }})

  // Lower sculpted chassis
  const chassis = new T.Mesh(new T.BoxGeometry(2.15, 0.56, 4.75), bodyMat)
  chassis.position.set(0, 0.56, 0)
  car.add(chassis)

  // Aerodynamic nose wedge
  const nose = new T.Mesh(new T.BoxGeometry(1.96, 0.34, 1.3), bodyMat)
  nose.position.set(0, 0.44, -2.25); nose.rotation.x = 0.14
  car.add(nose)

  // Center racing stripe
  const stripe = new T.Mesh(new T.BoxGeometry(0.36, 0.03, 4.78), accentMat)
  stripe.position.set(0, 0.855, -0.05)
  car.add(stripe)

  // Cabin canopy
  const cabin = new T.Mesh(new T.BoxGeometry(1.58, 0.52, 2.05), glassMat)
  cabin.position.set(0, 1.02, 0.15)
  car.add(cabin)

  // Rear GT spoiler wing + struts
  const wing = new T.Mesh(new T.BoxGeometry(2.26, 0.08, 0.44), darkMat)
  wing.position.set(0, 1.24, 2.15)
  const sL = new T.Mesh(new T.BoxGeometry(0.08, 0.42, 0.25), darkMat); sL.position.set(-0.72, 1.0, 2.15)
  const sR = sL.clone(); sR.position.x = 0.72
  car.add(wing, sL, sR)

  // Headlights & glowing taillight bar
  const hlL = new T.Mesh(new T.BoxGeometry(0.46, 0.14, 0.10), glowFront); hlL.position.set(-0.72, 0.58, -2.42)
  const hlR = hlL.clone(); hlR.position.x = 0.72
  const tl = new T.Mesh(new T.BoxGeometry(1.94, 0.14, 0.09), glowRear); tl.position.set(0, 0.68, 2.40)
  car.add(hlL, hlR, tl)

  // Underglow neon bar + twin headlight volumetric cones for hero
  if (isHero) {{
    const under = new T.Mesh(new T.PlaneGeometry(2.3, 4.6), new T.MeshBasicMaterial({{ color: accentHex, transparent: true, opacity: 0.42, side: T.DoubleSide }}))
    under.rotation.x = -Math.PI / 2; under.position.y = 0.12
    car.add(under)
    const coneGeo = new T.ConeGeometry(2.6, 16, 12, 1, true)
    coneGeo.rotateX(Math.PI / 2)
    const coneMat = new T.MeshBasicMaterial({{ color: 0xdaf4ff, transparent: true, opacity: 0.14, side: T.DoubleSide, depthWrite: false, blending: T.AdditiveBlending }})
    const cL = new T.Mesh(coneGeo, coneMat); cL.position.set(-0.7, 0.6, -10.2)
    const cR = new T.Mesh(coneGeo, coneMat); cR.position.set(0.7, 0.6, -10.2)
    car.add(cL, cR)
    const pt = new T.PointLight(accentHex, 4.5, 22)
    pt.position.set(0, 1.4, 2.8)
    car.add(pt)
  }}

  // 4 Wheels with illuminated rim accent
  const wheelGeo = new T.CylinderGeometry(0.38, 0.38, 0.34, 16)
  wheelGeo.rotateZ(Math.PI / 2)
  const rimGeo = new T.CylinderGeometry(0.24, 0.24, 0.36, 12)
  rimGeo.rotateZ(Math.PI / 2)
  const wheels = []
  ;[[-1.08, 0.38, -1.42], [1.08, 0.38, -1.42], [-1.08, 0.38, 1.42], [1.08, 0.38, 1.42]].forEach(([x, y, z]) => {{
    const wg = new T.Group(); wg.position.set(x, y, z)
    wg.add(new T.Mesh(wheelGeo, darkMat), new T.Mesh(rimGeo, accentMat))
    car.add(wg); wheels.push(wg)
  }})
  car.userData.wheels = wheels
  return car
}}

// ---------------------------------------------------------------------------
// World Scene Container + Dynamic Physics VFX Nodes
// ---------------------------------------------------------------------------
let worldGroup = new T.Group()
scene.add(worldGroup)
let activeSpline = null
let activeTrackPts2D = []
let activeVehicles = []
let activeDynamicItems = []
let physicsVfxGroup = new T.Group()
scene.add(physicsVfxGroup)

function buildSplineForWorld(w) {{
  const pts = []
  const N = 24
  const rx = w.theme === 'daytona_oval' ? 165 : 195
  const rz = w.theme === 'daytona_oval' ? 105 : 145
  for (let i = 0; i < N; i++) {{
    const a = (i / N) * Math.PI * 2
    const wobble = w.theme === 'daytona_oval' ? 0.0 : (Math.sin(a * 3) * 26 + Math.cos(a * 2) * 18)
    const x = Math.cos(a) * (rx + wobble)
    const z = Math.sin(a) * (rz + wobble * 0.7)
    const y = (Math.sin(a * 2) * 6.5 + Math.cos(a * 3) * 3.2) * w.elev_scale
    pts.push(new T.Vector3(x, y, z))
  }}
  const curve = new T.CatmullRomCurve3(pts, true, 'catmullrom', 0.5)
  activeTrackPts2D = curve.getPoints(96).map(p => [p.x, p.z])
  return curve
}}

function sampleFrame(curve, u, bankScale) {{
  const uu = ((u % 1) + 1) % 1
  const p = curve.getPointAt(uu)
  const tang = curve.getTangentAt(uu).normalize()
  const nextTang = curve.getTangentAt((uu + 0.01) % 1).normalize()
  const curv = tang.clone().cross(nextTang).y
  const up = new T.Vector3(0, 1, 0)
  const right = new T.Vector3().crossVectors(tang, up).normalize()
  const bank = Math.max(-0.52, Math.min(0.52, curv * 18.0 * bankScale))
  const bankedRight = right.clone().applyAxisAngle(tang, bank)
  const bankedUp = new T.Vector3().crossVectors(bankedRight, tang).normalize()
  return {{ pos: p, tang, right: bankedRight, up: bankedUp, bank }}
}}

function buildRoadRibbon(curve, world) {{
  const segs = 220
  const halfW = world.theme === 'daytona_oval' ? 11.5 : 8.8
  const positions = []
  const uvs = []
  const indices = []
  for (let i = 0; i <= segs; i++) {{
    const u = i / segs
    const fr = sampleFrame(curve, u, world.bank_scale)
    const pL = fr.pos.clone().addScaledVector(fr.right, -halfW)
    const pR = fr.pos.clone().addScaledVector(fr.right, halfW)
    positions.push(pL.x, pL.y, pL.z, pR.x, pR.y, pR.z)
    uvs.push(0, u, 1, u)
    if (i < segs) {{
      const a = i * 2, b = a + 1, c = a + 2, d = a + 3
      indices.push(a, b, c, b, d, c)
    }}
  }}
  const geo = new T.BufferGeometry()
  geo.setAttribute('position', new T.Float32BufferAttribute(positions, 3))
  geo.setAttribute('uv', new T.Float32BufferAttribute(uvs, 2))
  geo.setIndex(indices)
  geo.computeVertexNormals()
  const mat = new T.MeshStandardMaterial({{
    map: makeRoadTexture(world),
    roughness: (world.theme === 'highway_night' || world.theme === 'suzuka_storm' || world.theme === 'cyberpunk_underpass') ? 0.14 : 0.45,
    metalness: world.theme === 'orbital_galaxy' ? 0.65 : 0.22,
    emissive: new T.Color(world.accent_color),
    emissiveIntensity: world.theme === 'orbital_galaxy' || world.theme === 'fernwater_creek' ? 0.25 : 0.05,
  }})
  return new T.Mesh(geo, mat)
}}

function clearGroup(g) {{
  while (g.children.length) {{
    const ch = g.children[0]
    g.remove(ch)
  }}
}}

// ---------------------------------------------------------------------------
// Distinct 3D World Builders (All 12 Biomes!)
// ---------------------------------------------------------------------------
function rebuildWorldScene(worldId) {{
  clearGroup(worldGroup)
  activeDynamicItems = []
  const w = WORLDS[worldId]
  const rng = makeRng(worldId.split('').reduce((a, c) => a * 31 + c.charCodeAt(0), 7))

  // Sky & Fog & Lighting
  scene.fog = new T.FogExp2(w.fog_color, w.fog_density)
  skyUniforms.uTop.value.set(w.sky_top)
  skyUniforms.uHorizon.value.set(w.sky_horizon)
  skyUniforms.uSunCol.value.set(w.sun_color)
  skyUniforms.uStars.value = (w.theme === 'orbital_galaxy' ? 1.0 : (w.theme === 'highway_night' || w.theme === 'suzuka_storm' || w.theme === 'fernwater_creek' ? 0.55 : 0.0))
  skyUniforms.uSunSize.value = (w.theme === 'monza_sunset' || w.theme === 'tropical_lagoon' || w.theme === 'desert_dunes') ? 0.14 : 0.045
  skyUniforms.uFlash.value = 0.0
  hemiLight.intensity = w.ambient
  dirLight.color.set(w.sun_color)
  dirLight.intensity = w.ambient * 2.0

  activeSpline = buildSplineForWorld(w)
  worldGroup.add(buildRoadRibbon(activeSpline, w))

  // Ground plane tailored per world (skip solid floor for Orbital Ring Galaxy!)
  if (w.theme !== 'orbital_galaxy') {{
    const groundColors = {{
      highway_night: 0x070a12, fernwater_creek: 0x07261f, daytona_oval: 0x2f5e2c,
      monza_sunset: 0x2c3b20, suzuka_storm: 0x09121e, alpine_snow: 0xdcebf8,
      volcanic_canyon: 0x3b0b04, ocean_trench: 0x031829, tropical_lagoon: 0x047885,
      desert_dunes: 0xc9813b, cyberpunk_underpass: 0x0d0b16,
    }}
    const gMat = new T.MeshStandardMaterial({{
      color: groundColors[w.theme] ?? 0x111622,
      roughness: (w.theme === 'tropical_lagoon' || w.theme === 'fernwater_creek') ? 0.12 : 0.85,
      metalness: (w.theme === 'tropical_lagoon') ? 0.45 : 0.08,
      emissive: w.theme === 'volcanic_canyon' ? new T.Color('#b82800') : (w.theme === 'tropical_lagoon' ? new T.Color('#004d5c') : new T.Color(0x000000)),
      emissiveIntensity: w.theme === 'volcanic_canyon' ? 0.55 : 0.35,
    }})
    const ground = new T.Mesh(new T.PlaneGeometry(1400, 1400), gMat)
    ground.rotation.x = -Math.PI / 2; ground.position.y = -10.5
    worldGroup.add(ground)
  }}

  const accentMat = new T.MeshBasicMaterial({{ color: w.accent_color }})
  const altMat = new T.MeshBasicMaterial({{ color: w.accent_alt }})

  // Place iconic world-specific 3D architecture along the circuit!
  for (let i = 0; i < 48; i++) {{
    const u = i / 48
    const fr = sampleFrame(activeSpline, u, w.bank_scale)
    const side = (i % 2 === 0) ? 1 : -1

    if (w.theme === 'highway_night') {{
      // Expressway light gantries & neon skyscrapers
      if (i % 3 === 0) {{
        const arch = new T.Group()
        arch.position.copy(fr.pos); arch.lookAt(fr.pos.clone().add(fr.tang))
        const pL = new T.Mesh(new T.BoxGeometry(0.6, 11, 0.6), new T.MeshStandardMaterial({{ color: 0x263248 }})); pL.position.set(-10.5, 5.5, 0)
        const pR = pL.clone(); pR.position.x = 10.5
        const top = new T.Mesh(new T.BoxGeometry(21.6, 0.8, 0.8), new T.MeshStandardMaterial({{ color: 0x263248 }})); top.position.set(0, 11, 0)
        const sign = new T.Mesh(new T.BoxGeometry(9.0, 2.1, 0.3), i % 6 === 0 ? accentMat : altMat); sign.position.set(0, 10.4, 0.5)
        arch.add(pL, pR, top, sign); worldGroup.add(arch)
      }}
      const bh = 30 + rng() * 72
      const bw = 14 + rng() * 14
      const bldg = new T.Mesh(new T.BoxGeometry(bw, bh, bw), new T.MeshStandardMaterial({{ color: 0x0e172a, roughness: 0.35, emissive: i % 3 === 0 ? 0x0b2a44 : 0x221036, emissiveIntensity: 0.75 }}))
      bldg.position.copy(fr.pos).addScaledVector(fr.right, side * (22 + rng() * 20)); bldg.position.y = bh / 2 - 10
      const strip = new T.Mesh(new T.BoxGeometry(bw + 0.4, 1.4, bw + 0.4), i % 2 === 0 ? accentMat : altMat)
      strip.position.copy(bldg.position); strip.position.y = bh - 12
      worldGroup.add(bldg, strip)
    }} else if (w.theme === 'fernwater_creek') {{
      // Multi-frond glowing forest ferns, mossy boulders & towering cedar trunks
      const treePos = fr.pos.clone().addScaledVector(fr.right, side * (13 + rng() * 16))
      const trunk = new T.Mesh(new T.CylinderGeometry(0.55, 0.9, 24 + rng() * 14, 7), new T.MeshStandardMaterial({{ color: 0x1e1612, roughness: 0.9 }}))
      trunk.position.copy(treePos); trunk.position.y += 10
      worldGroup.add(trunk)
      // Fern cluster
      const fernPos = fr.pos.clone().addScaledVector(fr.right, side * (10.5 + rng() * 4))
      const fMat = new T.MeshStandardMaterial({{ color: 0x148c62, emissive: 0x0a5e4a, emissiveIntensity: 0.55, roughness: 0.6 }})
      for (let f = 0; f < 5; f++) {{
        const frond = new T.Mesh(new T.ConeGeometry(1.1, 4.8, 5), fMat)
        frond.position.copy(fernPos); frond.position.y += 1.6
        frond.rotation.set(0.65, (f / 5) * Math.PI * 2, 0.4)
        worldGroup.add(frond)
      }}
      // Glowing mossy boulder
      const rock = new T.Mesh(new T.DodecahedronGeometry(2.4 + rng() * 1.8, 0), new T.MeshStandardMaterial({{ color: 0x1a3832, emissive: 0x0d5c4c, emissiveIntensity: 0.45, roughness: 0.85 }}))
      rock.position.copy(fr.pos).addScaledVector(fr.right, -side * (11.5 + rng() * 6)); rock.position.y -= 0.4
      worldGroup.add(rock)
    }} else if (w.theme === 'daytona_oval') {{
      // Tiered grandstands & tall stadium floodlight towers
      if (i % 2 === 0) {{
        const stand = new T.Group()
        stand.position.copy(fr.pos).addScaledVector(fr.right, 24)
        stand.lookAt(fr.pos.clone().add(fr.tang))
        const base = new T.Mesh(new T.BoxGeometry(16, 14, 22), new T.MeshStandardMaterial({{ color: 0x3b4d6b, roughness: 0.55 }}))
        base.position.y = 6
        const roof = new T.Mesh(new T.BoxGeometry(18, 1.2, 23), new T.MeshStandardMaterial({{ color: 0xdbe6f5 }}))
        roof.position.y = 14
        const trim = new T.Mesh(new T.BoxGeometry(1.0, 2.2, 22), accentMat)
        trim.position.set(-8.1, 12.2, 0)
        stand.add(base, roof, trim); worldGroup.add(stand)
      }}
      if (i % 6 === 0) {{
        const pole = new T.Mesh(new T.CylinderGeometry(0.4, 0.5, 28, 6), new T.MeshStandardMaterial({{ color: 0x9aa8bd }}))
        pole.position.copy(fr.pos).addScaledVector(fr.right, -18); pole.position.y += 12
        const lamp = new T.Mesh(new T.BoxGeometry(5.5, 2.2, 1.2), new T.MeshBasicMaterial({{ color: 0xfff3d4 }}))
        lamp.position.copy(pole.position); lamp.position.y += 14
        worldGroup.add(pole, lamp)
      }}
    }} else if (w.theme === 'monza_sunset') {{
      // Tall Mediterranean cypress trees + Monza overhead timing gantry
      for (const sgn of [-1, 1]) {{
        const h = 14 + rng() * 10
        const cy = new T.Mesh(new T.ConeGeometry(2.1, h, 8), new T.MeshStandardMaterial({{ color: 0x1a381d, roughness: 0.85 }}))
        cy.position.copy(fr.pos).addScaledVector(fr.right, sgn * (14 + rng() * 14)); cy.position.y += h / 2 - 2
        worldGroup.add(cy)
      }}
      if (i % 12 === 0) {{
        const g = new T.Group(); g.position.copy(fr.pos); g.lookAt(fr.pos.clone().add(fr.tang))
        const bar = new T.Mesh(new T.BoxGeometry(22, 2.6, 1.4), accentMat); bar.position.set(0, 9.5, 0)
        const p1 = new T.Mesh(new T.BoxGeometry(0.9, 10, 0.9), altMat); p1.position.set(-10.5, 5, 0)
        const p2 = p1.clone(); p2.position.x = 10.5
        g.add(bar, p1, p2); worldGroup.add(g)
      }}
    }} else if (w.theme === 'suzuka_storm') {{
      // Illuminated red/blue LED trackside walls & floodlights
      const bar = new T.Mesh(new T.BoxGeometry(0.6, 1.4, 14), i % 2 === 0 ? accentMat : altMat)
      bar.position.copy(fr.pos).addScaledVector(fr.right, side * 10.2); bar.lookAt(fr.pos.clone().add(fr.tang).addScaledVector(fr.right, side * 10.2))
      worldGroup.add(bar)
      if (i % 4 === 0) {{
        const pole = new T.Mesh(new T.CylinderGeometry(0.25, 0.3, 14, 6), new T.MeshStandardMaterial({{ color: 0x2b364f }}))
        pole.position.copy(fr.pos).addScaledVector(fr.right, -side * 12); pole.position.y += 6.5
        const head = new T.Mesh(new T.BoxGeometry(2.6, 0.7, 0.9), new T.MeshBasicMaterial({{ color: 0x8ad4ff }}))
        head.position.copy(pole.position); head.position.y += 7
        worldGroup.add(pole, head)
      }}
    }} else if (w.theme === 'alpine_snow') {{
      // Jagged snow peaks + frosted alpine pines + bright orange snow poles
      const peakH = 42 + rng() * 55
      const peak = new T.Mesh(new T.ConeGeometry(24 + rng() * 16, peakH, 5), new T.MeshStandardMaterial({{ color: 0xdbeeff, roughness: 0.72 }}))
      peak.position.copy(fr.pos).addScaledVector(fr.right, side * (46 + rng() * 26)); peak.position.y = peakH / 2 - 12
      worldGroup.add(peak)
      const pine = new T.Mesh(new T.ConeGeometry(3.2, 13 + rng() * 6, 7), new T.MeshStandardMaterial({{ color: 0x214a4f, roughness: 0.8 }}))
      const cap = new T.Mesh(new T.ConeGeometry(2.1, 5.5, 7), new T.MeshStandardMaterial({{ color: 0xf4f9ff }}))
      pine.position.copy(fr.pos).addScaledVector(fr.right, -side * (14 + rng() * 8)); pine.position.y += 4
      cap.position.copy(pine.position); cap.position.y += 4.5
      const marker = new T.Mesh(new T.CylinderGeometry(0.16, 0.16, 3.6, 6), accentMat)
      marker.position.copy(fr.pos).addScaledVector(fr.right, side * 9.8); marker.position.y += 1.6
      worldGroup.add(pine, cap, marker)
    }} else if (w.theme === 'volcanic_canyon') {{
      // Hexagonal dark basalt columns + incandescent magma pools
      for (const sgn of [-1, 1]) {{
        const h = 22 + rng() * 44
        const col = new T.Mesh(new T.CylinderGeometry(4.4, 4.8, h, 6), new T.MeshStandardMaterial({{ color: 0x241d21, roughness: 0.82, emissive: 0x551400, emissiveIntensity: 0.55 }}))
        col.position.copy(fr.pos).addScaledVector(fr.right, sgn * (14.5 + rng() * 10)); col.position.y = h / 2 - 8
        const rim = new T.Mesh(new T.CylinderGeometry(4.6, 4.6, 1.2, 6), new T.MeshBasicMaterial({{ color: 0xff6a00 }}))
        rim.position.copy(fr.pos).addScaledVector(fr.right, sgn * (14.5 + rng() * 10)); rim.position.y = fr.pos.y - 1.2
        worldGroup.add(col, rim)
      }}
      const lava = new T.Mesh(new T.BoxGeometry(14, 0.8, 26), new T.MeshBasicMaterial({{ color: i % 2 === 0 ? 0xff6a00 : 0xffbe18 }}))
      lava.position.copy(fr.pos).addScaledVector(fr.right, side * 14.5); lava.position.y = fr.pos.y - 2.0
      worldGroup.add(lava)
    }} else if (w.theme === 'ocean_trench') {{
      // Glowing translucent jellyfish + hydrothermal chimney spires
      const jelly = new T.Group()
      const bell = new T.Mesh(new T.SphereGeometry(2.6 + rng() * 1.4, 14, 10, 0, Math.PI * 2, 0, Math.PI * 0.55), new T.MeshBasicMaterial({{ color: i % 2 === 0 ? 0x00f0ff : 0xc056ff, transparent: true, opacity: 0.72, side: T.DoubleSide }}))
      jelly.add(bell)
      for (let t = 0; t < 4; t++) {{
        const tent = new T.Mesh(new T.CylinderGeometry(0.08, 0.03, 5.5, 5), new T.MeshBasicMaterial({{ color: 0x8cfaff, transparent: true, opacity: 0.55 }}))
        tent.position.set(Math.cos(t * 1.57) * 1.1, -2.8, Math.sin(t * 1.57) * 1.1)
        jelly.add(tent)
      }}
      jelly.position.copy(fr.pos).addScaledVector(fr.right, side * (8 + rng() * 14)); jelly.position.y += 8 + rng() * 12
      worldGroup.add(jelly)
      activeDynamicItems.push({{ mesh: jelly, baseY: jelly.position.y, phase: i * 0.7, type: 'bob' }})
      // Thermal vent chimney
      const vent = new T.Mesh(new T.ConeGeometry(3.5, 16, 7), new T.MeshStandardMaterial({{ color: 0x0c2438, emissive: 0x004666, emissiveIntensity: 0.6 }}))
      vent.position.copy(fr.pos).addScaledVector(fr.right, -side * 18); vent.position.y -= 2
      worldGroup.add(vent)
    }} else if (w.theme === 'tropical_lagoon') {{
      // Silhouetted arching palm trees with neon magenta/cyan frond glow
      const palm = new T.Group()
      palm.position.copy(fr.pos).addScaledVector(fr.right, side * (13 + rng() * 10))
      const trunk = new T.Mesh(new T.CylinderGeometry(0.35, 0.65, 15, 7), new T.MeshStandardMaterial({{ color: 0x2a1830 }}))
      trunk.position.y = 7; trunk.rotation.z = side * 0.22
      palm.add(trunk)
      for (let f = 0; f < 6; f++) {{
        const frond = new T.Mesh(new T.ConeGeometry(1.1, 6.2, 4), new T.MeshStandardMaterial({{ color: 0x164a4f, emissive: f % 2 === 0 ? 0x00ffd5 : 0xff2ea6, emissiveIntensity: 0.45 }}))
        frond.position.set(-side * 1.6, 14.2, 0)
        frond.rotation.set(0.95, (f / 6) * Math.PI * 2, 0)
        palm.add(frond)
      }}
      worldGroup.add(palm)
    }} else if (w.theme === 'orbital_galaxy') {{
      // Holographic glowing halo arches + orbiting crystalline asteroids
      if (i % 3 === 0) {{
        const ring = new T.Mesh(new T.TorusGeometry(12.5, 0.35, 8, 28, Math.PI * 1.15), i % 6 === 0 ? accentMat : altMat)
        ring.position.copy(fr.pos); ring.lookAt(fr.pos.clone().add(fr.tang))
        ring.rotation.z = -0.25
        worldGroup.add(ring)
      }}
      const ast = new T.Mesh(new T.OctahedronGeometry(2.5 + rng() * 4.5, 0), new T.MeshStandardMaterial({{ color: 0x3b4166, metalness: 0.65, roughness: 0.35, emissive: 0x201545 }}))
      ast.position.copy(fr.pos).addScaledVector(fr.right, side * (22 + rng() * 28)); ast.position.y += (rng() - 0.3) * 28
      worldGroup.add(ast)
      activeDynamicItems.push({{ mesh: ast, baseY: ast.position.y, phase: i, type: 'spin' }})
    }} else if (w.theme === 'desert_dunes') {{
      // Sweeping golden dunes + glowing solar power concentrator towers
      const dune = new T.Mesh(new T.ConeGeometry(28 + rng() * 18, 18 + rng() * 14, 12), new T.MeshStandardMaterial({{ color: 0xd98a3b, roughness: 0.92 }}))
      dune.scale.set(1.6, 0.7, 1.0)
      dune.position.copy(fr.pos).addScaledVector(fr.right, side * (36 + rng() * 22)); dune.position.y -= 5
      worldGroup.add(dune)
      if (i % 6 === 0) {{
        const tower = new T.Mesh(new T.CylinderGeometry(1.2, 2.0, 32, 8), new T.MeshStandardMaterial({{ color: 0xd4d0c8 }}))
        tower.position.copy(fr.pos).addScaledVector(fr.right, -side * 24); tower.position.y += 10
        const beacon = new T.Mesh(new T.SphereGeometry(2.8, 12, 10), new T.MeshBasicMaterial({{ color: 0xfff3a8 }}))
        beacon.position.copy(tower.position); beacon.position.y += 17
        worldGroup.add(tower, beacon)
      }}
    }} else if (w.theme === 'cyberpunk_underpass') {{
      // Brutalist concrete viaduct columns, overhead girders & glowing neon billboards
      const g = new T.Group(); g.position.copy(fr.pos); g.lookAt(fr.pos.clone().add(fr.tang))
      const conc = new T.MeshStandardMaterial({{ color: 0x222230, roughness: 0.78 }})
      const pL = new T.Mesh(new T.BoxGeometry(2.2, 15, 2.2), conc); pL.position.set(-11.2, 6.5, 0)
      const pR = pL.clone(); pR.position.x = 11.2
      const roof = new T.Mesh(new T.BoxGeometry(26, 2.2, 3.6), conc); roof.position.set(0, 14.5, 0)
      const neonRoof = new T.Mesh(new T.BoxGeometry(16, 0.35, 0.6), i % 2 === 0 ? accentMat : altMat); neonRoof.position.set(0, 13.2, 0)
      const board = new T.Mesh(new T.BoxGeometry(0.4, 5.5, 4.2), i % 2 === 0 ? altMat : accentMat)
      board.position.set(side * 9.8, 6.2, 0)
      g.add(pL, pR, roof, neonRoof, board)
      worldGroup.add(g)
    }}
  }}

  // World-exclusive giant hero landmarks (placed cleanly along forward horizon!)
  if (w.theme === 'suzuka_storm') {{
    // Giant illuminated Suzuka Ferris Wheel looming above the curve ahead
    const wheel = new T.Group()
    const wf = sampleFrame(activeSpline, 0.25, w.bank_scale)
    wheel.position.copy(wf.pos).addScaledVector(wf.right, -38).add(new T.Vector3(0, 46, 0))
    wheel.lookAt(sampleFrame(activeSpline, 0.14, w.bank_scale).pos)
    wheel.add(new T.Mesh(new T.TorusGeometry(38, 1.3, 10, 48), altMat))
    wheel.add(new T.Mesh(new T.TorusGeometry(30, 0.65, 8, 48), accentMat))
    for (let k = 0; k < 16; k++) {{
      const a = (k / 16) * Math.PI * 2
      const spoke = new T.Mesh(new T.CylinderGeometry(0.28, 0.28, 76, 5), new T.MeshBasicMaterial({{ color: 0x72b6ff }}))
      spoke.rotation.z = a; wheel.add(spoke)
      const pod = new T.Mesh(new T.BoxGeometry(3.5, 3.5, 3.5), k % 2 === 0 ? accentMat : altMat)
      pod.position.set(Math.cos(a) * 38, Math.sin(a) * 38, 0); wheel.add(pod)
    }}
    worldGroup.add(wheel)
    activeDynamicItems.push({{ mesh: wheel, type: 'wheel' }})
  }} else if (w.theme === 'orbital_galaxy') {{
    // Giant Ringed Gas Planet floating majestically in the orbital sky ahead!
    const planet = new T.Group()
    const pCanvas = document.createElement('canvas'); pCanvas.width = 256; pCanvas.height = 128
    const pg = pCanvas.getContext('2d')
    const grd = pg.createLinearGradient(0, 0, 0, 128)
    grd.addColorStop(0, '#4f3278'); grd.addColorStop(0.28, '#d49a6a'); grd.addColorStop(0.52, '#f5d9a6'); grd.addColorStop(0.74, '#a66aa8'); grd.addColorStop(1, '#2a1a4c')
    pg.fillStyle = grd; pg.fillRect(0, 0, 256, 128)
    const pTex = new T.CanvasTexture(pCanvas); pTex.colorSpace = T.SRGBColorSpace
    planet.add(new T.Mesh(new T.SphereGeometry(56, 32, 24), new T.MeshBasicMaterial({{ map: pTex }})))
    const pRing = new T.Mesh(new T.RingGeometry(74, 128, 64), new T.MeshBasicMaterial({{ color: 0x9de6ff, transparent: true, opacity: 0.72, side: T.DoubleSide }}))
    pRing.rotation.set(1.18, 0.30, 0.18)
    planet.add(pRing)
    worldGroup.add(planet)
    activeDynamicItems.push({{ mesh: planet, type: 'sky_planet' }})
  }}

  // Floating 3D particle swarm (fireflies / embers / snow / stars / marine snow)
  const pCount = 260
  const pPos = new Float32Array(pCount * 3)
  for (let i = 0; i < pCount; i++) {{
    const fr = sampleFrame(activeSpline, rng(), w.bank_scale)
    pPos[i * 3] = fr.pos.x + (rng() - 0.5) * 45
    pPos[i * 3 + 1] = fr.pos.y + 1 + rng() * 22
    pPos[i * 3 + 2] = fr.pos.z + (rng() - 0.5) * 45
  }}
  const pGeo = new T.BufferGeometry()
  pGeo.setAttribute('position', new T.BufferAttribute(pPos, 3))
  const pColors = {{
    fernwater_creek: 0x3effd2, volcanic_canyon: 0xff7b1a, alpine_snow: 0xffffff,
    ocean_trench: 0x52f2ff, orbital_galaxy: 0xd4b5ff, cyberpunk_underpass: 0xff2ea6,
  }}
  const pMat = new T.PointsMaterial({{ color: pColors[w.theme] ?? new T.Color(w.accent_color), size: w.theme === 'alpine_snow' ? 0.9 : 1.15, transparent: true, opacity: 0.85, blending: T.AdditiveBlending, depthWrite: false }})
  const ptsMesh = new T.Points(pGeo, pMat)
  worldGroup.add(ptsMesh)
  activeDynamicItems.push({{ mesh: ptsMesh, type: 'particles' }})

  // Build Hero Car + 4 Pack Rivals
  activeVehicles = []
  const liveries = [
    [w.accent_color, w.accent_alt, true, 0.0, 0.0],
    ['#e6192e', '#ffffff', false, 0.022, -3.2],
    ['#1d8cf8', '#22e6d6', false, 0.044, 3.0],
    ['#ffb830', '#111622', false, 0.972, 2.8],
    ['#a855f7', '#00ffd5', false, 0.950, -3.0],
  ]
  liveries.forEach(([body, acc, isHero, uOff, lane]) => {{
    const car = buildHeroCar(body, acc, isHero)
    worldGroup.add(car)
    activeVehicles.push({{ mesh: car, isHero, uOff, lane }})
  }})
}}

// ---------------------------------------------------------------------------
// Dynamic Physics-Law Visual Cues Attached Around Hero Car
// ---------------------------------------------------------------------------
function rebuildPhysicsVfx(physicsId) {{
  clearGroup(physicsVfxGroup)
  const p = PHYSICS[physicsId]
  if (p.visual_cue === 'aero_vortex_ribbons') {{
    const mat = new T.MeshBasicMaterial({{ color: 0x45f5ff, transparent: true, opacity: 0.65, side: T.DoubleSide, blending: T.AdditiveBlending }})
    for (const sx of [-1.05, 1.05]) {{
      const rib = new T.Mesh(new T.CylinderGeometry(0.05, 0.24, 9.5, 8, 1, true), mat)
      rib.rotation.x = Math.PI / 2; rib.position.set(sx, 1.22, 6.8)
      physicsVfxGroup.add(rib)
    }}
  }} else if (p.visual_cue === 'elastic_shock_rings' || p.visual_cue === 'viscous_wake_ripples') {{
    const col = p.visual_cue === 'elastic_shock_rings' ? 0xffcb38 : 0x38f2ff
    for (let i = 0; i < 3; i++) {{
      const ring = new T.Mesh(new T.RingGeometry(1.4 + i * 1.1, 1.65 + i * 1.1, 32), new T.MeshBasicMaterial({{ color: col, transparent: true, opacity: 0.55 - i * 0.14, side: T.DoubleSide, blending: T.AdditiveBlending }}))
      ring.rotation.x = -Math.PI / 2; ring.position.y = 0.2
      physicsVfxGroup.add(ring)
    }}
  }} else if (p.visual_cue === 'bullet_time_shockwaves') {{
    for (let i = 0; i < 3; i++) {{
      const ring = new T.Mesh(new T.TorusGeometry(2.1 + i * 0.9, 0.08, 8, 36), new T.MeshBasicMaterial({{ color: i % 2 === 0 ? 0xffcf33 : 0x22e6d6, transparent: true, opacity: 0.62 - i * 0.14, blending: T.AdditiveBlending }}))
      ring.position.set(0, 0.95, 1.8 + i * 2.2)
      physicsVfxGroup.add(ring)
    }}
  }} else if (p.visual_cue === 'crosswind_streaks') {{
    const mat = new T.MeshBasicMaterial({{ color: 0xe6f4ff, transparent: true, opacity: 0.45, blending: T.AdditiveBlending }})
    for (let i = 0; i < 14; i++) {{
      const s = new T.Mesh(new T.BoxGeometry(10, 0.07, 0.07), mat)
      s.position.set((i % 3 - 1) * 5, 0.8 + (i % 5) * 1.1, (i - 7) * 1.4)
      s.rotation.y = 0.25
      physicsVfxGroup.add(s)
    }}
  }} else if (p.visual_cue === 'ice_drift_skid') {{
    const mat = new T.MeshBasicMaterial({{ color: 0x8ef3ff, transparent: true, opacity: 0.55, side: T.DoubleSide, blending: T.AdditiveBlending }})
    for (const sx of [-0.95, 0.95]) {{
      const skid = new T.Mesh(new T.PlaneGeometry(0.32, 12), mat)
      skid.rotation.x = -Math.PI / 2; skid.position.set(sx, 0.12, 6.2)
      physicsVfxGroup.add(skid)
    }}
  }} else if (p.visual_cue === 'lunar_float_arc') {{
    const mat = new T.MeshBasicMaterial({{ color: 0xd0d8e8, transparent: true, opacity: 0.45, blending: T.AdditiveBlending }})
    for (let i = 0; i < 10; i++) {{
      const puff = new T.Mesh(new T.SphereGeometry(0.55 + i * 0.14, 8, 8), mat)
      puff.position.set((i % 2 === 0 ? -0.9 : 0.9), -0.35 - i * 0.08, 2.6 + i * 0.95)
      physicsVfxGroup.add(puff)
    }}
  }}
}}

// ---------------------------------------------------------------------------
// Ordered 10-Layer Composable Post-FX Pipeline
// ---------------------------------------------------------------------------
function runPostFxPipeline(recipe, t, telemetry) {{
  const wSpec = WORLDS[recipe.world_id]
  const pSpec = PHYSICS[recipe.physics_id]
  fxCtx.clearRect(0, 0, W, H)
  fxCtx.drawImage(glCanvas, 0, 0, W, H)

  for (const fx of (recipe.postfx_stack || [])) {{
    if (!fx.enabled || fx.strength <= 0.01) continue
    const s = fx.strength

    if (fx.id === 'wet_reflections') {{
      tmpCtx.clearRect(0, 0, W, H); tmpCtx.drawImage(fxCanvas, 0, 0)
      fxCtx.save()
      fxCtx.beginPath(); fxCtx.rect(0, H * 0.58, W, H * 0.42); fxCtx.clip()
      fxCtx.globalAlpha = 0.34 * s
      fxCtx.globalCompositeOperation = 'screen'
      fxCtx.translate(0, H * 1.16)
      fxCtx.scale(1, -0.82)
      fxCtx.drawImage(tmpCanvas, 0, 0)
      fxCtx.restore()
      // Subtle specular shimmer streaks on lower wet road
      fxCtx.save()
      fxCtx.globalCompositeOperation = 'screen'
      fxCtx.fillStyle = wSpec.accent_color
      fxCtx.globalAlpha = 0.09 * s
      for (let i = 0; i < 24; i++) {{
        const y = H * 0.62 + ((i * 37 + t * 80) % (H * 0.36))
        const x = ((i * 197) % W) - 40
        fxCtx.fillRect(x, y, 60 + (i % 5) * 32, 2.2)
      }}
      fxCtx.restore()
    }} else if (fx.id === 'rain_streak_particles') {{
      fxCtx.save()
      const isSnow = wSpec.theme === 'alpine_snow'
      const count = Math.round(180 * s)
      const windTilt = (pSpec.crosswind_mps > 5 ? 24 : 7)
      fxCtx.strokeStyle = isSnow ? 'rgba(240,248,255,0.72)' : 'rgba(195,230,255,0.52)'
      fxCtx.lineWidth = isSnow ? 2.4 : 1.4
      fxCtx.beginPath()
      for (let i = 0; i < count; i++) {{
        const rx = ((i * 733 + t * (280 + (i % 5) * 90)) % (W + 80)) - 40
        const ry = ((i * 419 + t * (920 + (i % 7) * 140)) % (H + 80)) - 40
        const len = isSnow ? 5 : (22 + (i % 4) * 12)
        fxCtx.moveTo(rx, ry)
        fxCtx.lineTo(rx - windTilt, ry + len)
      }}
      fxCtx.stroke()
      fxCtx.restore()
    }} else if (fx.id === 'bloom_halation') {{
      lowCtx.clearRect(0, 0, lowW, lowH)
      lowCtx.filter = 'blur(4px) brightness(1.35) contrast(1.25)'
      lowCtx.drawImage(fxCanvas, 0, 0, lowW, lowH)
      lowCtx.filter = 'none'
      fxCtx.save()
      fxCtx.globalCompositeOperation = 'screen'
      fxCtx.globalAlpha = 0.48 * s
      fxCtx.drawImage(lowCanvas, 0, 0, W, H)
      fxCtx.restore()
    }} else if (fx.id === 'chromatic_speed_split') {{
      const shift = Math.max(2, Math.round(7 * s))
      const img = fxCtx.getImageData(0, 0, W, H)
      const src = img.data
      const out = new Uint8ClampedArray(src)
      for (let y = 0; y < H; y++) {{
        const row = y * W * 4
        for (let x = shift; x < W - shift; x++) {{
          const i = row + x * 4
          out[i]     = src[i - shift * 4]     // R shifted
          out[i + 2] = src[i + shift * 4 + 2] // B shifted opposite
        }}
      }}
      img.data.set(out)
      fxCtx.putImageData(img, 0, 0)
    }} else if (fx.id === 'vhs_scanlines') {{
      fxCtx.save()
      fxCtx.fillStyle = `rgba(0,0,0,${{(0.28 * s).toFixed(3)}})`
      for (let y = 0; y < H; y += 3) fxCtx.fillRect(0, y, W, 1.3)
      // Subtle VHS tracking bar
      const barY = ((t * 90) % H)
      fxCtx.fillStyle = `rgba(255,255,255,${{(0.08 * s).toFixed(3)}})`
      fxCtx.fillRect(0, barY, W, 5)
      // Retro REC stamp
      fxCtx.font = '700 18px Menlo, monospace'
      fxCtx.fillStyle = `rgba(255,255,255,${{(0.82 * s).toFixed(2)}})`
      fxCtx.fillText('PLAY ▶   SP  1994-12-27', 26, 40)
      fxCtx.restore()
    }} else if (fx.id === 'neon_edge_sobel') {{
      lowCtx.clearRect(0, 0, lowW, lowH)
      lowCtx.drawImage(fxCanvas, 0, 0, lowW, lowH)
      const img = lowCtx.getImageData(0, 0, lowW, lowH)
      const d = img.data
      const lum = new Float32Array(lowW * lowH)
      for (let i = 0; i < lum.length; i++) lum[i] = 0.299 * d[i * 4] + 0.587 * d[i * 4 + 1] + 0.114 * d[i * 4 + 2]
      const out = lowCtx.createImageData(lowW, lowH)
      const o = out.data
      const c1 = new T.Color(wSpec.accent_color)
      const rC = Math.round(c1.r * 255), gC = Math.round(c1.g * 255), bC = Math.round(c1.b * 255)
      for (let y = 1; y < lowH - 1; y++) {{
        for (let x = 1; x < lowW - 1; x++) {{
          const idx = y * lowW + x
          const gx = -lum[idx - lowW - 1] + lum[idx - lowW + 1] - 2 * lum[idx - 1] + 2 * lum[idx + 1] - lum[idx + lowW - 1] + lum[idx + lowW + 1]
          const gy = -lum[idx - lowW - 1] - 2 * lum[idx - lowW] - lum[idx - lowW + 1] + lum[idx + lowW - 1] + 2 * lum[idx + lowW] + lum[idx + lowW + 1]
          const mag = Math.min(255, Math.sqrt(gx * gx + gy * gy) * 1.45)
          if (mag > 42) {{
            const k = idx * 4
            o[k] = rC; o[k + 1] = gC; o[k + 2] = bC; o[k + 3] = Math.min(255, Math.round(mag * s))
          }}
        }}
      }}
      lowCtx.putImageData(out, 0, 0)
      fxCtx.save()
      fxCtx.globalCompositeOperation = 'screen'
      fxCtx.drawImage(lowCanvas, 0, 0, W, H)
      fxCtx.restore()
    }} else if (fx.id === 'thermal_vision') {{
      const img = fxCtx.getImageData(0, 0, W, H)
      const d = img.data
      const inv = 1 - s
      for (let i = 0; i < d.length; i += 4) {{
        const l = Math.min(255, Math.round(0.299 * d[i] + 0.587 * d[i + 1] + 0.114 * d[i + 2]))
        d[i]     = Math.round(d[i] * inv + THERMAL_LUT[l * 3] * s)
        d[i + 1] = Math.round(d[i + 1] * inv + THERMAL_LUT[l * 3 + 1] * s)
        d[i + 2] = Math.round(d[i + 2] * inv + THERMAL_LUT[l * 3 + 2] * s)
      }}
      fxCtx.putImageData(img, 0, 0)
    }} else if (fx.id === 'volumetric_god_rays') {{
      const sx = wSpec.sun_pos[0] * W
      const sy = wSpec.sun_pos[1] * H
      fxCtx.save()
      fxCtx.globalCompositeOperation = 'screen'
      const grd = fxCtx.createRadialGradient(sx, sy, 12, sx, sy, W * 0.62)
      grd.addColorStop(0, wSpec.sun_color)
      grd.addColorStop(0.35, wSpec.accent_color)
      grd.addColorStop(1, 'rgba(0,0,0,0)')
      fxCtx.globalAlpha = 0.26 * s
      fxCtx.fillStyle = grd
      fxCtx.fillRect(0, 0, W, H)
      // Diagonal volumetric ray shafts
      for (let i = 0; i < 6; i++) {{
        const ang = 0.35 + i * 0.22 + Math.sin(t * 0.4 + i) * 0.04
        fxCtx.beginPath()
        fxCtx.moveTo(sx, sy)
        fxCtx.lineTo(sx + Math.cos(ang - 0.05) * W * 1.1, sy + Math.sin(ang - 0.05) * H * 1.4)
        fxCtx.lineTo(sx + Math.cos(ang + 0.05) * W * 1.1, sy + Math.sin(ang + 0.05) * H * 1.4)
        fxCtx.closePath()
        fxCtx.fillStyle = wSpec.sun_color
        fxCtx.globalAlpha = 0.075 * s
        fxCtx.fill()
      }}
      fxCtx.restore()
    }} else if (fx.id === 'telemetry_race_hud') {{
      fxCtx.save()
      fxCtx.globalAlpha = Math.min(1, s)
      // Bottom-left Telemetry Pod
      const bx = 26, by = H - 122
      fxCtx.fillStyle = 'rgba(7, 11, 20, 0.78)'
      fxCtx.strokeStyle = wSpec.accent_color
      fxCtx.lineWidth = 2
      fxCtx.beginPath(); fxCtx.roundRect(bx, by, 336, 98, 12); fxCtx.fill(); fxCtx.stroke()
      // Speed & Gear
      fxCtx.fillStyle = '#ffffff'
      fxCtx.font = 'italic 900 44px "Helvetica Neue", Arial, sans-serif'
      fxCtx.fillText(String(telemetry.mph), bx + 18, by + 54)
      fxCtx.font = '700 12px Menlo, monospace'; fxCtx.fillStyle = '#9cb4d6'
      fxCtx.fillText('MPH', bx + 104, by + 54)
      fxCtx.fillStyle = wSpec.accent_color
      fxCtx.font = '900 32px Menlo, monospace'
      fxCtx.fillText(`G${{telemetry.gear}}`, bx + 152, by + 52)
      // RPM bar
      const rpmFrac = Math.min(1, telemetry.rpm / 9000)
      fxCtx.fillStyle = 'rgba(255,255,255,0.14)'; fxCtx.fillRect(bx + 18, by + 68, 210, 10)
      fxCtx.fillStyle = wSpec.accent_color; fxCtx.fillRect(bx + 18, by + 68, 210 * rpmFrac, 10)
      fxCtx.fillStyle = '#dbe7ff'; fxCtx.font = '700 10.5px Menlo, monospace'
      fxCtx.fillText(`${{pSpec.name.toUpperCase()}} · ${{pSpec.gravity_mps2}} m/s²`, bx + 18, by + 91)
      // G-force circle
      const gx = bx + 286, gy = by + 48
      fxCtx.strokeStyle = 'rgba(255,255,255,0.3)'; fxCtx.lineWidth = 1.5
      fxCtx.beginPath(); fxCtx.arc(gx, gy, 28, 0, Math.PI * 2); fxCtx.stroke()
      fxCtx.fillStyle = '#ff2e63'
      fxCtx.beginPath(); fxCtx.arc(gx + telemetry.latG * 9, gy - telemetry.downG * 5, 5.5, 0, Math.PI * 2); fxCtx.fill()
      fxCtx.restore()
    }} else if (fx.id === 'animated_track_minimap') {{
      fxCtx.save()
      fxCtx.globalAlpha = Math.min(1, s)
      const mw = 172, mh = 128, mx = W - mw - 24, my = H - mh - 24
      fxCtx.fillStyle = 'rgba(7, 11, 20, 0.78)'
      fxCtx.strokeStyle = 'rgba(255,255,255,0.22)'
      fxCtx.lineWidth = 1.5
      fxCtx.beginPath(); fxCtx.roundRect(mx, my, mw, mh, 12); fxCtx.fill(); fxCtx.stroke()
      if (activeTrackPts2D.length) {{
        let minX = 1e9, maxX = -1e9, minZ = 1e9, maxZ = -1e9
        activeTrackPts2D.forEach(([x, z]) => {{ if (x < minX) minX = x; if (x > maxX) maxX = x; if (z < minZ) minZ = z; if (z > maxZ) maxZ = z }})
        const sc = Math.min((mw - 28) / (maxX - minX + 1), (mh - 28) / (maxZ - minZ + 1))
        const ox = mx + mw / 2 - ((minX + maxX) / 2) * sc
        const oy = my + mh / 2 - ((minZ + maxZ) / 2) * sc
        fxCtx.strokeStyle = 'rgba(255,255,255,0.75)'; fxCtx.lineWidth = 3.2
        fxCtx.beginPath()
        activeTrackPts2D.forEach(([x, z], i) => {{
          const px = ox + x * sc, py = oy + z * sc
          if (i === 0) fxCtx.moveTo(px, py); else fxCtx.lineTo(px, py)
        }})
        fxCtx.closePath(); fxCtx.stroke()
        // Vehicle pips
        activeVehicles.forEach(v => {{
          const px = ox + v.mesh.position.x * sc, py = oy + v.mesh.position.z * sc
          fxCtx.fillStyle = v.isHero ? '#ff2e63' : '#22e6d6'
          fxCtx.beginPath(); fxCtx.arc(px, py, v.isHero ? 5.2 : 3.4, 0, Math.PI * 2); fxCtx.fill()
        }})
      }}
      fxCtx.restore()
    }}
  }}
}}

// ---------------------------------------------------------------------------
// Active Recipe State & Deterministic Simulation Step
// ---------------------------------------------------------------------------
let currentRecipe = deepClone(RECIPES_24[0])
let loadedWorldId = null
let loadedPhysId = null

function syncSceneWithRecipe() {{
  if (loadedWorldId !== currentRecipe.world_id) {{
    rebuildWorldScene(currentRecipe.world_id)
    loadedWorldId = currentRecipe.world_id
  }}
  if (loadedPhysId !== currentRecipe.physics_id) {{
    rebuildPhysicsVfx(currentRecipe.physics_id)
    loadedPhysId = currentRecipe.physics_id
  }}
}}

function stepAndRender(tSec) {{
  syncSceneWithRecipe()
  const w = WORLDS[currentRecipe.world_id]
  const p = PHYSICS[currentRecipe.physics_id]
  const simT = tSec * p.time_scale * (currentRecipe.speed_multiplier || 1.0)
  const baseSpeed = 0.038 * (p.downforce_g > 1.8 ? 1.25 : 1.0) / (1 + p.fluid_drag * 0.12)

  // Storm lightning pulse on Suzuka
  skyUniforms.uFlash.value = (w.theme === 'suzuka_storm' && Math.sin(tSec * 2.1) > 0.94) ? 0.55 : 0.0

  // Animate dynamic world props
  activeDynamicItems.forEach(it => {{
    if (it.type === 'bob') it.mesh.position.y = it.baseY + Math.sin(simT * 1.6 + it.phase) * 1.8
    else if (it.type === 'spin') {{ it.mesh.rotation.x = simT * 0.4 + it.phase; it.mesh.rotation.y = simT * 0.6 }}
    else if (it.type === 'wheel') it.mesh.rotation.z = simT * 0.18
    else if (it.type === 'particles') it.mesh.position.y = Math.sin(simT * 0.8) * 1.2
  }})

  let heroFrame = null
  let heroPos = null
  activeVehicles.forEach((v, idx) => {{
    const u = (simT * baseSpeed + v.uOff + 10) % 1
    const fr = sampleFrame(activeSpline, u, w.bank_scale)
    const driftWave = Math.sin(simT * 2.4 + idx)
    const hop = Math.abs(Math.sin(simT * (p.gravity_mps2 < 3 ? 1.3 : 3.2) + idx)) * p.hop_amp_m
    const windShift = (p.crosswind_mps / 25.0) * Math.sin(simT * 1.8) * 1.8
    const pos = fr.pos.clone()
      .addScaledVector(fr.right, v.lane + (v.isHero ? windShift + driftWave * (p.drift_slip_deg / 30) : 0))
      .addScaledVector(fr.up, hop)
    v.mesh.position.copy(pos)
    const lookTarget = pos.clone().sub(fr.tang)
    v.mesh.up.copy(fr.up)
    v.mesh.lookAt(lookTarget)
    // Apply physics-driven drift yaw, roll, pitch & elastic squash/stretch!
    const slipRad = (p.drift_slip_deg * Math.PI / 180) * (0.65 + 0.35 * driftWave) * (v.isHero ? 1 : 0.4)
    v.mesh.rotateY(slipRad)
    v.mesh.rotateZ(-windShift * 0.09)
    if (p.gravity_mps2 < 3) v.mesh.rotateX(Math.sin(simT * 1.3) * 0.14)
    const stretch = (p.restitution > 0.7) ? (1 + Math.sin(simT * 6.4) * 0.14) : 1.0
    v.mesh.scale.set(1 / Math.sqrt(stretch), stretch, 1)
    v.mesh.userData.wheels.forEach(wh => {{ wh.rotation.x -= 0.35 }})

    if (v.isHero) {{
      heroFrame = fr; heroPos = pos
      physicsVfxGroup.position.copy(pos)
      physicsVfxGroup.quaternion.copy(v.mesh.quaternion)
      // Anchor sky-horizon ringed planet cleanly ahead of the camera in orbital_galaxy!
      activeDynamicItems.forEach(it => {{
        if (it.type === 'sky_planet') {{
          it.mesh.position.copy(pos).addScaledVector(fr.tang, 320).addScaledVector(fr.right, 68).addScaledVector(fr.up, 118)
          it.mesh.rotation.y = simT * 0.08
        }}
      }})
    }}
  }})

  // Camera placement per camera_mode
  const camMode = currentRecipe.camera_mode || 'CHASE'
  if (heroFrame && heroPos) {{
    if (camMode === 'CHASE') {{
      camera.position.copy(heroPos).addScaledVector(heroFrame.tang, -11.5).addScaledVector(heroFrame.up, 4.1).addScaledVector(heroFrame.right, 1.4)
      camera.lookAt(heroPos.clone().addScaledVector(heroFrame.tang, 14).addScaledVector(heroFrame.up, 1.2))
    }} else if (camMode === 'LOW_HERO') {{
      camera.position.copy(heroPos).addScaledVector(heroFrame.tang, -9.2).addScaledVector(heroFrame.up, 2.35).addScaledVector(heroFrame.right, -2.2)
      camera.lookAt(heroPos.clone().addScaledVector(heroFrame.tang, 16).addScaledVector(heroFrame.up, 1.6))
    }} else if (camMode === 'ORBIT') {{
      const ang = tSec * 0.55 + 0.6
      camera.position.copy(heroPos).add(new T.Vector3(Math.cos(ang) * 14, 5.2, Math.sin(ang) * 14))
      camera.lookAt(heroPos.clone().addScaledVector(heroFrame.up, 1.0))
    }} else if (camMode === 'HELICAM') {{
      camera.position.copy(heroPos).addScaledVector(heroFrame.tang, -18).addScaledVector(heroFrame.up, 17).addScaledVector(heroFrame.right, 10)
      camera.lookAt(heroPos.clone().addScaledVector(heroFrame.tang, 8))
    }} else {{ // HOOD
      camera.position.copy(heroPos).addScaledVector(heroFrame.tang, 0.5).addScaledVector(heroFrame.up, 1.65)
      camera.lookAt(heroPos.clone().addScaledVector(heroFrame.tang, 36).addScaledVector(heroFrame.up, 1.2))
    }}
  }}
  skyMesh.position.copy(camera.position)
  renderer.render(scene, camera)

  const mph = Math.round(142 + Math.sin(simT * 1.4) * 28 + p.downforce_g * 22 - p.fluid_drag * 18)
  const telemetry = {{
    mph: Math.max(48, mph),
    gear: Math.min(7, Math.max(2, Math.floor(mph / 32))),
    rpm: 5200 + Math.round(((mph % 32) / 32) * 3400),
    latG: Math.sin(simT * 2.1) * (p.tire_grip * 1.5),
    downG: p.downforce_g,
  }}
  runPostFxPipeline(currentRecipe, tSec, telemetry)
  return telemetry
}}

// ---------------------------------------------------------------------------
// Interactive UI Wiring
// ---------------------------------------------------------------------------
const $ = id => document.getElementById(id)
const sidebar = $('sidebar')
const toggleBtn = $('toggleBtn')
if (captureMode) {{ sidebar.classList.add('hidden'); toggleBtn.classList.add('hidden') }}

function populateDropdowns() {{
  const rSel = $('recipeSelect'); rSel.innerHTML = ''
  RECIPES_24.forEach((r, i) => rSel.add(new Option(`${{String(i + 1).padStart(2, '0')}}. ${{r.title}}`, r.id)))
  const wSel = $('worldSelect'); wSel.innerHTML = ''
  WORLD_KEYS.forEach((k, i) => wSel.add(new Option(`${{String(i + 1).padStart(2, '0')}}. ${{WORLDS[k].name}} — ${{WORLDS[k].subtitle}}`, k)))
  const pSel = $('physicsSelect'); pSel.innerHTML = ''
  PHYS_KEYS.forEach((k, i) => pSel.add(new Option(`${{i + 1}}. ${{PHYSICS[k].name}}`, k)))
  const fxSel = $('addFxSelect'); fxSel.innerHTML = ''
  FX_KEYS.forEach(k => fxSel.add(new Option(`${{POSTFX[k].name}} (${{POSTFX[k].category}})`, k)))
}}

function renderUI() {{
  $('worldSelect').value = currentRecipe.world_id
  $('physicsSelect').value = currentRecipe.physics_id
  const rIdx = RECIPES_24.findIndex(r => r.id === currentRecipe.id)
  if (rIdx >= 0) {{ $('recipeSelect').value = currentRecipe.id; $('recipeBadge').textContent = `${{rIdx + 1}} / 24` }}
  else {{ $('recipeBadge').textContent = 'MUTATED' }}

  const w = WORLDS[currentRecipe.world_id]
  const p = PHYSICS[currentRecipe.physics_id]
  $('worldTag').textContent = w.theme
  $('physTag').textContent = `${{p.gravity_mps2}} m/s²`
  $('physReadout').innerHTML = `
    <div>Gravity: <b>${{p.gravity_mps2}}</b></div>
    <div>Aero DF: <b>${{p.downforce_g}}G</b></div>
    <div>Grip: <b>${{p.tire_grip}}</b></div>
    <div>Bounce: <b>${{p.restitution}}</b></div>
    <div>Wind: <b>${{p.crosswind_mps}} m/s</b></div>
    <div>Time: <b>${{p.time_scale}}x</b></div>
  `
  document.querySelectorAll('#camBtns button').forEach(b => b.classList.toggle('active', b.dataset.cam === currentRecipe.camera_mode))

  const stack = currentRecipe.postfx_stack || []
  $('fxCount').textContent = `${{stack.filter(x => x.enabled).length}}/${{stack.length}} Active`
  const list = $('fxList'); list.innerHTML = ''
  stack.forEach((fx, idx) => {{
    const meta = POSTFX[fx.id] || {{ name: fx.id, category: 'FX' }}
    const el = document.createElement('div')
    el.className = 'fx-item' + (fx.enabled ? '' : ' off')
    el.innerHTML = `
      <div class="fx-top">
        <span class="fx-name">${{idx + 1}}. ${{meta.name}}</span>
        <div class="row" style="gap:3px">
          <button class="btn tiny" data-act="tog">${{fx.enabled ? 'ON' : 'OFF'}}</button>
          <button class="btn tiny" data-act="up" ${{idx === 0 ? 'disabled' : ''}}>↑</button>
          <button class="btn tiny" data-act="dn" ${{idx === stack.length - 1 ? 'disabled' : ''}}>↓</button>
          <button class="btn tiny" data-act="del" style="color:#ff8ea3">×</button>
        </div>
      </div>
      <div class="slider-row">
        <span>Strength</span>
        <input type="range" min="0" max="1" step="0.02" value="${{fx.strength}}">
        <span style="min-width:30px;text-align:right;font-family:Menlo,monospace">${{Math.round(fx.strength * 100)}}%</span>
      </div>
    `
    el.querySelector('[data-act="tog"]').onclick = () => {{ fx.enabled = !fx.enabled; renderUI() }}
    el.querySelector('[data-act="up"]').onclick = () => {{ if (idx > 0) {{ [stack[idx - 1], stack[idx]] = [stack[idx], stack[idx - 1]]; renderUI() }} }}
    el.querySelector('[data-act="dn"]').onclick = () => {{ if (idx < stack.length - 1) {{ [stack[idx + 1], stack[idx]] = [stack[idx], stack[idx + 1]]; renderUI() }} }}
    el.querySelector('[data-act="del"]').onclick = () => {{ stack.splice(idx, 1); renderUI() }}
    el.querySelector('input').oninput = e => {{ fx.strength = Number(e.target.value); e.target.nextElementSibling.textContent = `${{Math.round(fx.strength * 100)}}%` }}
    list.append(el)
  }})
}}

let mutCounter = 20261227
function mutateWorldLive() {{
  const rng = makeRng(mutCounter++)
  const r = deepClone(currentRecipe)
  r.world_id = WORLD_KEYS[Math.floor(rng() * WORLD_KEYS.length)]
  r.physics_id = PHYS_KEYS[Math.floor(rng() * PHYS_KEYS.length)]
  const cams = ['CHASE', 'LOW_HERO', 'ORBIT', 'HELICAM', 'HOOD']
  r.camera_mode = cams[Math.floor(rng() * cams.length)]
  const nFx = 2 + Math.floor(rng() * 4)
  const pool = [...FX_KEYS]
  r.postfx_stack = []
  for (let i = 0; i < nFx && pool.length; i++) {{
    const k = pool.splice(Math.floor(rng() * pool.length), 1)[0]
    r.postfx_stack.push({{ id: k, enabled: true, strength: Math.round((0.45 + rng() * 0.48) * 100) / 100 }})
  }}
  r.id = `mut_${{r.world_id.slice(0, 8)}}_${{r.physics_id.slice(0, 6)}}_${{mutCounter % 1000}}`
  r.title = `${{WORLDS[r.world_id].name}} × ${{PHYSICS[r.physics_id].name}}`
  currentRecipe = r
  renderUI()
}}

populateDropdowns()
renderUI()

$('recipeSelect').onchange = e => {{
  const found = RECIPES_24.find(r => r.id === e.target.value)
  if (found) {{ currentRecipe = deepClone(found); renderUI() }}
}}
$('worldSelect').onchange = e => {{ currentRecipe.world_id = e.target.value; currentRecipe.id = 'custom'; renderUI() }}
$('physicsSelect').onchange = e => {{ currentRecipe.physics_id = e.target.value; currentRecipe.id = 'custom'; renderUI() }}
document.querySelectorAll('#camBtns button').forEach(b => {{
  b.onclick = () => {{ currentRecipe.camera_mode = b.dataset.cam; renderUI() }}
}})
$('addFxBtn').onclick = () => {{
  const k = $('addFxSelect').value
  currentRecipe.postfx_stack.push({{ id: k, enabled: true, strength: POSTFX[k].default_strength }})
  renderUI()
}}
$('mutateBtn').onclick = mutateWorldLive

let playing = !captureMode
let animT = 1.6
let lastNow = performance.now()
$('playBtn').onclick = () => {{ playing = !playing; $('playBtn').textContent = playing ? 'Pause' : 'Resume'; lastNow = performance.now() }}
toggleBtn.onclick = () => {{ sidebar.classList.toggle('hidden'); toggleBtn.textContent = sidebar.classList.contains('hidden') ? 'Show Controls (H)' : 'Hide Controls (H)' }}
window.addEventListener('keydown', e => {{ if (e.key === 'h' || e.key === 'H') toggleBtn.click() }})

// JSON Modal
$('jsonBtn').onclick = () => {{ $('jsonArea').value = JSON.stringify(currentRecipe, null, 2); $('jsonStatus').textContent = ''; $('jsonModal').classList.add('open') }}
$('closeJsonBtn').onclick = () => $('jsonModal').classList.remove('open')
$('copyJsonBtn').onclick = () => {{ navigator.clipboard?.writeText($('jsonArea').value).catch(() => {{}}); $('jsonStatus').textContent = 'Copied!' }}
$('downloadJsonBtn').onclick = () => {{
  const a = document.createElement('a')
  a.href = URL.createObjectURL(new Blob([$('jsonArea').value], {{ type: 'application/json' }}))
  a.download = `${{currentRecipe.id || 'world_recipe'}}.json`; a.click()
  $('jsonStatus').textContent = `Downloaded ${{a.download}}`
}}
$('applyJsonBtn').onclick = () => {{
  try {{
    const p = JSON.parse($('jsonArea').value)
    if (!WORLDS[p.world_id] || !PHYSICS[p.physics_id]) throw new Error('Invalid world_id or physics_id')
    currentRecipe = p; renderUI(); $('jsonStatus').textContent = 'Applied!'
  }} catch (err) {{ $('jsonStatus').textContent = `Error: ${{err.message}}` }}
}}

// Deterministic Automation & Contact Sheet Render Hook
window.worldLab = {{
  counts: () => ({{ worlds: WORLD_KEYS.length, physics: PHYS_KEYS.length, postfx: FX_KEYS.length, recipes: RECIPES_24.length }}),
  getRecipes: () => deepClone(RECIPES_24),
  getCurrent: () => deepClone(currentRecipe),
  setRecipe: rec => {{ currentRecipe = deepClone(rec); renderUI() }},
  mutate: mutateWorldLive,
  renderPng: (rec, t = 2.4) => {{
    if (rec) currentRecipe = deepClone(rec)
    const meta = stepAndRender(t)
    return {{ meta, png: fxCanvas.toDataURL('image/png').split(',')[1] }}
  }},
}}

if (!captureMode) {{
  function loop(now) {{
    const dt = Math.min(0.05, (now - lastNow) / 1000)
    lastNow = now
    if (playing) animT += dt
    stepAndRender(animT)
    requestAnimationFrame(loop)
  }}
  requestAnimationFrame(loop)
}} else {{
  stepAndRender(2.4)
}}
</script>
</body>
</html>
"""
    out = ROOT / "world_variations_lab.html"
    out.write_text(html)
    print(f"Wrote {out} ({out.stat().st_size:,} bytes)")
    return out


if __name__ == "__main__":
    build()
