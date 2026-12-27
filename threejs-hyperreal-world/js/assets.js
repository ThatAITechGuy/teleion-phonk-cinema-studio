// Shared Real Scanned CC0 Poly Haven PBR Textures, 1K HDRI PMREM IBL & Micro-Detail Maps
// 100% offline — loads exclusively from ./hdri/, ./textures/, and ./models/.
import * as THREE from 'three';
import { RGBELoader } from 'three/addons/loaders/RGBELoader.js';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

function seededRng(seed) {
  let s = seed >>> 0;
  return () => {
    s = (Math.imul(1664525, s) + 1013904223) >>> 0;
    return s / 4294967296;
  };
}

function makeCanvas(w, h) {
  const c = document.createElement('canvas');
  c.width = w;
  c.height = h;
  return c;
}

function heightToNormalCanvas(heightData, w, h, strength = 2.4) {
  const c = makeCanvas(w, h);
  const ctx = c.getContext('2d');
  const img = ctx.createImageData(w, h);
  const out = img.data;
  for (let y = 0; y < h; y++) {
    const ym = (y - 1 + h) % h;
    const yp = (y + 1) % h;
    for (let x = 0; x < w; x++) {
      const xm = (x - 1 + w) % w;
      const xp = (x + 1) % w;
      const dx = (heightData[y * w + xp] - heightData[y * w + xm]) * strength;
      const dy = (heightData[yp * w + x] - heightData[ym * w + x]) * strength;
      const invLen = 1.0 / Math.hypot(dx, dy, 1.0);
      const nx = -dx * invLen;
      const ny = -dy * invLen;
      const nz = invLen;
      const idx = (y * w + x) * 4;
      out[idx] = Math.round((nx * 0.5 + 0.5) * 255);
      out[idx + 1] = Math.round((ny * 0.5 + 0.5) * 255);
      out[idx + 2] = Math.round((nz * 0.5 + 0.5) * 255);
      out[idx + 3] = 255;
    }
  }
  ctx.putImageData(img, 0, 0);
  return c;
}

function makeCarbonMaps(maxAniso) {
  const N = 512;
  const diffC = makeCanvas(N, N);
  const roughC = makeCanvas(N, N);
  const dCtx = diffC.getContext('2d');
  const rCtx = roughC.getContext('2d');
  const dImg = dCtx.createImageData(N, N);
  const rImg = rCtx.createImageData(N, N);
  const hBuf = new Float32Array(N * N);

  const cell = 16; // 2x2 twill weave cell size
  for (let y = 0; y < N; y++) {
    const cy = Math.floor(y / cell);
    const fy = (y % cell) / cell;
    for (let x = 0; x < N; x++) {
      const cx = Math.floor(x / cell);
      const fx = (x % cell) / cell;
      const twillPhase = (cx + cy) & 3;
      const isWarp = twillPhase < 2;

      const u = isWarp ? fx : fy;
      const v = isWarp ? fy : fx;
      // Arch profile along fiber bundle + fine individual carbon filaments
      const arch = Math.sin(u * Math.PI);
      const crossEdge = Math.sin(v * Math.PI);
      const filament = 0.5 + 0.5 * Math.sin((isWarp ? y : x) * 2.35 + (isWarp ? cx : cy) * 0.7);
      const height = 0.12 + 0.72 * Math.pow(arch, 0.75) * (0.62 + 0.38 * crossEdge) + 0.08 * filament;
      hBuf[y * N + x] = height;

      // Alternating specular brightness between warp and weft tows
      const sheen = isWarp ? (26 + 34 * arch * (0.7 + 0.3 * filament)) : (15 + 21 * arch * (0.7 + 0.3 * filament));
      const idx = (y * N + x) * 4;
      dImg.data[idx] = Math.min(255, Math.round(sheen * 0.96));
      dImg.data[idx + 1] = Math.min(255, Math.round(sheen * 1.0));
      dImg.data[idx + 2] = Math.min(255, Math.round(sheen * 1.08));
      dImg.data[idx + 3] = 255;

      const rVal = Math.round((isWarp ? 0.24 : 0.34) * 255 - arch * 26 + (1.0 - filament) * 14);
      const rc = Math.max(24, Math.min(230, rVal));
      rImg.data[idx] = rc;
      rImg.data[idx + 1] = rc;
      rImg.data[idx + 2] = rc;
      rImg.data[idx + 3] = 255;
    }
  }
  dCtx.putImageData(dImg, 0, 0);
  rCtx.putImageData(rImg, 0, 0);
  const norC = heightToNormalCanvas(hBuf, N, N, 3.2);

  const cfg = (canvas, srgb) => {
    const t = new THREE.CanvasTexture(canvas);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = maxAniso;
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.needsUpdate = true;
    return t;
  };
  return {
    diff: cfg(diffC, true),
    nor: cfg(norC, false),
    rough: cfg(roughC, false),
  };
}

