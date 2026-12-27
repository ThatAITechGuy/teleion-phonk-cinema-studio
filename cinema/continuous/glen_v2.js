// Fernwater V2 — Animated Glen with multi-frequency wind-bending ferns/foliage,
// subtle dusk/night bioluminescent bank flora & floating spores, animated spline-swimming
// creek trout/minnows with fin wag, and a seamless 24-hour day-and-night lighting cycle.
// Original glen.js is preserved untouched.
import * as T from 'three'
import {RGBELoader} from 'three/addons/loaders/RGBELoader.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'

const {sin,cos,PI,min,max,floor,abs,pow} = Math
const TAU = PI * 2
const V = (...x) => new T.Vector3(...x)
const gLoader = new GLTFLoader()
const tLoader = new T.TextureLoader()
const base = './assets/'

export async function tex(file, srgb = false) {
  const pic = await tLoader.loadAsync(base + file + '.jpg')
  pic.wrapS = pic.wrapT = T.RepeatWrapping
  pic.anisotropy = 6
  if (srgb) pic.colorSpace = T.SRGBColorSpace
  return pic
}

async function mesh(name, res = '1k') {
  const g = await gLoader.loadAsync(base + name + '/' + name + '_' + res + '.gltf')
  return Promise.all(g.parser.json.meshes.map((_, i) => g.parser.getDependency('mesh', i)))
}

export async function binary(name, ctor = Uint8Array) {
  const resp = await fetch(base + name + '.bin')
  if (!resp.ok) throw Error(name + ' unavailable')
  return new ctor(await resp.arrayBuffer())
}

