// Teleion Hyperreal 3D World — Main Orchestrator
// Seamless 3-World Three.js WebGL2 Runtime (100% Offline, ACESFilmicToneMapping, PMREM HDRI IBL)
import * as THREE from 'three';
import { loadAllAssets } from './assets.js';
import { createWorld1Macro } from './world1_macro.js';
import { createWorld2Fernwater } from './world2_fernwater.js';
import { createWorld3Forza } from './world3_forza.js';

const canvas = document.getElementById('viewport');
const loaderEl = document.getElementById('loader');
const loaderFill = document.getElementById('loaderFill');
const loaderMsg = document.getElementById('loaderMsg');
const hudTop = document.getElementById('hudTop');
const hudBottom = document.getElementById('hudBottom');
const contextControls = document.getElementById('contextControls');
const telemetryTitle = document.getElementById('telemetryTitle');
const telemetryMetrics = document.getElementById('telemetryMetrics');
const dropHint = document.getElementById('dropHint');

const renderer = new THREE.WebGLRenderer({
  canvas,
  antialias: true,
  powerPreference: 'high-performance',
  preserveDrawingBuffer: true,
});
renderer.setPixelRatio(Math.min(2, window.devicePixelRatio || 1));
renderer.setSize(window.innerWidth, window.innerHeight, false);
renderer.outputColorSpace = THREE.SRGBColorSpace;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
renderer.toneMappingExposure = 1.12;
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;

const runtime = {
  ready: false,
  error: null,
  activeIndex: 1,
  hudVisible: true,
  worlds: {},
  assets: null,
  fps: 60,
  autoLoop: true,
};

function setHudVisible(visible) {
  runtime.hudVisible = !!visible;
  hudTop.classList.toggle('hud-hidden', !runtime.hudVisible);
  hudBottom.classList.toggle('hud-hidden', !runtime.hudVisible);
}

function renderContextButtons(idx) {
  const w1 = runtime.worlds[1];
  const w2 = runtime.worlds[2];
  const w3 = runtime.worlds[3];
  contextControls.innerHTML = '';

  const addBtn = (label, onClick, isActive = false) => {
    const b = document.createElement('button');
    b.type = 'button';
    b.className = 'ctrl-btn' + (isActive ? ' active' : '');
    b.textContent = label;
    b.addEventListener('click', () => {
      onClick(b);
      updateTelemetryHUD();
    });
    contextControls.appendChild(b);
    return b;
  };

  if (idx === 1 && w1) {
    addBtn('Q-Octree [O]', (b) => b.classList.toggle('active', w1.toggleOctree()));
    addBtn('Explode [E]', (b) => b.classList.toggle('active', w1.toggleExplode()));
    addBtn('HDRI', () => {
      const order = ['dusk', 'riverbank', 'night'];
      const next = order[(order.indexOf(w1.getHdri()) + 1) % order.length];
      w1.setHdri(next);
    });
    addBtn('Quartet', () => w1.loadSamplePhotogrammetry('quartet'));
    addBtn('Scan Rock', () => w1.loadSamplePhotogrammetry('rock_moss_set_01'));
    addBtn('Scan Fern', () => w1.loadSamplePhotogrammetry('fern_02'));
    addBtn('Export GLB', () => w1.exportCurrentGLB());
  } else if (idx === 2 && w2) {
    addBtn('Follow Tank', (b) => b.classList.toggle('active', w2.toggleCamFollow()));
    addBtn('Turret Scan', (b) => b.classList.toggle('active', w2.toggleTurretScan()), true);
  } else if (idx === 3 && w3) {
    addBtn('Camera [C]', () => w3.cycleCamera());
    addBtn('AI / WASD [P]', (b) => b.classList.toggle('active', w3.toggleAutopilot()), true);
    addBtn('Livery', () => w3.cycleLivery());
    addBtn('Night / Dusk', () => {
      w3.setHdri(w3.getHdri() === 'night' ? 'dusk' : 'night');
    });
  }
}

function setWorld(idx) {
  const n = Number(idx);
  if (!runtime.worlds[n]) return;
  runtime.activeIndex = n;

  // Enable OrbitControls only for the active world
  for (const [k, w] of Object.entries(runtime.worlds)) {
    if (w.controls) w.controls.enabled = Number(k) === n && n !== 3;
  }

  document.querySelectorAll('.world-tab').forEach((el) => {
    el.classList.toggle('active', Number(el.dataset.world) === n);
  });

  renderContextButtons(n);
  updateTelemetryHUD();
}

function updateTelemetryHUD() {
  const w = runtime.worlds[runtime.activeIndex];
  if (!w) return;
  const t = w.getTelemetry();
  telemetryTitle.textContent = t.subtitle;
  telemetryMetrics.innerHTML = t.metrics
    .map(([k, v]) => `<div class="metric"><span class="mk">${k}</span><span class="mv">${v}</span></div>`)
    .join('') + `<div class="metric"><span class="mk">FPS</span><span class="mv">${Math.round(runtime.fps)}</span></div>`;
}

// Drag-and-Drop ANY .glb / .gltf file straight onto World 1 Turntable
window.addEventListener('dragover', (e) => {
  e.preventDefault();
  dropHint.classList.add('visible');
});
window.addEventListener('dragleave', (e) => {
  if (e.relatedTarget === null) dropHint.classList.remove('visible');
});
window.addEventListener('drop', async (e) => {
  e.preventDefault();
  dropHint.classList.remove('visible');
  const file = e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0];
  if (!file) return;
  if (!/\.(glb|gltf)$/i.test(file.name)) return;
  try {
    const buf = await file.arrayBuffer();
    setWorld(1);
    await runtime.worlds[1].loadDroppedGLB(buf, file.name);
    updateTelemetryHUD();
  } catch (err) {
    console.error('GLB drop load error:', err);
  }
});