function makeTitaniumDamascusMaps(maxAniso) {
  const N = 512;
  const rng = seededRng(90217);
  const diffC = makeCanvas(N, N);
  const roughC = makeCanvas(N, N);
  const dCtx = diffC.getContext('2d');
  const rCtx = roughC.getContext('2d');
  const dImg = dCtx.createImageData(N, N);
  const rImg = rCtx.createImageData(N, N);
  const hBuf = new Float32Array(N * N);

  // Horizontal CNC brushed micro-grooves + forged Damascus wave bands
  const rowStreak = new Float32Array(N);
  for (let y = 0; y < N; y++) {
    rowStreak[y] = (rng() - 0.5) * 0.65 + Math.sin(y * 0.85) * 0.2;
  }

  for (let y = 0; y < N; y++) {
    const v = y / N;
    for (let x = 0; x < N; x++) {
      const u = x / N;
      // Layered organic Damascus fold pattern (non-neon metallic luminance modulation)
      const warpA = Math.sin(u * Math.PI * 4.0 + Math.cos(v * Math.PI * 6.0) * 0.85);
      const warpB = Math.cos(v * Math.PI * 8.0 + warpA * 1.45);
      const damascus = 0.5 + 0.5 * Math.sin((u * 14.0 + v * 6.0 + warpA * 1.15 + warpB * 0.55) * Math.PI);
      // Crisp horizontal anisotropic lathe brushing
      const brush = rowStreak[y] * 0.55 + Math.sin(x * 0.045 + y * 1.9) * 0.14;
      const microGrain = (rng() - 0.5) * 0.08;

      const h = 0.5 + 0.22 * damascus + 0.16 * brush + microGrain;
      hBuf[y * N + x] = h;

      // Brushed aerospace Grade-5 titanium tone with warm Damascus fold depth
      const base = 176 + damascus * 42 + brush * 18;
      // Subtle heat-blued edge patina near top/bottom chamfers
      const edgeBand = Math.exp(-Math.pow((v - 0.06) / 0.055, 2.0)) + Math.exp(-Math.pow((v - 0.94) / 0.055, 2.0));
      const r = Math.max(40, Math.min(242, Math.round(base * (1.0 - 0.18 * edgeBand) + 12 * edgeBand)));
      const g = Math.max(40, Math.min(244, Math.round(base * (0.99 - 0.06 * edgeBand))));
      const b = Math.max(45, Math.min(252, Math.round(base * (1.02 + 0.14 * edgeBand))));

      const idx = (y * N + x) * 4;
      dImg.data[idx] = r;
      dImg.data[idx + 1] = g;
      dImg.data[idx + 2] = b;
      dImg.data[idx + 3] = 255;

      const rv = Math.max(28, Math.min(185, Math.round((0.18 + 0.17 * (1.0 - damascus) + Math.abs(brush) * 0.14) * 255)));
      rImg.data[idx] = rv;
      rImg.data[idx + 1] = rv;
      rImg.data[idx + 2] = rv;
      rImg.data[idx + 3] = 255;
    }
  }
  dCtx.putImageData(dImg, 0, 0);
  rCtx.putImageData(rImg, 0, 0);
  const norC = heightToNormalCanvas(hBuf, N, N, 2.1);

  const cfg = (canvas, srgb) => {
    const t = new THREE.CanvasTexture(canvas);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = maxAniso;
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.needsUpdate = true;
    return t;
  };
  return {
    diff: cfg(diffC, true),
    nor: cfg(norC, false),
    rough: cfg(roughC, false),
  };
}