let seed = 92209
function rand() { return (seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296 }
const rr = (a, b) => a + (b - a) * rand()
const gen = (n, f) => Array.from({length: n}, (_, i) => f(i))
const mapN = (v, low, high) => min(high, max(low, v))
const lerp = (a, b, t) => a + (b - a) * t
const smoothstep = (e0, e1, x) => {
  const t = max(0, min(1, (x - e0) / (e1 - e0)))
  return t * t * (3 - 2 * t)
}

export const moss = `
 float simplex(vec2 p){
   vec3 a=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);
   return fract((a.x+a.y)*a.z);
 }
 float lobe(vec2 p){
   vec2 d=floor(p),f=fract(p);f=f*f*(3.-2.*f);
   return mix(mix(simplex(d),simplex(d+vec2(1.,0.)),f.x),mix(simplex(d+vec2(0.,1.)),simplex(d+vec2(1.)),f.x),f.y);
 }
 float gobo(vec3 p){
    vec2 uv=p.xz+p.y*vec2(.32,.47);
    return smoothstep(.38,.68,lobe(uv*1.81)*.54+lobe(uv*4.3)*.23+lobe(uv*9.)*.14+lobe(uv*20.)*.09);
 }
`

// ---------------------------------------------------------------------------
// 24-Hour Day-and-Night Cycle Keyframes (phase in [0, 1))
//   0.08 = Golden Dawn  |  0.33 = Crisp Midday
//   0.64 = Amber Dusk   |  0.88 = Bioluminescent Night
// ---------------------------------------------------------------------------
const DAY_KEYS = [
  // t, sunPos[3], sunCol[3], sunInt, skyCol[3], gndCol[3], skyInt, fogCol[3], fogDen, envInt, bgInt, shadowTint[3], litTint[3], glow, ev, sparkleCol[3], waterTint[3], wb[3]
  {
    t: 0.00, sunPos: [2.8, 7.2, -3.5], sunCol: [0.54, 0.72, 1.0], sunInt: 1.05,
    skyCol: [0.16, 0.28, 0.50], gndCol: [0.07, 0.12, 0.14], skyInt: 0.62,
    fogCol: [0.055, 0.095, 0.16], fogDen: 0.068, envInt: 0.24, bgInt: 0.16,
    shadowTint: [0.09, 0.16, 0.28], litTint: [0.58, 0.76, 1.05], glow: 0.92,
    ev: 1.12, sparkleCol: [0.95, 1.35, 1.95], waterTint: [0.014, 0.036, 0.052], wb: [0.94, 1.00, 1.14]
  },
  {
    t: 0.09, sunPos: [-7.2, 2.5, -4.4], sunCol: [1.0, 0.67, 0.42], sunInt: 2.75,
    skyCol: [0.76, 0.72, 0.88], gndCol: [0.34, 0.30, 0.25], skyInt: 1.25,
    fogCol: [0.56, 0.44, 0.39], fogDen: 0.066, envInt: 0.54, bgInt: 0.48,
    shadowTint: [0.24, 0.24, 0.36], litTint: [1.34, 0.98, 0.74], glow: 0.12,
    ev: 1.18, sparkleCol: [2.9, 1.9, 1.25], waterTint: [0.036, 0.044, 0.045], wb: [1.08, 1.01, 0.96]
  },
  {
    t: 0.33, sunPos: [-4.0, 9.2, -2.2], sunCol: [1.0, 0.94, 0.82], sunInt: 3.35,
    skyCol: [0.72, 0.89, 1.0], gndCol: [0.35, 0.42, 0.25], skyInt: 1.68,
    fogCol: [0.40, 0.46, 0.35], fogDen: 0.050, envInt: 0.70, bgInt: 0.64,
    shadowTint: [0.17, 0.21, 0.29], litTint: [1.30, 1.17, 0.89], glow: 0.0,
    ev: 1.16, sparkleCol: [2.75, 2.50, 1.95], waterTint: [0.027, 0.058, 0.041], wb: [1.03, 1.025, 1.00]
  },
  {
    t: 0.56, sunPos: [5.4, 4.4, -3.1], sunCol: [1.0, 0.78, 0.50], sunInt: 2.85,
    skyCol: [0.85, 0.68, 0.58], gndCol: [0.32, 0.25, 0.18], skyInt: 1.32,
    fogCol: [0.48, 0.35, 0.28], fogDen: 0.058, envInt: 0.55, bgInt: 0.46,
    shadowTint: [0.22, 0.18, 0.27], litTint: [1.38, 0.96, 0.62], glow: 0.08,
    ev: 1.15, sparkleCol: [3.1, 2.0, 1.15], waterTint: [0.034, 0.040, 0.036], wb: [1.10, 1.00, 0.92]
  },
  {
    t: 0.66, sunPos: [7.8, 1.75, -3.8], sunCol: [1.0, 0.45, 0.20], sunInt: 2.35,
    skyCol: [0.44, 0.33, 0.56], gndCol: [0.22, 0.15, 0.19], skyInt: 0.98,
    fogCol: [0.30, 0.21, 0.29], fogDen: 0.068, envInt: 0.38, bgInt: 0.30,
    shadowTint: [0.17, 0.14, 0.28], litTint: [1.36, 0.72, 0.46], glow: 0.46,
    ev: 1.18, sparkleCol: [3.1, 1.35, 0.72], waterTint: [0.026, 0.028, 0.042], wb: [1.11, 0.96, 0.97]
  },
  {
    t: 0.86, sunPos: [3.6, 6.8, -3.6], sunCol: [0.52, 0.74, 1.0], sunInt: 1.15,
    skyCol: [0.14, 0.26, 0.48], gndCol: [0.06, 0.13, 0.14], skyInt: 0.66,
    fogCol: [0.042, 0.088, 0.15], fogDen: 0.070, envInt: 0.22, bgInt: 0.14,
    shadowTint: [0.08, 0.16, 0.28], litTint: [0.54, 0.76, 1.08], glow: 1.0,
    ev: 1.16, sparkleCol: [0.95, 1.48, 2.15], waterTint: [0.012, 0.038, 0.056], wb: [0.92, 1.02, 1.16]
  },
]

function lerpVec3(a, b, f) {
  return [lerp(a[0], b[0], f), lerp(a[1], b[1], f), lerp(a[2], b[2], f)]
}

export function sampleDayCycle(phase) {
  const p = ((phase % 1) + 1) % 1
  const n = DAY_KEYS.length
  let i0 = n - 1
  for (let i = 0; i < n; i++) {
    if (DAY_KEYS[i].t <= p) i0 = i
  }
  const i1 = (i0 + 1) % n
  const k0 = DAY_KEYS[i0], k1 = DAY_KEYS[i1]
  const span = i1 === 0 ? (1.0 - k0.t + k1.t) : (k1.t - k0.t)
  const local = i1 === 0 ? (p >= k0.t ? p - k0.t : 1.0 - k0.t + p) : (p - k0.t)
  const f = smoothstep(0, 1, local / max(1e-5, span))
  return {
    sunPos: lerpVec3(k0.sunPos, k1.sunPos, f),
    sunCol: lerpVec3(k0.sunCol, k1.sunCol, f),
    sunInt: lerp(k0.sunInt, k1.sunInt, f),
    skyCol: lerpVec3(k0.skyCol, k1.skyCol, f),
    gndCol: lerpVec3(k0.gndCol, k1.gndCol, f),
    skyInt: lerp(k0.skyInt, k1.skyInt, f),
    fogCol: lerpVec3(k0.fogCol, k1.fogCol, f),
    fogDen: lerp(k0.fogDen, k1.fogDen, f),
    envInt: lerp(k0.envInt, k1.envInt, f),
    bgInt: lerp(k0.bgInt, k1.bgInt, f),
    shadowTint: lerpVec3(k0.shadowTint, k1.shadowTint, f),
    litTint: lerpVec3(k0.litTint, k1.litTint, f),
    glow: lerp(k0.glow, k1.glow, f),
    ev: lerp(k0.ev, k1.ev, f),
    sparkleCol: lerpVec3(k0.sparkleCol, k1.sparkleCol, f),
    waterTint: lerpVec3(k0.waterTint, k1.waterTint, f),
    wb: lerpVec3(k0.wb, k1.wb, f),
  }
}

// ---------------------------------------------------------------------------
// Procedural 3D Brook Trout Geometry (streamlined fusiform body + fins)
// ---------------------------------------------------------------------------
function buildFishGeometry() {
  const positions = []
  const normals = []
  const colors = []
  const indices = []

  // Body lofted along Z: nose at +0.095, tail peduncle at -0.085, forked caudal fin to -0.145
  const segsZ = 20
  const segsR = 14
  const bodyProfile = t => {
    // t in [0..1] from nose to tail peduncle
    if (t < 0.28) {
      const u = t / 0.28
      const rx = 0.019 * pow(sin(u * PI * 0.5), 0.72)
      const ry = 0.025 * pow(sin(u * PI * 0.5), 0.70)
      return [rx, ry]
    }
    const u = (t - 0.28) / 0.72
    const taper = max(0.08, pow(1 - u, 1.38))
    return [0.019 * taper, 0.025 * taper]
  }

  for (let iz = 0; iz <= segsZ; iz++) {
    const t = iz / segsZ
    const z = lerp(0.095, -0.085, t)
    const [rx, ry] = bodyProfile(t)
    for (let ir = 0; ir <= segsR; ir++) {
      const a = (ir / segsR) * TAU
      const x = cos(a) * rx
      const y = sin(a) * ry
      positions.push(x, y, z)
      const nx = cos(a) / max(0.002, rx)
      const ny = sin(a) / max(0.002, ry)
      const nl = Math.hypot(nx, ny) || 1
      normals.push(nx / nl, ny / nl, 0.12 * (0.35 - t))
      // Brook trout coloration: dark mottled olive-teal back, warm coral-amber lateral band, silver belly
      const dorsal = max(0, sin(a))
      const lateral = exp(-pow((sin(a) - 0.05) * 4.5, 2))
      const spot = 0.5 + 0.5 * sin(z * 115.0 + a * 7.0) * cos(z * 73.0 - a * 5.0)
      const r = lerp(0.68, 0.16, dorsal) + lateral * 0.28 + dorsal * spot * 0.14
      const g = lerp(0.73, 0.25, dorsal) + lateral * 0.09 + dorsal * spot * 0.11
      const b = lerp(0.74, 0.18, dorsal) + lateral * 0.04
      colors.push(r, g, b)
    }
  }
  const ring = segsR + 1
  for (let iz = 0; iz < segsZ; iz++) {
    for (let ir = 0; ir < segsR; ir++) {
      const a = iz * ring + ir
      const b = a + 1
      const c = a + ring
      const d = c + 1
      indices.push(a, c, b, b, c, d)
    }
  }

  function addFin(verts, col) {
    const baseIdx = positions.length / 3
    for (const [x, y, z] of verts) {
      positions.push(x, y, z)
      normals.push(1, 0.2, 0)
      colors.push(col[0], col[1], col[2])
    }
    for (let i = 1; i + 1 < verts.length; i++) {
      indices.push(baseIdx, baseIdx + i, baseIdx + i + 1)
      indices.push(baseIdx, baseIdx + i + 1, baseIdx + i)
    }
  }

  // Forked caudal tail fin
  addFin([[0, 0.004, -0.078], [0, 0.032, -0.142], [0, 0.004, -0.116], [0, -0.030, -0.140], [0, -0.004, -0.078]], [0.36, 0.30, 0.22])
  // Dorsal fin
  addFin([[0, 0.022, 0.018], [0, 0.048, -0.014], [0, 0.038, -0.042], [0, 0.014, -0.038]], [0.28, 0.31, 0.20])
  // Paired pectoral fins
  for (const s of [-1, 1]) {
    addFin([[s * 0.016, -0.008, 0.035], [s * 0.046, -0.018, 0.005], [s * 0.022, -0.014, -0.006]], [0.58, 0.42, 0.28])
  }

  const geo = new T.BufferGeometry()
  geo.setAttribute('position', new T.Float32BufferAttribute(positions, 3))
  geo.setAttribute('normal', new T.Float32BufferAttribute(normals, 3))
  geo.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  geo.setIndex(indices)
  geo.computeVertexNormals()
  return geo
}

function exp(x) { return Math.exp(x) }

// ---------------------------------------------------------------------------
// Bioluminescent Floating Spores / Fireflies Particle Layer
// ---------------------------------------------------------------------------
function buildBiolumSpores(depthFn, sharedUniforms) {
  const count = 240
  const pos = new Float32Array(count * 3)
  const phase = new Float32Array(count)
  const size = new Float32Array(count)
  const hueMix = new Float32Array(count)

  for (let i = 0; i < count; i++) {
    const x = rr(-3.2, 3.2)
    const z = rr(-6.2, 4.4)
    const ground = max(0.0, depthFn(x, z))
    const y = ground + rr(0.08, 1.75)
    pos[3 * i] = x
    pos[3 * i + 1] = y
    pos[3 * i + 2] = z
    phase[i] = rr(0, TAU * 4)
    size[i] = rr(12.0, 34.0)
    hueMix[i] = rand() // 0 = creek cyan-emerald spore, 1 = warm firefly gold
  }

  const geo = new T.BufferGeometry()
  geo.setAttribute('position', new T.BufferAttribute(pos, 3))
  geo.setAttribute('aPhase', new T.BufferAttribute(phase, 1))
  geo.setAttribute('aSize', new T.BufferAttribute(size, 1))
  geo.setAttribute('aHue', new T.BufferAttribute(hueMix, 1))

  const mat = new T.ShaderMaterial({
    uniforms: {
      uWindTime: sharedUniforms.uWindTime,
      uGlowIntensity: sharedUniforms.uGlowIntensity,
      uPixelRatio: {value: 1.0},
    },
    transparent: true,
    depthWrite: false,
    blending: T.AdditiveBlending,
    vertexShader: `
      attribute float aPhase, aSize, aHue;
      uniform float uWindTime, uGlowIntensity, uPixelRatio;
      varying float vAlpha, vHue;
      void main(){
        vec3 p = position;
        float t = uWindTime;
        p.x += sin(t * 0.42 + aPhase) * 0.24 + cos(t * 0.19 + aPhase * 1.7) * 0.12;
        p.y += sin(t * 0.65 + aPhase * 1.3) * 0.14;
        p.z += cos(t * 0.36 + aPhase * 0.9) * 0.22;
        float blink = 0.42 + 0.58 * pow(0.5 + 0.5 * sin(t * 1.85 + aPhase * 2.7), 2.2);
        vAlpha = uGlowIntensity * blink;
        vHue = aHue;
        vec4 mv = modelViewMatrix * vec4(p, 1.0);
        gl_Position = projectionMatrix * mv;
        gl_PointSize = aSize * uPixelRatio * (2.6 / max(0.6, -mv.z)) * (0.45 + 0.55 * vAlpha);
      }
    `,
    fragmentShader: `
      varying float vAlpha, vHue;
      void main(){
        if (vAlpha < 0.01) discard;
        vec2 c = gl_PointCoord - 0.5;
        float d = length(c) * 2.0;
        if (d > 1.0) discard;
        float core = exp(-d * d * 7.5);
        float halo = exp(-d * d * 2.2) * 0.45;
        vec3 aqua = vec3(0.24, 1.0, 0.82);
        vec3 amber = vec3(1.0, 0.84, 0.36);
        vec3 col = mix(aqua, amber, smoothstep(0.32, 0.82, vHue));
        gl_FragColor = vec4(col * (core * 1.9 + halo), (core + halo) * vAlpha);
      }
    `,
  })
  const points = new T.Points(geo, mat)
  points.frustumCulled = false
  return points
}

// ---------------------------------------------------------------------------
// Main Fernwater V2 Glen Builder
// ---------------------------------------------------------------------------
export async function glenV2(renderer, opts = {}) {
  seed = 92209
  const [rockA, rockB, fern, grass, root, log, leaves, blades, bed, layout, env, wood, woodNormal] = await Promise.all([
    mesh('rock_moss_set_01', '4k'), mesh('rock_moss_set_02', '4k'), mesh('fern_02', '2k'), mesh('grass_medium_01'),
    mesh('pine_roots'), mesh('dead_tree_trunk'), tex('fern_02_alpha_2k'), tex('grass_medium_01_alpha_1k'),
    binary('bed', Float32Array), fetch(base + 'placement.json').then(r => r.json()), new RGBELoader().loadAsync(base + 'mossy_forest_2k.hdr'),
    tex('bark_willow_diff_1k', true), tex('bark_willow_nor_gl_1k')
  ])

  const sharedUniforms = {
    uWindTime: {value: 0},
    uWindStrength: {value: opts.wind ?? 1.0},
    uWindDir: {value: new T.Vector2(0.86, 0.51)},
    uGlowIntensity: {value: 0.0},
    uShadowTint: {value: new T.Vector3(0.17, 0.21, 0.29)},
    uLitTint: {value: new T.Vector3(1.30, 1.17, 0.89)},
  }

  const treatedMaterials = new WeakSet()
  function treatV2(m, kind) {
    if (treatedMaterials.has(m)) return
    treatedMaterials.add(m)
    if (m.map) m.map.anisotropy = 6
    if (m.normalMap) m.normalMap.anisotropy = 5
    if (kind === 'rock') {
      m.color.setRGB(0.85, 1.04, 0.75)
      m.normalScale.set(0.79, 0.79)
      m.roughness = 0.88
    }
    const isFoliage = kind === 'leaf'
    const isBark = kind === 'bark'
    const canGlow = kind === 'rock' || kind === 'leaf'

    m.onBeforeCompile = shader => {
      Object.assign(shader.uniforms, sharedUniforms)
      const windVertDecl = `
        uniform float uWindTime, uWindStrength;
        uniform vec2 uWindDir;
        varying vec3 site;
        varying float vLocalH;
      `
      const windDeform = isFoliage ? `
        vec3 basePos = transformed;
        vec4 instOrigin = vec4(0.0, 0.0, 0.0, 1.0);
        #ifdef USE_INSTANCING
          instOrigin = instanceMatrix * instOrigin;
        #endif
        vec3 rootW = (modelMatrix * instOrigin).xyz;
        float tipDist = max(0.0, basePos.y) + 0.55 * length(basePos.xz);
        float bend = pow(clamp(tipDist * 1.18, 0.0, 1.6), 1.65);
        float gustPrimary = sin(rootW.x * 0.65 + rootW.z * 0.42 - uWindTime * 1.75);
        float gustCross = cos(rootW.x * 1.48 - rootW.z * 1.15 + uWindTime * 2.95);
        float flutter = sin(uWindTime * 7.6 + rootW.x * 8.1 + rootW.z * 6.4 + basePos.x * 13.0) * 0.22;
        float surge = 0.58 + 0.42 * sin(uWindTime * 0.55 + rootW.z * 0.25);
        float amp = uWindStrength * surge * 0.095 * bend;
        vec2 sway = uWindDir * (gustPrimary * 0.72 + flutter) + vec2(-uWindDir.y, uWindDir.x) * (gustCross * 0.44);
        transformed.x += sway.x * amp;
        transformed.z += sway.y * amp;
        transformed.y -= min(0.14, dot(sway, sway) * amp * 0.42);
        vLocalH = tipDist;
      ` : isBark ? `
        vec4 instOrigin = vec4(0.0, 0.0, 0.0, 1.0);
        #ifdef USE_INSTANCING
          instOrigin = instanceMatrix * instOrigin;
        #endif
        vec3 rootW = (modelMatrix * instOrigin).xyz;
        float hNorm = max(0.0, (transformed.y + 7.0) / 14.0);
        float treeSway = sin(uWindTime * 0.85 + rootW.x * 0.25 + rootW.z * 0.18) * 0.16 * uWindStrength * hNorm * hNorm;
        transformed.x += uWindDir.x * treeSway;
        transformed.z += uWindDir.y * treeSway;
        vLocalH = hNorm;
      ` : `
        vLocalH = max(0.0, transformed.y);
      `
      shader.vertexShader = windVertDecl + shader.vertexShader
        .replace('#include <begin_vertex>', `#include <begin_vertex>\n${windDeform}`)
        .replace('#include <project_vertex>', `
          vec4 point = vec4(transformed, 1.0);
          #ifdef USE_INSTANCING
            point = instanceMatrix * point;
          #endif
          site = (modelMatrix * point).xyz;
          #include <project_vertex>
        `)

      const glowFrag = canGlow ? `
        if (uGlowIntensity > 0.005) {
          float bankMask = smoothstep(-0.02, 0.04, site.y) * (1.0 - smoothstep(0.28, 0.92, site.y));
          float vein = smoothstep(0.56, 0.86, lobe(site.xz * 6.8 + vec2(1.3, 2.7)) * 0.65 + lobe(site.xz * 19.0) * 0.35);
          float pulse = 0.68 + 0.32 * sin(uWindTime * 1.45 + site.x * 2.2 + site.z * 1.9);
          ${isFoliage ? `
            float tipGlow = smoothstep(0.28, 0.85, vLocalH) * smoothstep(0.54, 0.82, lobe(site.xz * 9.5));
            outgoingLight += vec3(0.10, 0.96, 0.72) * tipGlow * pulse * uGlowIntensity * 0.68;
          ` : `
            outgoingLight += vec3(0.08, 0.88, 0.78) * bankMask * vein * pulse * uGlowIntensity * 0.72;
          `}
        }
      ` : ''

      shader.fragmentShader = `
        uniform float uWindTime, uGlowIntensity;
        uniform vec3 uShadowTint, uLitTint;
        varying vec3 site;
        varying float vLocalH;
      ` + moss + shader.fragmentShader
        .replace('#include <roughnessmap_fragment>', `
          #include <roughnessmap_fragment>
          float waterline = 1.0 - smoothstep(-0.008, 0.065 + 0.055 * lobe(site.xz * 11.0), site.y);
          roughnessFactor = mix(roughnessFactor, 0.185, waterline * 0.91);
          diffuseColor.rgb *= 1.0 - 0.48 * waterline;
        `)
        .replace('#include <opaque_fragment>', `
          float light = gobo(site);
          outgoingLight *= mix(uShadowTint, uLitTint, light);
          outgoingLight *= mix(0.56, 1.0, smoothstep(-0.002, 0.17, site.y));
          if (site.y < -0.01) outgoingLight *= 1.65;
          ${glowFrag}
          #include <opaque_fragment>
        `)
    }
    m.customProgramCacheKey = () => `v2-${kind}`
    m.needsUpdate = true
  }

  const stack = new T.Scene()
  env.mapping = T.EquirectangularReflectionMapping
  stack.environment = env
  stack.environmentIntensity = opts.env ?? 0.67
  stack.background = env
  stack.backgroundIntensity = 0.63
  stack.backgroundBlurriness = 0.05
  stack.environmentRotation.y = stack.backgroundRotation.y = 1.3
  stack.fog = new T.FogExp2(0x677559, 0.053)

  const go = new Map()
  function add(ref, matrix, tint = 1) {
    if (!go.has(ref)) go.set(ref, [])
    go.get(ref).push([matrix, new T.Color(tint, tint, tint)])
  }

  const rock = [...rockA, ...rockB]
  for (const [i, scale, mx, my, mz, x, y, z, theta] of layout) {
    const a = new T.Matrix4().makeRotationY(theta).scale(V(scale, scale, scale))
    a.setPosition(V(x, y, z).sub(V(mx, my, mz).applyMatrix4(a)))
    treatV2(rock[i].material, 'rock')
    add(rock[i], a, rr(0.68, 1.22))
  }

  function depth(x, z) {
    const i = mapN(floor((x + 2.8) * 40), 0, 223)
    const j = mapN(floor((z + 5.6) * 40), 0, 447)
    const inside = bed[i + 224 * j]
    return inside + max(0, abs(x) - 2.78) * 0.46 + max(0, abs(z) - 5.58) * 0.073
  }

  function scatter(lib, x, y, z, s, a = 0, lean = 0) {
    const ref = lib[floor(rand() * lib.length)]
    const mat = new T.Matrix4().makeRotationFromEuler(new T.Euler(lean, a, 0, 'YXZ')).scale(V(s, s, s)).setPosition(x, y, z)
    add(ref, mat, rr(0.65, 1.18))
  }

  for (const [library, alpha] of [[fern, leaves], [grass, blades]]) {
    for (const obj of library) {
      const m = obj.material
      m.alphaMap = alpha
      m.alphaTest = 0.38
      m.transparent = false
      m.depthWrite = true
      m.side = T.DoubleSide
      m.color.setRGB(0.74, 1.16, 0.56)
      treatV2(m, 'leaf')
    }
  }
  root.forEach(o => treatV2(o.material, 'root'))
  log.forEach(o => treatV2(o.material, 'log'))

  for (const side of [-1, 1]) {
    for (let i = 0; i < 108; i++) {
      const x = side * rr(1.48, 4.7), z = rr(-8, 5)
      scatter(fern, x, depth(x, z) - 0.04, z, rr(0.76, 1.95), rr(0, TAU), rr(-0.27, 0.27))
    }
    for (let i = 0; i < 185; i++) {
      const x = side * rr(1.32, 3.39), z = rr(-7.5, 5.4)
      scatter(grass, x, depth(x, z) - 0.024, z, rr(0.85, 2.25), rr(0, TAU))
    }
    for (let i = 0; i < 5; i++) {
      const x = side * rr(1.36, 2.35), z = rr(-5, 3.66)
      scatter(root, x, depth(x, z) + 0.033, z, rr(0.58, 1.24), rr(-0.84, 0.84))
    }
    for (let i = 0; i < 10; i++) {
      const x = side * rr(1.6, 2.87), z = rr(-7.2, 3.5)
      scatter(log, x, depth(x, z) + 0.06, z, rr(0.16, 0.48), rr(-1.25, 1.25))
    }
  }
  scatter(log, 0.36, 0.39, -4.73, 1.28, 0.286, 0.14)
  scatter(log, -1.53, 0.16, 1.67, 0.63, 1.45, -0.17)

  const tree = new T.Mesh(
    new T.CylinderGeometry(0.182, 0.29, 14, 14),
    new T.MeshStandardMaterial({map: wood, normalMap: woodNormal, roughness: 0.95})
  )
  wood.repeat.set(1, 6)
  woodNormal.repeat.set(1, 6)
  treatV2(tree.material, 'bark')
  for (let i = 0; i < 133; i++) {
    const x = rr(-13, 13), z = rr(-20, 7)
    if (abs(x) < 3.28 && z > -7.3) continue
    const a = new T.Matrix4().makeRotationFromEuler(new T.Euler(rr(-0.07, 0.07), rr(-3, 3), rr(-0.08, 0.08)))
    const r = rr(0.47, 1.52)
    a.scale(V(r, 1, r)).setPosition(x, 6.3 + depth(x, z), z)
    add(tree, a, rr(0.55, 1.16))
  }
  for (let i = 0; i < 85; i++) {
    const z = rr(-12, -5.6), x = rr(-8, 8)
    scatter(fern, x, depth(x, z) - 0.07, z, rr(1.1, 2.8), rr(0.1, TAU))
  }

  function geometry(width, len, sx, sz, off) {
    const g = new T.PlaneGeometry(width, len, sx, sz)
    g.rotateX(-PI / 2)
    const pos = g.attributes.position, uv = g.attributes.uv, colors = []
    for (let i = 0; i < pos.count; i++) {
      const x = pos.getX(i), z = pos.getZ(i) + off
      const rough = 0.0042 * sin(z * 59.4 + x * 31) + 0.0034 * sin(z * 34 - x * 67) + 0.006 * (rand() - 0.5)
      const y = depth(x, z) + rough
      pos.setY(i, y)
      pos.setZ(i, z)
      uv.setXY(i, (x + 0.06 * sin(z * 3.4)) * 0.43, (z + 0.043 * sin(x * 3.7)) * 0.43)
      const b = 0.68 + 0.24 * sin(2.91 * x + z * 2.14) + 0.08 * sin(z * 6 - x * 8)
      colors.push(b, b * 0.98, b * 0.86)
    }
    g.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
    g.computeVertexNormals()
    return g
  }

  const [gravel, normal, rough, forest, surface, pebs, pebNormal] = await Promise.all([
    tex('dry_river_pebbles_diff_2k', true), tex('dry_river_pebbles_nor_gl_2k'), tex('dry_river_pebbles_rough_2k'),
    tex('forest_ground_04_diff_2k', true), tex('forest_ground_04_nor_gl_2k'),
    tex('ganges_river_pebbles_diff_1k', true), tex('ganges_river_pebbles_nor_gl_1k')
  ])

  const soil = new T.MeshStandardMaterial({map: gravel, normalMap: normal, roughnessMap: rough, vertexColors: true})
  treatV2(soil, 'bed')
  const baseHook = soil.onBeforeCompile
  soil.onBeforeCompile = shader => {
    baseHook(shader)
    shader.uniforms.leafLitter = {value: forest}
    shader.uniforms.litterN = {value: surface}
    shader.fragmentShader = 'uniform sampler2D leafLitter,litterN;\n' + shader.fragmentShader
      .replace('#include <map_fragment>', `
        float bank = smoothstep(-0.07, 0.14, site.y);
        diffuseColor.rgb *= mix(texture2D(map, vMapUv).rgb * 1.77, texture2D(leafLitter, site.xz * 0.45).rgb, bank);
      `)
      .replace('#include <normal_fragment_maps>', `
        vec3 ns = mix(texture2D(normalMap, vNormalMapUv).xyz, texture2D(litterN, site.xz * 0.45).xyz, bank) * 2.0 - 1.0;
        normal = normalize(tbn * ns);
      `)
  }
  const terrain = new T.Mesh(geometry(13, 21, 360, 620, -3), soil)
  terrain.receiveShadow = true
  stack.add(terrain)

  const stoneMat = new T.MeshStandardMaterial({map: pebs, normalMap: pebNormal, roughness: 0.71})
  treatV2(stoneMat, 'pebbles')
  const stones = gen(6, i => {
    const g = new T.IcosahedronGeometry(1, 1)
    const p = g.attributes.position, uv = g.attributes.uv
    for (let k = 0; k < p.count; k++) {
      const x = p.getX(k), y = p.getY(k), z = p.getZ(k)
      const scale = 0.94 + 0.08 * sin(3 * x + y * 6 + 4 * z + i * 3)
      p.setXYZ(k, x * scale, y * scale, z * scale)
      uv.setXY(k, x * 0.014 + 0.07 + i * 0.17, z * 0.014 + 0.124 + i * 0.128)
    }
    return new T.Mesh(g, stoneMat)
  })
  for (let i = 0; i < 3240; i++) {
    const x = rr(-1.86, 1.86), z = rr(-5.1, 4.1)
    const r = 0.014 + 0.105 * rand() ** 4, thick = r * rr(0.32, 0.71)
    const M = new T.Matrix4().makeRotationFromEuler(new T.Euler(rr(-0.29, 0.29), rr(0.1, TAU), rr(-0.31, 0.31)))
    M.scale(V(r, thick, r * rr(0.51, 1.14))).setPosition(x, depth(x, z) + 0.004, z)
    add(stones[i % 6], M, rr(0.27, 1.11))
  }

  for (const [ref, list] of go) {
    const o = new T.InstancedMesh(ref.geometry, ref.material, list.length)
    list.forEach(([transform, color], j) => { o.setMatrixAt(j, transform); o.setColorAt(j, color) })
    o.castShadow = o.receiveShadow = true
    o.computeBoundingSphere()
    stack.add(o)
  }

  // -------------------------------------------------------------------------
  // Animated Swimming Creek Fish (10 Brook Trout on Submerged Splines)
  // -------------------------------------------------------------------------
  const fishGeo = buildFishGeometry()
  const fishSpecs = [
    {pts: [[-0.28, -0.85], [0.18, -0.35], [0.22, 0.55], [-0.22, 0.92], [-0.42, 0.10]], speed: 0.068, scale: 1.25, phase: 0.0},
    {pts: [[-0.12, -0.45], [0.34, 0.12], [0.05, 1.15], [-0.36, 0.65], [-0.30, -0.15]], speed: 0.058, scale: 1.08, phase: 0.34},
    {pts: [[-0.45, -1.60], [0.08, -1.10], [0.24, -0.35], [-0.15, -0.10], [-0.48, -0.95]], speed: 0.064, scale: 1.18, phase: 0.61},
    {pts: [[0.14, 0.15], [0.44, 0.78], [0.16, 1.62], [-0.22, 1.25], [-0.08, 0.52]], speed: 0.072, scale: 0.96, phase: 0.19},
    {pts: [[-0.08, -1.95], [0.32, -1.45], [0.12, -0.68], [-0.34, -0.98], [-0.28, -1.62]], speed: 0.055, scale: 1.12, phase: 0.82},
    {pts: [[-0.36, 0.25], [0.06, 0.55], [0.18, 1.32], [-0.14, 1.48], [-0.46, 0.88]], speed: 0.076, scale: 0.88, phase: 0.47},
    {pts: [[-0.04, -0.25], [0.26, 0.28], [0.08, 0.88], [-0.24, 0.42], [-0.18, -0.12]], speed: 0.084, scale: 0.82, phase: 0.11},
    {pts: [[0.02, -1.25], [0.38, -0.70], [0.25, 0.18], [-0.06, -0.18], [-0.16, -0.88]], speed: 0.062, scale: 1.04, phase: 0.55},
    {pts: [[-0.22, 0.85], [0.14, 1.22], [0.04, 1.98], [-0.32, 1.68], [-0.35, 1.18]], speed: 0.069, scale: 0.92, phase: 0.73},
    {pts: [[-0.18, -0.68], [0.16, -0.15], [0.12, 0.45], [-0.18, 0.22], [-0.26, -0.35]], speed: 0.079, scale: 1.15, phase: 0.29},
  ]

  const fishSchool = fishSpecs.map((spec, idx) => {
    const curvePts = spec.pts.map(([x, z]) => {
      const bedY = depth(x, z)
      const y = min(-0.048, max(bedY + 0.042, bedY * 0.55))
      return V(x, y, z)
    })
    const curve = new T.CatmullRomCurve3(curvePts, true, 'catmullrom', 0.5)
    const fishU = {
      uSwimTime: sharedUniforms.uWindTime,
      uSwimFreq: {value: 7.5 + (idx % 4) * 1.15},
      uFishPhase: {value: idx * 1.93},
      uGlowIntensity: sharedUniforms.uGlowIntensity,
    }
    const mat = new T.MeshStandardMaterial({
      vertexColors: true,
      roughness: 0.26,
      metalness: 0.18,
      side: T.DoubleSide,
    })
    mat.onBeforeCompile = shader => {
      Object.assign(shader.uniforms, fishU)
      shader.vertexShader = `
        uniform float uSwimTime, uSwimFreq, uFishPhase;
      ` + shader.vertexShader.replace('#include <begin_vertex>', `
        #include <begin_vertex>
        float tailW = pow(clamp((0.06 - transformed.z) / 0.20, 0.0, 1.0), 1.6);
        float wag = sin(uSwimTime * uSwimFreq - transformed.z * 28.0 + uFishPhase);
        transformed.x += wag * 0.028 * tailW;
      `)
      shader.fragmentShader = `
        uniform float uGlowIntensity;
      ` + shader.fragmentShader.replace('#include <opaque_fragment>', `
        outgoingLight += vec3(0.08, 0.46, 0.52) * uGlowIntensity * 0.34;
        #include <opaque_fragment>
      `)
    }
    mat.customProgramCacheKey = () => `trout-${idx}`
    const m = new T.Mesh(fishGeo, mat)
    m.scale.setScalar(spec.scale)
    m.castShadow = false
    m.receiveShadow = true
    stack.add(m)
    return {mesh: m, curve, speed: spec.speed, phase: spec.phase, idx}
  })

  // Bioluminescent drifting creek spores / fireflies
  const spores = buildBiolumSpores(depth, sharedUniforms)
  stack.add(spores)

  // Lights
  const sun = new T.DirectionalLight(0xffebc6, opts.sun ?? 3.15)
  sun.position.set(-4.2, 8.6, -2.4)
  sun.castShadow = true
  Object.assign(sun.shadow.camera, {left: -6.5, right: 6.5, top: 6.5, bottom: -6.5, near: 0.1, far: 26})
  sun.shadow.camera.updateProjectionMatrix()
  sun.shadow.mapSize.set(2048, 2048)
  sun.shadow.bias = -0.00024
  sun.shadow.normalBias = 0.012
  sun.shadow.radius = 2.2
  renderer.shadowMap.enabled = true
  renderer.shadowMap.type = T.PCFSoftShadowMap
  renderer.shadowMap.autoUpdate = false
  renderer.shadowMap.needsUpdate = true

  const sky = new T.HemisphereLight(0xb7e3ff, 0x596a40, opts.sky ?? 1.64)
  stack.add(sun, sky)

  // Per-frame animation & day-night cycle updater
  const pCur = V(), pNext = V()
  function update(t, dayPhase) {
    sharedUniforms.uWindTime.value = t
    sharedUniforms.uWindStrength.value = (opts.wind ?? 1.0) * (0.85 + 0.30 * sin(t * 0.41) + 0.15 * cos(t * 0.97))

    // Day/night lighting & atmosphere
    const dc = sampleDayCycle(dayPhase)
    sun.position.set(...dc.sunPos)
    sun.color.setRGB(...dc.sunCol)
    sun.intensity = dc.sunInt
    sky.color.setRGB(...dc.skyCol)
    sky.groundColor.setRGB(...dc.gndCol)
    sky.intensity = dc.skyInt
    stack.fog.color.setRGB(...dc.fogCol)
    stack.fog.density = dc.fogDen
    stack.environmentIntensity = dc.envInt * (opts.envScale ?? 1.0)
    stack.backgroundIntensity = dc.bgInt
    sharedUniforms.uShadowTint.value.set(...dc.shadowTint)
    sharedUniforms.uLitTint.value.set(...dc.litTint)
    sharedUniforms.uGlowIntensity.value = dc.glow
    renderer.shadowMap.needsUpdate = true

    // Advance swimming creek fish along underwater curves
    for (const f of fishSchool) {
      const u = ((t * f.speed + f.phase) % 1 + 1) % 1
      const u2 = ((u + 0.006) % 1 + 1) % 1
      f.curve.getPointAt(u, pCur)
      f.curve.getPointAt(u2, pNext)
      // Gentle vertical cruise bob while staying strictly underwater
      const bedY = depth(pCur.x, pCur.z)
      pCur.y = min(-0.042, max(bedY + 0.036, pCur.y + 0.012 * sin(t * 1.4 + f.idx * 2.1)))
      f.mesh.position.copy(pCur)
      f.mesh.lookAt(pNext.x, pCur.y, pNext.z)
    }
    return dc
  }

  return {stack, env, sun, sky, depth, update, sharedUniforms}
}