// Global keyboard shortcuts
window.addEventListener('keydown', (e) => {
  const k = e.key.toLowerCase();
  if (k === '1') setWorld(1);
  else if (k === '2') setWorld(2);
  else if (k === '3') setWorld(3);
  else if (k === 'h') setHudVisible(!runtime.hudVisible);
  else if (k === 'o' && runtime.activeIndex === 1 && runtime.worlds[1]) {
    runtime.worlds[1].toggleOctree();
    renderContextButtons(1);
    updateTelemetryHUD();
  } else if (k === 'e' && runtime.activeIndex === 1 && runtime.worlds[1]) {
    runtime.worlds[1].toggleExplode();
    updateTelemetryHUD();
  } else if (k === 'c' && runtime.activeIndex === 3 && runtime.worlds[3]) {
    runtime.worlds[3].cycleCamera();
    updateTelemetryHUD();
  } else if (k === 'p' && runtime.activeIndex === 3 && runtime.worlds[3]) {
    runtime.worlds[3].toggleAutopilot();
    updateTelemetryHUD();
  }
});

document.querySelectorAll('.world-tab').forEach((btn) => {
  btn.addEventListener('click', () => setWorld(Number(btn.dataset.world)));
});

window.addEventListener('resize', () => {
  const w = window.innerWidth;
  const h = window.innerHeight;
  renderer.setSize(w, h, false);
  for (const world of Object.values(runtime.worlds)) {
    world.resize(w, h);
  }
});

// Deterministic QA & Automation API
window.__HYPERREAL__ = {
  get ready() { return runtime.ready; },
  get error() { return runtime.error; },
  setWorld(idx) { setWorld(idx); },
  setHudVisible(v) { setHudVisible(v); },
  setAutoLoop(v) { runtime.autoLoop = !!v; },
  setHeroPoseForQA(idx) {
    if (idx !== undefined) setWorld(idx);
    const w = runtime.worlds[runtime.activeIndex];
    if (w && w.setHeroPoseForQA) w.setHeroPoseForQA();
  },
  stepAndRender(dt = 0.016, steps = 1) {
    const w = runtime.worlds[runtime.activeIndex];
    if (!w) return;
    for (let i = 0; i < steps; i++) w.update(dt);
    w.render();
    updateTelemetryHUD();
  },
  getDiagnostics() {
    const gl = renderer.getContext();
    const dbg = gl.getExtension('WEBGL_debug_renderer_info');
    return {
      ready: runtime.ready,
      error: runtime.error,
      activeWorld: runtime.activeIndex,
      activeWorldName: runtime.worlds[runtime.activeIndex]?.name || '',
      hudVisible: runtime.hudVisible,
      texturesLoaded: runtime.assets?.loadedTextureCount || 0,
      hdrisLoaded: runtime.assets?.loadedHdriCount || 0,
      modelsLoaded: runtime.assets?.loadedModelCount || 0,
      triangles: renderer.info.render.triangles,
      calls: renderer.info.render.calls,
      renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER),
    };
  },
};

async function boot() {
  try {
    const assets = await loadAllAssets(renderer, (pct, label) => {
      loaderFill.style.width = `${Math.round(pct * 100)}%`;
      loaderMsg.textContent = `Loading CC0 PBR & HDRI • ${label}`;
    });
    runtime.assets = assets;

    loaderMsg.textContent = 'Building 3 Hyperreal 3D Worlds…';
    runtime.worlds[1] = createWorld1Macro(renderer, assets);
    runtime.worlds[2] = createWorld2Fernwater(renderer, assets);
    runtime.worlds[3] = createWorld3Forza(renderer, assets);

    // Honor optional URL hash/query (?world=1|2|3&hud=0)
    const params = new URLSearchParams(window.location.search);
    const startWorld = Number(params.get('world') || '1');
    setWorld([1, 2, 3].includes(startWorld) ? startWorld : 1);
    if (params.get('hud') === '0') setHudVisible(false);

    // Render crisp initial frame immediately before lifting veil
    runtime.worlds[runtime.activeIndex].update(0.016);
    runtime.worlds[runtime.activeIndex].render();

    runtime.ready = true;
    loaderEl.classList.add('done');

    let last = performance.now();
    let hudTimer = 0;
    function frame(now) {
      requestAnimationFrame(frame);
      if (!runtime.autoLoop) return;
      const dt = Math.min(0.05, Math.max(0.001, (now - last) / 1000));
      last = now;
      runtime.fps = runtime.fps * 0.9 + (1.0 / dt) * 0.1;

      const active = runtime.worlds[runtime.activeIndex];
      if (active) {
        active.update(dt);
        active.render();
      }
      hudTimer += dt;
      if (hudTimer >= 0.16) {
        hudTimer = 0;
        updateTelemetryHUD();
      }
    }
    requestAnimationFrame(frame);
  } catch (err) {
    console.error('Hyperreal 3D World boot failure:', err);
    runtime.error = String(err && err.stack ? err.stack : err);
    loaderMsg.textContent = `Boot error: ${err.message || err}`;
  }
}

boot();