function makeIceMaps(maxAniso) {
  const N = 512;
  const hBuf = new Float32Array(N * N);
  const roughC = makeCanvas(N, N);
  const rCtx = roughC.getContext('2d');
  const rImg = rCtx.createImageData(N, N);

  for (let y = 0; y < N; y++) {
    const v = (y / N) * Math.PI * 2;
    for (let x = 0; x < N; x++) {
      const u = (x / N) * Math.PI * 2;
      // Seamless periodic organic melt-ripple & crystal fracture micro-relief
      const w1 = Math.sin(u * 2.0 + Math.cos(v * 3.0) * 0.9) * 0.42;
      const w2 = Math.cos(v * 4.0 - Math.sin(u * 5.0) * 0.7) * 0.28;
      const w3 = Math.sin((u + v) * 9.0 + Math.cos((u - v) * 7.0)) * 0.12;
      const frost = Math.pow(Math.max(0, Math.sin(u * 6.0 - v * 4.0 + w1 * 2.4)), 6.0);
      hBuf[y * N + x] = 0.5 + w1 * 0.35 + w2 * 0.25 + w3 * 0.15 + frost * 0.12;

      const roughByte = Math.max(8, Math.min(120, Math.round((0.03 + 0.07 * Math.abs(w2) + 0.16 * frost) * 255)));
      const idx = (y * N + x) * 4;
      rImg.data[idx] = roughByte;
      rImg.data[idx + 1] = roughByte;
      rImg.data[idx + 2] = roughByte;
      rImg.data[idx + 3] = 255;
    }
  }
  rCtx.putImageData(rImg, 0, 0);
  const norC = heightToNormalCanvas(hBuf, N, N, 1.9);

  const cfg = (canvas) => {
    const t = new THREE.CanvasTexture(canvas);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = maxAniso;
    t.colorSpace = THREE.NoColorSpace;
    t.needsUpdate = true;
    return t;
  };
  return { nor: cfg(norC), rough: cfg(roughC) };
}

function makeTankTrackMaps(maxAniso) {
  const W = 256;
  const H = 512;
  const diffC = makeCanvas(W, H);
  const roughC = makeCanvas(W, H);
  const dCtx = diffC.getContext('2d');
  const rCtx = roughC.getContext('2d');
  const hBuf = new Float32Array(W * H);

  // Dark steel track base
  dCtx.fillStyle = '#252824';
  dCtx.fillRect(0, 0, W, H);
  rCtx.fillStyle = '#808080';
  rCtx.fillRect(0, 0, W, H);

  const links = 12;
  const linkH = H / links;
  for (let i = 0; i < links; i++) {
    const y0 = i * linkH;
    // Steel link bar
    dCtx.fillStyle = '#3c403a';
    dCtx.fillRect(8, y0 + 3, W - 16, linkH - 7);
    // Twin octagonal rubber road pads
    dCtx.fillStyle = '#191a1b';
    dCtx.fillRect(22, y0 + 7, 92, linkH - 15);
    dCtx.fillRect(W - 114, y0 + 7, 92, linkH - 15);
    // Center steel guide horn notch
    dCtx.fillStyle = '#52564e';
    dCtx.fillRect(W / 2 - 12, y0 + 4, 24, linkH - 9);

    rCtx.fillStyle = '#c8c8c8';
    rCtx.fillRect(22, y0 + 7, 92, linkH - 15);
    rCtx.fillRect(W - 114, y0 + 7, 92, linkH - 15);
    rCtx.fillStyle = '#484848';
    rCtx.fillRect(W / 2 - 12, y0 + 4, 24, linkH - 9);
  }

  const dData = dCtx.getImageData(0, 0, W, H).data;
  for (let i = 0; i < W * H; i++) {
    hBuf[i] = dData[i * 4] / 255.0;
  }
  const norC = heightToNormalCanvas(hBuf, W, H, 4.0);

  const cfg = (canvas, srgb) => {
    const t = new THREE.CanvasTexture(canvas);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = maxAniso;
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.needsUpdate = true;
    return t;
  };
  return {
    diff: cfg(diffC, true),
    nor: cfg(norC, false),
    rough: cfg(roughC, false),
  };
}

function makeSoftParticleTexture() {
  const N = 128;
  const c = makeCanvas(N, N);
  const ctx = c.getContext('2d');
  const g = ctx.createRadialGradient(N / 2, N / 2, 2, N / 2, N / 2, N / 2);
  g.addColorStop(0.0, 'rgba(255,255,255,0.95)');
  g.addColorStop(0.35, 'rgba(236,245,248,0.58)');
  g.addColorStop(0.72, 'rgba(210,228,236,0.16)');
  g.addColorStop(1.0, 'rgba(200,220,230,0.0)');
  ctx.fillStyle = g;
  ctx.fillRect(0, 0, N, N);
  const t = new THREE.CanvasTexture(c);
  t.colorSpace = THREE.SRGBColorSpace;
  t.needsUpdate = true;
  return t;
}

function makeRippleNoiseTexture() {
  const N = 256;
  const data = new Uint8Array(N * N * 4);
  let seed = 5557;
  for (let i = 0; i < data.length; i++) {
    seed = (Math.imul(1664525, seed) + 1013904223) >>> 0;
    data[i] = seed >>> 24;
  }
  const tex = new THREE.DataTexture(data, N, N, THREE.RGBAFormat, THREE.UnsignedByteType);
  tex.wrapS = tex.wrapT = THREE.RepeatWrapping;
  tex.minFilter = tex.magFilter = THREE.LinearFilter;
  tex.needsUpdate = true;
  return tex;
}

function makePineFoliageBranchMaps(maxAniso) {
  const N = 512;
  const rng = seededRng(51903);
  const diffC = makeCanvas(N, N);
  const alphaC = makeCanvas(N, N);
  const dCtx = diffC.getContext('2d');
  const aCtx = alphaC.getContext('2d');

  // Transparent background in alpha, deep pine green base in diffuse (prevents white mip halos)
  dCtx.fillStyle = '#1b2b1d';
  dCtx.fillRect(0, 0, N, N);
  aCtx.fillStyle = '#000000';
  aCtx.fillRect(0, 0, N, N);

  // Draw feathery, light-dappled spruce boughs with sunlit needle tips & natural air gaps between twigs
  const drawFeatheryTwig = (x0, y0, angle, len, depth) => {
    const x1 = x0 + Math.cos(angle) * len;
    const y1 = y0 + Math.sin(angle) * len;

    dCtx.strokeStyle = depth === 0 ? '#4e3b2a' : '#3d2f22';
    dCtx.lineWidth = Math.max(1.2, 4.4 - depth * 1.4);
    dCtx.beginPath();
    dCtx.moveTo(x0, y0);
    dCtx.lineTo(x1, y1);
    dCtx.stroke();

    aCtx.strokeStyle = '#ffffff';
    aCtx.lineWidth = Math.max(1.5, 4.6 - depth * 1.4);
    aCtx.beginPath();
    aCtx.moveTo(x0, y0);
    aCtx.lineTo(x1, y1);
    aCtx.stroke();

    const needleCount = Math.floor(len * 0.58);
    for (let i = 0; i < needleCount; i++) {
      const t = i / Math.max(1, needleCount);
      const bx = x0 + (x1 - x0) * t;
      const by = y0 + (y1 - y0) * t;
      for (const side of [-1, 1]) {
        const spread = side * (0.48 + rng() * 0.62);
        const nLen = (11 + rng() * 19) * (1.0 - t * 0.35) * (depth === 0 ? 1.1 : 0.8);
        const nx = bx + Math.cos(angle + spread) * nLen;
        const ny = by + Math.sin(angle + spread) * nLen;
        // High-contrast sunlit needle tips vs deep shaded interior needles (rich micro-detail!)
        const tipSun = 0.55 + 0.85 * t + (rng() - 0.35) * 0.55;
        const rCol = Math.min(255, Math.max(16, Math.round(46 * tipSun)));
        const gCol = Math.min(255, Math.max(24, Math.round(86 * tipSun)));
        const bCol = Math.min(255, Math.max(14, Math.round(36 * tipSun)));
        dCtx.strokeStyle = `rgb(${rCol},${gCol},${bCol})`;
        dCtx.lineWidth = 2.4 + rng() * 1.4;
        dCtx.beginPath();
        dCtx.moveTo(bx, by);
        dCtx.lineTo(nx, ny);
        dCtx.stroke();

        aCtx.strokeStyle = '#ffffff';
        aCtx.lineWidth = 2.8 + rng() * 1.4;
        aCtx.beginPath();
        aCtx.moveTo(bx, by);
        aCtx.lineTo(nx, ny);
        aCtx.stroke();
      }
    }

    if (depth < 2) {
      const subCount = depth === 0 ? 6 : 3;
      for (let s = 1; s <= subCount; s++) {
        const f = s / (subCount + 0.35);
        const sx = x0 + (x1 - x0) * f;
        const sy = y0 + (y1 - y0) * f;
        for (const side of [-1, 1]) {
          const childAng = angle + side * (0.52 + rng() * 0.36);
          const childLen = len * (0.50 - f * 0.24) * (0.82 + rng() * 0.32);
          drawFeatheryTwig(sx, sy, childAng, childLen, depth + 1);
        }
      }
    }
  };

  drawFeatheryTwig(N * 0.50, N * 0.94, -Math.PI * 0.5, N * 0.74, 0);
  drawFeatheryTwig(N * 0.48, N * 0.82, -Math.PI * 0.72, N * 0.48, 1);
  drawFeatheryTwig(N * 0.52, N * 0.82, -Math.PI * 0.28, N * 0.48, 1);

  const dTex = new THREE.CanvasTexture(diffC);
  dTex.colorSpace = THREE.SRGBColorSpace;
  dTex.anisotropy = maxAniso;
  dTex.needsUpdate = true;

  const aTex = new THREE.CanvasTexture(alphaC);
  aTex.colorSpace = THREE.NoColorSpace;
  aTex.anisotropy = maxAniso;
  aTex.needsUpdate = true;

  return { diff: dTex, alpha: aTex };
}

function makeFurMaps(maxAniso) {
  const N = 512;
  const rng = seededRng(77409);
  const diffC = makeCanvas(N, N);
  const roughC = makeCanvas(N, N);
  const dCtx = diffC.getContext('2d');
  const rCtx = roughC.getContext('2d');
  const hBuf = new Float32Array(N * N);

  dCtx.fillStyle = '#996030';
  dCtx.fillRect(0, 0, N, N);
  rCtx.fillStyle = '#c8c8c8';
  rCtx.fillRect(0, 0, N, N);

  // Layer 7,200 fine combed natural golden-russet wild fox guard hairs
  for (let i = 0; i < 7200; i++) {
    const x = rng() * N;
    const y = rng() * N;
    const len = 10 + rng() * 20;
    const tilt = (rng() - 0.5) * 0.24;
    const tone = rng();
    let col;
    if (tone < 0.24) col = '#663c1c';
    else if (tone < 0.68) col = '#a66634';
    else if (tone < 0.90) col = '#c28148';
    else col = '#dec096';
    dCtx.strokeStyle = col;
    dCtx.lineWidth = 1.0 + rng() * 1.1;
    dCtx.beginPath();
    dCtx.moveTo(x, y);
    dCtx.lineTo(x + Math.sin(tilt) * len, y + Math.cos(tilt) * len);
    dCtx.stroke();
  }

  const dData = dCtx.getImageData(0, 0, N, N).data;
  for (let i = 0; i < N * N; i++) {
    hBuf[i] = (dData[i * 4] * 0.4 + dData[i * 4 + 1] * 0.6) / 255.0;
  }
  const norC = heightToNormalCanvas(hBuf, N, N, 2.8);

  const cfg = (canvas, srgb) => {
    const t = new THREE.CanvasTexture(canvas);
    t.wrapS = t.wrapT = THREE.RepeatWrapping;
    t.anisotropy = maxAniso;
    t.colorSpace = srgb ? THREE.SRGBColorSpace : THREE.NoColorSpace;
    t.needsUpdate = true;
    return t;
  };
  return { diff: cfg(diffC, true), nor: cfg(norC, false), rough: cfg(roughC, false) };
}

export async function loadAllAssets(renderer, onProgress) {
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());
  const pmrem = new THREE.PMREMGenerator(renderer);
  pmrem.compileEquirectangularShader();

  const rgbeLoader = new RGBELoader();
  const texLoader = new THREE.TextureLoader();
  const gltfLoader = new GLTFLoader();

  const hdrSpecs = [
    ['riverbank', './hdri/monbachtal_riverbank_1k.hdr'],
    ['dusk', './hdri/metro_noord_1k.hdr'],
    ['night', './hdri/modern_buildings_night_1k.hdr'],
  ];

  const texSpecs = [
    ['mossy_rock_diff', './textures/mossy_rock_diff_1k.jpg', true],
    ['mossy_rock_nor', './textures/mossy_rock_nor_gl_1k.jpg', false],
    ['mossy_rock_rough', './textures/mossy_rock_rough_1k.jpg', false],
    ['mossy_rock_disp', './textures/mossy_rock_disp_1k.jpg', false],
    ['pebbles_diff', './textures/ganges_river_pebbles_diff_1k.jpg', true],
    ['pebbles_nor', './textures/ganges_river_pebbles_nor_gl_1k.jpg', false],
    ['pebbles_rough', './textures/ganges_river_pebbles_rough_1k.jpg', false],
    ['pebbles_disp', './textures/ganges_river_pebbles_disp_1k.jpg', false],
    ['asphalt_diff', './textures/asphalt_02_diff_1k.jpg', true],
    ['asphalt_nor', './textures/asphalt_02_nor_gl_1k.jpg', false],
    ['asphalt_rough', './textures/asphalt_02_rough_1k.jpg', false],
    ['forest_diff', './textures/forest_ground_04_diff_1k.jpg', true],
    ['forest_nor', './textures/forest_ground_04_nor_gl_1k.jpg', false],
    ['forest_rough', './textures/forest_ground_04_rough_1k.jpg', false],
    ['bark_diff', './textures/bark_willow_diff_1k.jpg', true],
    ['bark_nor', './textures/bark_willow_nor_gl_1k.jpg', false],
    ['garage_diff', './textures/garage_floor_diff_1k.jpg', true],
    ['garage_nor', './textures/garage_floor_nor_gl_1k.jpg', false],
    ['garage_rough', './textures/garage_floor_rough_1k.jpg', false],
    ['concrete_diff', './textures/concrete_wall_009_diff_1k.jpg', true],
    ['concrete_nor', './textures/concrete_wall_009_nor_gl_1k.jpg', false],
    ['concrete_rough', './textures/concrete_wall_009_rough_1k.jpg', false],
    ['metal_diff', './textures/metal_plate_diff_1k.jpg', true],
    ['metal_nor', './textures/metal_plate_nor_gl_1k.jpg', false],
    ['metal_rough', './textures/metal_plate_rough_1k.jpg', false],
    ['fern_alpha', './textures/fern_02_alpha_1k.jpg', false],
  ];

  const modelSpecs = [
    ['fern_02', './models/fern_02/fern_02_1k.gltf'],
    ['rock_moss_set_01', './models/rock_moss_set_01/rock_moss_set_01_1k.gltf'],
  ];

  const totalItems = hdrSpecs.length + texSpecs.length + modelSpecs.length;
  let loadedItems = 0;
  const tick = (label) => {
    loadedItems++;
    if (onProgress) onProgress(loadedItems / totalItems, label);
  };

  const hdris = {};
  const textures = {};
  const models = {};

  await Promise.all([
    ...hdrSpecs.map(async ([key, url]) => {
      const equirect = await rgbeLoader.loadAsync(url);
      equirect.mapping = THREE.EquirectangularReflectionMapping;
      const pmremRT = pmrem.fromEquirectangular(equirect);
      hdris[key] = {
        envMap: pmremRT.texture,
        equirect,
        rt: pmremRT,
      };
      tick(`HDRI ${key}`);
    }),
    ...texSpecs.map(async ([key, url, isSRGB]) => {
      const t = await texLoader.loadAsync(url);
      t.wrapS = t.wrapT = THREE.RepeatWrapping;
      t.anisotropy = maxAniso;
      t.colorSpace = isSRGB ? THREE.SRGBColorSpace : THREE.NoColorSpace;
      t.needsUpdate = true;
      textures[key] = t;
      tick(key);
    }),
    ...modelSpecs.map(async ([key, url]) => {
      const gltf = await gltfLoader.loadAsync(url);
      models[key] = gltf;
      tick(`glTF ${key}`);
    }),
  ]);

  pmrem.dispose();

  const procedural = {
    carbon: makeCarbonMaps(maxAniso),
    titanium: makeTitaniumDamascusMaps(maxAniso),
    ice: makeIceMaps(maxAniso),
    track: makeTankTrackMaps(maxAniso),
    particle: makeSoftParticleTexture(),
    ripple: makeRippleNoiseTexture(),
    pineBranch: makePineFoliageBranchMaps(maxAniso),
    fur: makeFurMaps(maxAniso),
  };

  return {
    hdris,
    textures,
    models,
    procedural,
    gltfLoader,
    loadedTextureCount: Object.keys(textures).length,
    loadedHdriCount: Object.keys(hdris).length,
    loadedModelCount: Object.keys(models).length,
  };
}
