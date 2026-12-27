// Fernwater 2.0 modular visual & atmospheric upgrade engine.
// Non-destructively extends glen.js & brook.js with:
//   1) Multi-frequency vertex-shader wind sway on ferns (fern_02) & shoreline grass (grass_medium_01)
//   2) Instanced swimming brook trout / minnows with articulated tail-undulation shaders steering along D2Q9 flow
//   3) Bioluminescent water caustics, underwater glowing spores, and dusk/night firefly bokeh particles
//   4) Continuous 24-hour Day-to-Night cycle (dawn -> midday sun shafts -> sunset -> twilight -> moonlit starfield)
import * as T from 'three'
import { moss } from './glen.js'

const { sin, cos, PI, min, max, floor, abs, hypot, atan2, sqrt } = Math

function makeRng(seed = 20261227) {
  let s = seed >>> 0
  return () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296)
}

export function createSharedUniforms() {
  return {
    uTime: { value: 0 },
    uWindStrength: { value: 1.0 },
    uWindDir: { value: new T.Vector2(0.82, 0.57) },
    uDayTint: { value: new T.Color(1.0, 0.98, 0.92) },
    uShadeTint: { value: new T.Color(0.18, 0.22, 0.30) },
    uNightFactor: { value: 0.0 },
    uGlowIntensity: { value: 1.0 },
    uLightDir: { value: new T.Vector3(-0.43, 0.81, -0.32).normalize() },
    uLightColor: { value: new T.Color(1.0, 0.93, 0.78) },
    uWaterTint: { value: new T.Color(0.028, 0.062, 0.045) },
    uSkyZenith: { value: new T.Color(0.18, 0.42, 0.74) },
    uSkyHorizon: { value: new T.Color(0.68, 0.80, 0.76) },
    uSunScreenCol: { value: new T.Color(1.0, 0.88, 0.65) },
  }
}

// ---------------------------------------------------------------------------
// 1. Non-Destructive Foliage Wind Sway + Day/Night Shader Hook on glen.js stack
// ---------------------------------------------------------------------------
export function installFoliageWindAndDayNight(stack, sharedU) {
  const patched = new WeakSet()
  let foliageMeshCount = 0
  let worldMeshCount = 0

  stack.traverse(obj => {
    if (!obj.isMesh || !obj.material) return
    const mats = Array.isArray(obj.material) ? obj.material : [obj.material]
    for (const m of mats) {
      const isFoliage = m.alphaTest > 0.01 && obj.isInstancedMesh
      if (isFoliage) foliageMeshCount++
      else worldMeshCount++
      if (patched.has(m)) continue
      patched.add(m)

      const prevCompile = m.onBeforeCompile
      const prevKey = m.customProgramCacheKey ? m.customProgramCacheKey() : ''
      m.onBeforeCompile = (shader, renderer) => {
        if (prevCompile) prevCompile(shader, renderer)
        Object.assign(shader.uniforms, {
          uTime: sharedU.uTime,
          uWindStrength: sharedU.uWindStrength,
          uWindDir: sharedU.uWindDir,
          uDayTint: sharedU.uDayTint,
          uShadeTint: sharedU.uShadeTint,
          uNightFactor: sharedU.uNightFactor,
          uGlowIntensity: sharedU.uGlowIntensity,
        })

        if (isFoliage) {
          // Multi-frequency gust turbulence + quadratic cantilever stem bending
          shader.vertexShader =
            `uniform float uTime, uWindStrength;\nuniform vec2 uWindDir;\n` +
            shader.vertexShader.replace(
              '#include <begin_vertex>',
              `#include <begin_vertex>
              {
                vec4 instOrigin = vec4(0.0, 0.0, 0.0, 1.0);
                #ifdef USE_INSTANCING
                  instOrigin = instanceMatrix * instOrigin;
                #endif
                vec3 wOrigin = (modelMatrix * instOrigin).xyz;
                float heightFlex = clamp(max(0.0, position.y) * 1.55 + length(position.xz) * 0.42, 0.0, 1.85);
                float bendFactor = heightFlex * heightFlex;
                float phase = dot(wOrigin.xz, uWindDir * 0.68) + wOrigin.x * 0.41;
                // Primary rolling gust wave + secondary cross-eddy + rapid frond tip flutter
                float gust = sin(uTime * 1.55 - phase) * 0.58 + sin(uTime * 0.67 - phase * 0.43 + 1.4) * 0.42;
                float crossGust = cos(uTime * 2.35 + wOrigin.z * 0.92 - wOrigin.x * 0.55) * 0.36;
                float flutter = sin(uTime * 6.8 + position.x * 14.0 + position.z * 11.0 + wOrigin.x * 3.1) * 0.095;
                float amp = uWindStrength * 0.072 * bendFactor;
                vec2 perp = vec2(-uWindDir.y, uWindDir.x);
                vec2 sway = uWindDir * (gust * amp + flutter * uWindStrength * 0.032 * heightFlex)
                          + perp * (crossGust * amp * 0.55);
                transformed.x += sway.x;
                transformed.z += sway.y;
                // Natural arc length conservation (slight vertical dip as frond bends)
                transformed.y -= min(0.06, dot(sway, sway) * 0.9);
              }`
            )
        }

        // Inject smooth Day-to-Night tinting + subtle creekside bioluminescent glow at night
        shader.fragmentShader =
          `uniform vec3 uDayTint, uShadeTint;\nuniform float uNightFactor, uGlowIntensity, uTime;\n` +
          shader.fragmentShader.replace(
            '#include <dithering_fragment>',
            `{
              // Modulate scene lighting toward dawn/sunset/moonlight palette
              vec3 dnGrade = mix(uShadeTint * 1.45, uDayTint, 0.62);
              gl_FragColor.rgb *= mix(vec3(1.0), dnGrade, 0.68);
              // Subtle bioluminescent teal bounce near wet rocks/banks at dusk & night
              #ifdef USE_COLOR
              #endif
              float nightVis = uNightFactor * uGlowIntensity;
              if (nightVis > 0.01) {
                float bankGlow = smoothstep(0.32, -0.05, site.y) * smoothstep(-0.35, -0.02, site.y);
                float shimmer = 0.55 + 0.45 * sin(site.x * 6.4 + site.z * 5.1 - uTime * 2.1);
                gl_FragColor.rgb += vec3(0.035, 0.16, 0.19) * bankGlow * shimmer * nightVis * 0.65;
              }
            }
            #include <dithering_fragment>`
          )
      }
      m.customProgramCacheKey = () => `${prevKey}_fw2_${isFoliage ? 'wind' : 'world'}`
      m.needsUpdate = true
    }
  })

  return { foliageMeshCount, worldMeshCount }
}

// ---------------------------------------------------------------------------
// 2. Instanced Swimming Fish (Brook Trout / Minnows) w/ Tail Undulation Shader
// ---------------------------------------------------------------------------
function buildFishGeometry() {
  // Streamlined fusiform fish body aligned along +Z (nose at +0.095, tail tip at -0.105)
  const segZ = 18
  const segR = 12
  const positions = []
  const colors = []
  const indices = []

  for (let iz = 0; iz <= segZ; iz++) {
    const t = iz / segZ // 0 = nose (+Z), 1 = tail tip (-Z)
    const z = 0.095 - t * 0.20

    // Fusiform trout cross-section profile
    let rx, ry
    if (t < 0.76) {
      const s = t / 0.76
      rx = 0.019 * Math.pow(sin(s * PI), 0.72) * (1.0 - 0.35 * s)
      ry = 0.028 * Math.pow(sin(s * PI), 0.65) * (1.0 - 0.24 * s)
    } else {
      // Caudal tail fin flare (thin horizontally, tall vertically)
      const s = (t - 0.76) / 0.24
      rx = 0.0022 * (1.0 - 0.45 * s)
      ry = 0.006 + 0.028 * s
    }

    for (let ir = 0; ir <= segR; ir++) {
      const a = (ir / segR) * PI * 2
      const cx = cos(a) * rx
      let cy = sin(a) * ry
      // Slight fork notch at caudal fin center
      const forkZ = t > 0.86 ? (1.0 - abs(sin(a))) * 0.016 * ((t - 0.86) / 0.14) : 0
      positions.push(cx, cy, z + forkZ)

      // Brook trout / creek minnow vertex coloration:
      // olive-bronze back, iridescent copper-gold lateral stripe, silvery belly
      const dorsal = sin(a) // +1 top, -1 bottom
      let r, g, b
      if (dorsal > 0.2) {
        const spot = 0.86 + 0.14 * sin(t * 48.0 + a * 7.0)
        r = 0.24 * spot; g = 0.30 * spot; b = 0.18 * spot
      } else if (dorsal > -0.25) {
        // Iridescent gold-rose lateral line
        r = 0.64; g = 0.56; b = 0.42
      } else {
        // Silvery cream belly
        r = 0.76; g = 0.80; b = 0.78
      }
      if (t > 0.78) { r *= 0.78; g *= 0.72; b *= 0.64 }
      colors.push(r, g, b)
    }
  }

  const stride = segR + 1
  for (let iz = 0; iz < segZ; iz++) {
    for (let ir = 0; ir < segR; ir++) {
      const a = iz * stride + ir
      const b = a + stride
      indices.push(a, b, a + 1, a + 1, b, b + 1)
    }
  }

  // Add subtle dorsal fin & twin pectoral fins
  const addTri = (p0, p1, p2, col) => {
    const base = positions.length / 3
    positions.push(...p0, ...p1, ...p2)
    colors.push(...col, ...col, ...col)
    indices.push(base, base + 1, base + 2, base, base + 2, base + 1)
  }
  addTri([0, 0.022, 0.015], [0, 0.044, -0.024], [0, 0.016, -0.036], [0.28, 0.32, 0.20])
  for (const s of [-1, 1]) {
    addTri([s * 0.012, -0.008, 0.032], [s * 0.036, -0.017, 0.005], [s * 0.010, -0.012, -0.004], [0.55, 0.48, 0.36])
  }

  const geo = new T.BufferGeometry()
  geo.setAttribute('position', new T.Float32BufferAttribute(positions, 3))
  geo.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
  geo.setIndex(indices)
  geo.computeVertexNormals()
  return geo
}

export function createFishSchool(scene, depthFn, flowLookup, sharedU, maxCount = 64) {
  const rng = makeRng(7741)
  const geo = buildFishGeometry()

  // Per-instance phase & tail-beat frequency attributes
  const swimMeta = new Float32Array(maxCount * 2)
  for (let i = 0; i < maxCount; i++) {
    swimMeta[i * 2] = rng() * PI * 2 // phase offset
    swimMeta[i * 2 + 1] = 6.5 + rng() * 4.5 // base tail beat speed
  }
  geo.setAttribute('aSwim', new T.InstancedBufferAttribute(swimMeta, 2))

  const mat = new T.MeshStandardMaterial({
    vertexColors: true,
    roughness: 0.28,
    metalness: 0.24,
    side: T.DoubleSide,
  })
  mat.onBeforeCompile = shader => {
    shader.uniforms.uTime = sharedU.uTime
    shader.uniforms.uNightFactor = sharedU.uNightFactor
    shader.uniforms.uGlowIntensity = sharedU.uGlowIntensity
    shader.vertexShader =
      `attribute vec2 aSwim;\nuniform float uTime;\nvarying float vFishSpine;\n` +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
        {
          // Nose is at z=+0.095, tail tip at z=-0.105 -> normalized spine [0..1]
          float spine = clamp((0.095 - transformed.z) / 0.20, 0.0, 1.0);
          vFishSpine = spine;
          float wave = sin(uTime * aSwim.y + aSwim.x - spine * 5.2);
          // Articulated S-curve: head nearly still, caudal fin whips smoothly
          float amp = 0.002 + 0.026 * pow(spine, 1.75);
          transformed.x += wave * amp;
        }`
      )
    shader.fragmentShader =
      `uniform float uNightFactor, uGlowIntensity;\nvarying float vFishSpine;\n` +
      shader.fragmentShader.replace(
        '#include <dithering_fragment>',
        `// Faint iridescent moonlight / bioluminescent scale sheen at night
        gl_FragColor.rgb += vec3(0.06, 0.22, 0.26) * uNightFactor * uGlowIntensity * (0.35 + 0.65 * (1.0 - vFishSpine));
        #include <dithering_fragment>`
      )
  }
  mat.customProgramCacheKey = () => 'fernwater_v2_fish'

  const mesh = new T.InstancedMesh(geo, mat, maxCount)
  mesh.frustumCulled = false
  mesh.castShadow = false
  mesh.receiveShadow = true
  mesh.renderOrder = 1
  scene.add(mesh)

  // Spawn fish inside deeper wet channels of the creek
  const fishes = []
  for (let i = 0; i < maxCount; i++) {
    let x = 0, z = 0, bed = -0.15
    for (let tries = 0; tries < 40; tries++) {
      const tx = (rng() - 0.5) * 2.5
      const tz = rng() * 7.8 - 4.4
      const b = depthFn(tx, tz)
      if (b < -0.065) { x = tx; z = tz; bed = b; break }
    }
    const scale = 0.72 + rng() * 0.95 // mix of minnows & creek trout
    fishes.push({
      x, z,
      y: max(bed + 0.035, min(-0.032, bed * 0.45)),
      vx: (rng() - 0.5) * 0.15,
      vz: -0.18 - rng() * 0.18,
      heading: PI,
      scale,
      bias: (rng() - 0.5) * 0.6,
      burstPhase: rng() * 100,
    })
  }

  let activeCount = 34
  mesh.count = activeCount
  const flowSample = new Float32Array(4)
  const dummy = new T.Object3D()

  function setCount(n) {
    activeCount = max(0, min(maxCount, floor(n)))
    mesh.count = activeCount
  }

  function update(t, dt) {
    const step = min(0.05, max(0.001, dt))
    for (let i = 0; i < activeCount; i++) {
      const f = fishes[i]
      flowLookup(t, f.x, f.z, flowSample)
      const fx = flowSample[0]
      const fz = flowSample[1]
      const fSpeed = hypot(fx, fz)

      // Creek trout steer naturally along/into the D2Q9 current:
      // half hold/cruise upstream-diagonal, others glide with eddies
      const upstreamSign = i % 3 === 0 ? 1.0 : -1.0
      const targetDirX = fSpeed > 0.04 ? (fx / fSpeed) * upstreamSign : sin(t * 0.4 + f.burstPhase)
      const targetDirZ = fSpeed > 0.04 ? (fz / fSpeed) * upstreamSign : upstreamSign

      // Gentle burst swimming + meander
      const burst = 0.24 + 0.14 * max(0, sin(t * 0.85 + f.burstPhase))
      let ax = targetDirX * burst + cos(t * 0.7 + f.burstPhase) * 0.09
      let az = targetDirZ * burst + sin(t * 0.6 + f.burstPhase) * 0.09

      // Rock / shallow bank avoidance via local bed gradient
      const eps = 0.14
      const dC = depthFn(f.x, f.z)
      const dX = depthFn(f.x + eps, f.z) - depthFn(f.x - eps, f.z)
      const dZ = depthFn(f.x, f.z + eps) - depthFn(f.x, f.z - eps)
      if (dC > -0.065) {
        const push = (dC + 0.065) * 9.5 + 0.6
        ax -= dX * push
        az -= dZ * push
      }

      // Soft schooling cohesion & separation with nearby fish (O(N) lightweight)
      let sepX = 0, sepZ = 0, aliX = 0, aliZ = 0, neigh = 0
      for (let j = 0; j < activeCount; j++) {
        if (i === j) continue
        const o = fishes[j]
        const dx = f.x - o.x
        const dz = f.z - o.z
        const d2 = dx * dx + dz * dz
        if (d2 < 0.045 && d2 > 1e-6) {
          const inv = 1.0 / sqrt(d2)
          sepX += dx * inv * (0.21 - sqrt(d2))
          sepZ += dz * inv * (0.21 - sqrt(d2))
        } else if (d2 < 0.36) {
          aliX += o.vx; aliZ += o.vz; neigh++
        }
      }
      ax += sepX * 1.4
      az += sepZ * 1.4
      if (neigh > 0) {
        ax += (aliX / neigh - f.vx) * 0.35
        az += (aliZ / neigh - f.vz) * 0.35
      }

      // Soft boundary walls keeping fish in the visible creek reach
      if (f.x < -1.45) ax += (-1.45 - f.x) * 2.2
      if (f.x > 1.45) ax -= (f.x - 1.45) * 2.2
      if (f.z < -4.5) az += (-4.5 - f.z) * 1.8
      if (f.z > 3.5) az -= (f.z - 3.5) * 1.8

      // Advect velocity + slight current drift
      f.vx = (f.vx + ax * step) * (1.0 - step * 1.65)
      f.vz = (f.vz + az * step) * (1.0 - step * 1.65)

      const spd = hypot(f.vx, f.vz)
      const maxSpd = 0.42
      if (spd > maxSpd) {
        f.vx = (f.vx / spd) * maxSpd
        f.vz = (f.vz / spd) * maxSpd
      }

      f.x += (f.vx + fx * 0.16) * step
      f.z += (f.vz + fz * 0.16) * step

      // Keep gracefully submerged beneath water surface and above pebbles
      const newBed = depthFn(f.x, f.z)
      const targetY = max(newBed + 0.032, min(-0.028, newBed * 0.46 + 0.01 * sin(t * 1.7 + f.burstPhase)))
      f.y += (targetY - f.y) * min(1, step * 5.0)

      // Smooth heading alignment
      const desiredHeading = atan2(f.vx, f.vz)
      let diff = desiredHeading - f.heading
      while (diff > PI) diff -= PI * 2
      while (diff < -PI) diff += PI * 2
      f.heading += diff * min(1, step * 6.5)

      dummy.position.set(f.x, f.y, f.z)
      dummy.rotation.set(0, f.heading, -diff * 0.22)
      dummy.scale.setScalar(f.scale)
      dummy.updateMatrix()
      mesh.setMatrixAt(i, dummy.matrix)
    }
    mesh.instanceMatrix.needsUpdate = true
  }

  return { mesh, update, setCount, getCount: () => activeCount }
}

// ---------------------------------------------------------------------------
// 3. Fireflies & Underwater Bioluminescent Spores
// ---------------------------------------------------------------------------
export function createBioluminescenceAndFireflies(scene, depthFn, sharedU) {
  const rng = makeRng(90210)
  const airCount = 300
  const waterCount = 240
  const total = airCount + waterCount

  const basePos = new Float32Array(total * 3)
  const seeds = new Float32Array(total * 4) // phase, speed, size, kind (0=firefly, 1=bio-spore)
  const colors = new Float32Array(total * 3)

  for (let i = 0; i < airCount; i++) {
    const x = (rng() - 0.5) * 8.6
    const z = rng() * 12.2 - 7.4
    const y = max(0.08, depthFn(x, z) + 0.16 + rng() * 1.65)
    basePos[i * 3] = x; basePos[i * 3 + 1] = y; basePos[i * 3 + 2] = z
    seeds[i * 4] = rng() * 60.0
    seeds[i * 4 + 1] = 0.55 + rng() * 1.15
    seeds[i * 4 + 2] = 0.022 + rng() * 0.032
    seeds[i * 4 + 3] = 0.0
    // Warm firefly chartreuse-gold palette
    const warm = rng()
    colors[i * 3] = 0.78 + warm * 0.22
    colors[i * 3 + 1] = 0.96 - warm * 0.14
    colors[i * 3 + 2] = 0.24 + warm * 0.18
  }

  for (let j = 0; j < waterCount; j++) {
    const i = airCount + j
    const x = (rng() - 0.5) * 3.0
    const z = rng() * 9.5 - 5.2
    const bed = depthFn(x, z)
    const y = min(0.015, bed + 0.02 + rng() * 0.05)
    basePos[i * 3] = x; basePos[i * 3 + 1] = y; basePos[i * 3 + 2] = z
    seeds[i * 4] = rng() * 80.0
    seeds[i * 4 + 1] = 0.7 + rng() * 1.4
    seeds[i * 4 + 2] = 0.015 + rng() * 0.024
    seeds[i * 4 + 3] = 1.0
    // Bioluminescent electric cyan / emerald glow
    const teal = rng()
    colors[i * 3] = 0.10 + teal * 0.18
    colors[i * 3 + 1] = 0.84 + teal * 0.16
    colors[i * 3 + 2] = 0.92 + teal * 0.08
  }

  const geo = new T.BufferGeometry()
  geo.setAttribute('position', new T.BufferAttribute(basePos, 3))
  geo.setAttribute('aSeed', new T.BufferAttribute(seeds, 4))
  geo.setAttribute('color', new T.BufferAttribute(colors, 3))

  const mat = new T.ShaderMaterial({
    uniforms: {
      uTime: sharedU.uTime,
      uNightFactor: sharedU.uNightFactor,
      uGlowIntensity: sharedU.uGlowIntensity,
      uViewportH: { value: 900 },
    },
    vertexShader: `
      attribute vec4 aSeed;
      attribute vec3 color;
      uniform float uTime, uNightFactor, uGlowIntensity, uViewportH;
      varying vec3 vColor;
      varying float vAlpha;
      void main() {
        vec3 p = position;
        float ph = aSeed.x;
        float sp = aSeed.y;
        float kind = aSeed.w;
        if (kind < 0.5) {
          // Organic meandering firefly flight
          p.x += sin(uTime * 0.42 * sp + ph) * 0.36 + cos(uTime * 0.91 + ph * 1.7) * 0.11;
          p.y += sin(uTime * 0.78 * sp + ph * 0.6) * 0.22;
          p.z += cos(uTime * 0.39 * sp + ph * 1.3) * 0.38;
        } else {
          // Gentle downstream bioluminescent eddy drift
          float drift = mod(p.z + uTime * 0.22 * sp + ph + 5.2, 9.5) - 5.2;
          p.z = drift;
          p.x += sin(uTime * 0.9 + ph + drift * 1.4) * 0.08;
          p.y += sin(uTime * 1.8 + ph) * 0.008;
        }
        // Asynchronous organic glow envelope
        float blink = pow(0.5 + 0.5 * sin(uTime * (kind < 0.5 ? 1.65 : 1.15) * sp + ph), kind < 0.5 ? 2.6 : 1.6);
        float duskBoost = mix(kind < 0.5 ? 0.04 : 0.06, 1.0, smoothstep(0.08, 0.72, uNightFactor));
        vAlpha = (0.18 + 0.82 * blink) * duskBoost * uGlowIntensity;
        vColor = color;
        vec4 mvPos = modelViewMatrix * vec4(p, 1.0);
        float px = aSeed.z * (0.75 + 0.55 * blink) * (uViewportH * 0.55) / max(0.35, -mvPos.z);
        gl_PointSize = clamp(px, 1.5, 28.0);
        gl_Position = projectionMatrix * mvPos;
      }
    `,
    fragmentShader: `
      varying vec3 vColor;
      varying float vAlpha;
      void main() {
        vec2 uv = gl_PointCoord * 2.0 - 1.0;
        float r2 = dot(uv, uv);
        if (r2 > 1.0) discard;
        // Bright pinpoint core + soft atmospheric bokeh halo
        float core = exp(-r2 * 10.5);
        float halo = exp(-r2 * 2.8) * 0.55;
        vec3 col = mix(vColor, vec3(1.0, 0.98, 0.90), core * 0.72) * (1.2 + core * 2.2);
        gl_FragColor = vec4(col, (core + halo) * vAlpha);
      }
    `,
    transparent: true,
    depthWrite: false,
    depthTest: true,
    blending: T.AdditiveBlending,
  })

  const points = new T.Points(geo, mat)
  points.frustumCulled = false
  points.renderOrder = 8
  scene.add(points)
  return { points, material: mat }
}

// ---------------------------------------------------------------------------
// 4. Procedural Day-to-Night Sky Dome (Starfield + Moon + Solar Aureole) & Sun Shafts
// ---------------------------------------------------------------------------
export function createSkyDomeAndSunShafts(stack, sharedU) {
  const skyMat = new T.ShaderMaterial({
    side: T.BackSide,
    depthWrite: false,
    uniforms: {
      uTime: sharedU.uTime,
      uZenith: sharedU.uSkyZenith,
      uHorizon: sharedU.uSkyHorizon,
      uLightDir: sharedU.uLightDir,
      uSunCol: sharedU.uSunScreenCol,
      uNightFactor: sharedU.uNightFactor,
    },
    vertexShader: `
      varying vec3 vDir;
      void main() {
        vDir = normalize(position);
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      varying vec3 vDir;
      uniform float uTime, uNightFactor;
      uniform vec3 uZenith, uHorizon, uLightDir, uSunCol;

      float hash3(vec3 p) {
        p = fract(p * vec3(443.897, 441.423, 437.195));
        p += dot(p, p.yzx + 19.19);
        return fract((p.x + p.y) * p.z);
      }
      void main() {
        vec3 d = normalize(vDir);
        float h = clamp(d.y, 0.0, 1.0);
        vec3 col = mix(uHorizon, uZenith, pow(h, 0.56));

        // Sun or Moon glow + crisp disc
        float mu = max(0.0, dot(d, normalize(uLightDir)));
        float aureole = pow(mu, 8.0) * 0.35 + pow(mu, 96.0) * 0.95;
        float disc = smoothstep(0.9991, 0.9996, mu);
        col += uSunCol * (aureole + disc * 3.5);

        // Starfield & faint Milky Way band appearing smoothly at twilight & night
        if (uNightFactor > 0.04 && d.y > 0.02) {
          vec3 grid = floor(d * 210.0);
          float rnd = hash3(grid);
          if (rnd > 0.992) {
            float twinkle = 0.65 + 0.35 * sin(uTime * (2.5 + fract(rnd * 91.0) * 4.0) + rnd * 628.0);
            float mag = pow((rnd - 0.992) / 0.008, 2.2);
            vec3 starTint = mix(vec3(0.75, 0.86, 1.0), vec3(1.0, 0.91, 0.78), fract(rnd * 37.0));
            col += starTint * mag * twinkle * smoothstep(0.02, 0.22, d.y) * smoothstep(0.15, 0.85, uNightFactor) * 2.1;
          }
          // Subtle galactic dust ribbon
          float mw = exp(-pow((d.x * 0.55 + d.y * 0.72 - d.z * 0.42) * 3.2, 2.0));
          col += vec3(0.04, 0.06, 0.11) * mw * smoothstep(0.25, 0.95, uNightFactor) * smoothstep(0.05, 0.35, d.y);
        }

        // Dark forest treeline silhouette along lower horizon
        float rim = smoothstep(-0.04, 0.10, d.y);
        col *= mix(0.32, 1.0, rim);
        gl_FragColor = vec4(col, 1.0);
      }
    `,
  })
  const skyDome = new T.Mesh(new T.SphereGeometry(88, 36, 20), skyMat)
  skyDome.renderOrder = -10
  skyDome.frustumCulled = false
  stack.add(skyDome)

  // Volumetric God-Ray / Sun-Shaft cones slanting through canopy pines
  const shaftGroup = new T.Group()
  const shaftMat = new T.ShaderMaterial({
    uniforms: {
      uColor: { value: new T.Color(1.0, 0.92, 0.72) },
      uOpacity: { value: 0.16 },
      uTime: sharedU.uTime,
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vNormalV;
      varying vec3 vViewPos;
      void main() {
        vUv = uv;
        vNormalV = normalize(normalMatrix * normal);
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vViewPos = -mv.xyz;
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      varying vec2 vUv;
      varying vec3 vNormalV;
      varying vec3 vViewPos;
      uniform vec3 uColor;
      uniform float uOpacity, uTime;
      void main() {
        float fres = pow(abs(dot(normalize(vNormalV), normalize(vViewPos))), 1.65);
        float vertical = smoothstep(0.0, 0.35, vUv.y) * smoothstep(1.0, 0.25, vUv.y);
        float dust = 0.78 + 0.22 * sin(vUv.y * 18.0 - uTime * 0.65 + vUv.x * 12.0);
        gl_FragColor = vec4(uColor, fres * vertical * dust * uOpacity);
      }
    `,
    transparent: true,
    depthWrite: false,
    side: T.DoubleSide,
    blending: T.AdditiveBlending,
  })

  const shaftSpecs = [
    [-1.4, 3.6, -2.8, 0.45, 1.9, 9.5],
    [0.8, 3.8, -1.2, 0.38, 1.7, 9.2],
    [-0.4, 3.5, 0.6, 0.50, 2.1, 8.8],
    [1.6, 3.9, -4.4, 0.55, 2.3, 10.5],
    [-2.2, 3.7, -0.5, 0.42, 1.8, 9.4],
  ]
  for (const [x, y, z, rTop, rBot, len] of shaftSpecs) {
    const cone = new T.Mesh(new T.CylinderGeometry(rTop, rBot, len, 18, 1, true), shaftMat)
    cone.position.set(x, y, z)
    shaftGroup.add(cone)
  }
  shaftGroup.renderOrder = 6
  stack.add(shaftGroup)

  return { skyDome, shaftGroup, shaftMat }
}

// ---------------------------------------------------------------------------
// 5. Continuous 24-Hour Day-to-Night Cycle Keyframe Evaluator
// ---------------------------------------------------------------------------
const DAY_KEYS = [
  // hour, sunColor, sunInt, skyTop, skyBot, skyInt, fogCol, fogDens, envInt, zenith, horizon, waterTint, dayTint, shadeTint, shaftOp, nightF
  { h: 0.0,  sunC: 0x8eb8ff, sunI: 0.95, skyT: 0x1a2c4f, skyB: 0x0b1520, skyI: 0.48, fog: 0x0b1424, fogD: 0.068, envI: 0.16, zen: 0x030714, hor: 0x0d1b33, wat: 0x071521, dayT: 0x6f92cc, shdT: 0x101c33, shOp: 0.04, night: 1.00 },
  { h: 4.8,  sunC: 0x9bbdff, sunI: 0.85, skyT: 0x203152, skyB: 0x121926, skyI: 0.52, fog: 0x151e31, fogD: 0.064, envI: 0.22, zen: 0x091229, hor: 0x2a2944, wat: 0x091822, dayT: 0x849cc7, shdT: 0x162038, shOp: 0.05, night: 0.88 },
  { h: 6.3,  sunC: 0xffa86a, sunI: 2.55, skyT: 0xffcfb0, skyB: 0x524c48, skyI: 1.25, fog: 0x967568, fogD: 0.058, envI: 0.56, zen: 0x2f4d82, hor: 0xf09c6d, wat: 0x182622, dayT: 0xffc699, shdT: 0x3b3447, shOp: 0.20, night: 0.22 },
  { h: 9.0,  sunC: 0xfff0d2, sunI: 3.15, skyT: 0xbfe4ff, skyB: 0x596b42, skyI: 1.58, fog: 0x718066, fogD: 0.050, envI: 0.68, zen: 0x255da0, hor: 0xa4c4b8, wat: 0x0c2118, dayT: 0xfff8e6, shdT: 0x2d3a46, shOp: 0.16, night: 0.00 },
  { h: 12.8, sunC: 0xfff6e5, sunI: 3.45, skyT: 0xcbeaff, skyB: 0x5e7045, skyI: 1.72, fog: 0x6b7c60, fogD: 0.047, envI: 0.72, zen: 0x1e589e, hor: 0x9ec0b5, wat: 0x0b1f16, dayT: 0xffffff, shdT: 0x2d3a45, shOp: 0.15, night: 0.00 },
  { h: 16.5, sunC: 0xffd296, sunI: 2.95, skyT: 0xffe0bc, skyB: 0x5d5740, skyI: 1.42, fog: 0x87765d, fogD: 0.052, envI: 0.60, zen: 0x2b5086, hor: 0xdca574, wat: 0x15221a, dayT: 0xffdfa8, shdT: 0x383440, shOp: 0.19, night: 0.04 },
  { h: 18.6, sunC: 0xff7b3c, sunI: 2.35, skyT: 0xd87b75, skyB: 0x3c2c34, skyI: 1.05, fog: 0x6e474e, fogD: 0.060, envI: 0.44, zen: 0x1e2854, hor: 0xe66845, wat: 0x1a1720, dayT: 0xff9e66, shdT: 0x31243f, shOp: 0.21, night: 0.36 },
  { h: 20.3, sunC: 0x6a8ee0, sunI: 1.05, skyT: 0x2b4175, skyB: 0x131b2b, skyI: 0.62, fog: 0x18233d, fogD: 0.065, envI: 0.24, zen: 0x091330, hor: 0x2e3b68, wat: 0x0b1929, dayT: 0x7b98d4, shdT: 0x141f3b, shOp: 0.06, night: 0.82 },
  { h: 22.0, sunC: 0x8eb8ff, sunI: 0.95, skyT: 0x1a2c4f, skyB: 0x0b1520, skyI: 0.48, fog: 0x0b1424, fogD: 0.068, envI: 0.16, zen: 0x030714, hor: 0x0d1b33, wat: 0x071521, dayT: 0x6f92cc, shdT: 0x101c33, shOp: 0.04, night: 1.00 },
  { h: 24.0, sunC: 0x8eb8ff, sunI: 0.95, skyT: 0x1a2c4f, skyB: 0x0b1520, skyI: 0.48, fog: 0x0b1424, fogD: 0.068, envI: 0.16, zen: 0x030714, hor: 0x0d1b33, wat: 0x071521, dayT: 0x6f92cc, shdT: 0x101c33, shOp: 0.04, night: 1.00 },
]

export function getPhaseLabel(hour) {
  const h = ((hour % 24) + 24) % 24
  if (h < 5.0 || h >= 21.2) return 'Moonlit Starfield'
  if (h < 7.5) return 'Dawn Golden Hour'
  if (h < 10.5) return 'Morning Canopy Mist'
  if (h < 15.5) return 'Midday Sun Shafts'
  if (h < 17.6) return 'Late Afternoon Amber'
  if (h < 19.4) return 'Sunset Amber'
  return 'Twilight Indigo'
}

export function createDayNightController(stack, sun, sky, skyRig, sharedU) {
  const cA = new T.Color(), cB = new T.Color()
  const lerpHex = (target, hexA, hexB, f) => {
    cA.setHex(hexA); cB.setHex(hexB)
    target.copy(cA).lerp(cB, f)
  }

  function applyHour(rawHour) {
    const h = ((rawHour % 24) + 24) % 24
    let idx = 0
    for (let i = 0; i < DAY_KEYS.length - 1; i++) {
      if (h >= DAY_KEYS[i].h && h <= DAY_KEYS[i + 1].h) { idx = i; break }
    }
    const A = DAY_KEYS[idx], B = DAY_KEYS[idx + 1]
    const span = max(1e-5, B.h - A.h)
    const u = (h - A.h) / span
    const f = u * u * (3 - 2 * u) // smoothstep

    lerpHex(sun.color, A.sunC, B.sunC, f)
    sun.intensity = A.sunI + (B.sunI - A.sunI) * f

    lerpHex(sky.color, A.skyT, B.skyT, f)
    lerpHex(sky.groundColor, A.skyB, B.skyB, f)
    sky.intensity = A.skyI + (B.skyI - A.skyI) * f

    if (stack.fog) {
      lerpHex(stack.fog.color, A.fog, B.fog, f)
      stack.fog.density = A.fogD + (B.fogD - A.fogD) * f
    }
    stack.environmentIntensity = A.envI + (B.envI - A.envI) * f
    stack.background = null // skyDome renders sky + starfield + moon directly

    lerpHex(sharedU.uSkyZenith.value, A.zen, B.zen, f)
    lerpHex(sharedU.uSkyHorizon.value, A.hor, B.hor, f)
    lerpHex(sharedU.uWaterTint.value, A.wat, B.wat, f)
    lerpHex(sharedU.uDayTint.value, A.dayT, B.dayT, f)
    lerpHex(sharedU.uShadeTint.value, A.shdT, B.shdT, f)
    sharedU.uLightColor.value.copy(sun.color)
    sharedU.uSunScreenCol.value.copy(sun.color)
    sharedU.uNightFactor.value = A.night + (B.night - A.night) * f

    // Celestial arc: sun travels East (-X) -> High South/Overhead -> West (+X) between 05:30 and 19:30;
    // Moon rises along an opposing high arc overnight so moonlight casts crisp silver rim lighting
    let dirX, dirY, dirZ
    if (h >= 5.5 && h <= 19.5) {
      const sunAngle = ((h - 5.5) / 14.0) * PI
      dirX = -cos(sunAngle) * 7.8
      dirY = max(1.3, sin(sunAngle) * 9.5)
      dirZ = -3.4 + sin(sunAngle) * 1.4
    } else {
      const nightProgress = h > 19.5 ? (h - 19.5) / 10.0 : (h + 4.5) / 10.0
      const moonAngle = nightProgress * PI
      dirX = -cos(moonAngle) * 6.4
      dirY = max(2.2, sin(moonAngle) * 8.4)
      dirZ = -4.2
    }
    sun.position.set(dirX, dirY, dirZ)
    sharedU.uLightDir.value.set(dirX, dirY, dirZ).normalize()

    // Align volumetric sun shafts with celestial angle
    const tiltZ = atan2(-dirX, dirY) * 0.42
    const tiltX = atan2(dirZ, dirY) * 0.25
    skyRig.shaftGroup.rotation.set(tiltX, 0, tiltZ)
    skyRig.shaftMat.uniforms.uColor.value.copy(sun.color)
    skyRig.shaftMat.uniforms.uOpacity.value = A.shOp + (B.shOp - A.shOp) * f
  }

  return { applyHour }
}

// ---------------------------------------------------------------------------
// 6. Fernwater 2.0 Upgraded D2Q9 Water Surface Shader (Reflective Night Caustics)
// ---------------------------------------------------------------------------
export function createWaterV2(waterUniforms) {
  const shared = `
    uniform sampler2D fieldA, fieldB, ripple;
    uniform float alpha, clock, amplitude;
    vec4 euler(vec2 world){
       vec2 uv = clamp(world / vec2(5.6, 11.2) + .5, .001, .999);
       vec4 sample1 = mix(texture2D(fieldA, uv), texture2D(fieldB, uv), alpha);
       return vec4((sample1.xy * 255. - 128.) * (1.2 / 127.), (sample1.z * 255. - 128.) / 127., sample1.w);
    }
    float bump(vec2 p){ return texture2D(ripple, p / 256.).x; }
    vec2 grains(vec2 p){ return texture2D(ripple, p / 256.).yz - .5; }
    mat2 rot = mat2(.871, .49, -.49, .871);
    float elevation(vec2 p, vec4 s){
      float v = length(s.xy), pulse = clock;
      float front = sin(17.*p.x + 26.*p.y - pulse*14. + s.z) * .00172;
      float crossWave = sin(24.*p.x - 32.*p.y + pulse*15. + s.x*4.) * .0011;
      float wrinkle = .011 * (bump(p*8. + vec2(0., -pulse*3.9)) - .5);
      float r = front + crossWave + wrinkle;
      return amplitude * (.036*s.z + .039*s.w*(.82 - bump(rot*p*17. - pulse*4.)) + r*(.21 + v*1.52) + .003*(bump(p*3. - pulse*.8) - .5));
    }
  `

  const geometry = new T.PlaneGeometry(6.1, 13.6, 200, 380)
  geometry.rotateX(-PI * 0.5)

  const mesh = new T.Mesh(
    geometry,
    new T.ShaderMaterial({
      uniforms: waterUniforms,
      side: T.DoubleSide,
      vertexShader:
        shared +
        `
        varying vec3 world;
        varying vec4 clip;
        varying vec4 flow;
        void main() {
          flow = euler(position.xz);
          world = position + vec3(0., elevation(position.xz, flow), 0.);
          clip = projectionMatrix * viewMatrix * vec4(world, 1.);
          gl_Position = clip;
        }
      `,
      fragmentShader:
        shared +
        moss +
        `
        varying vec3 world; varying vec4 clip; varying vec4 flow;
        uniform sampler2D bounced, bedImage, bedZ, skyMap;
        uniform vec2 planes, viewport;
        uniform float clarity, reflection, foam, glisten;
        uniform float uNightFactor, uGlowIntensity, uWindStrength;
        uniform vec3 uLightDir, uLightColor, uWaterTint, uSkyZenith, uSkyHorizon;

        float linearize(float depth){ return planes.x * planes.y / (planes.y - depth * (planes.y - planes.x)); }
        vec2 domain(vec2 p, vec2 v, float phase){
           vec2 a = rot * p;
           float small = bump(a * 31.);
           vec2 waves = grains(a * 19.) * .49 + grains(rot * a * 39.) * .19 + grains(p * 89.) * .081;
           float k = p.x * 39. + p.y * 14. + bump(p * 6.) * 6. + small;
           return waves + .054 * vec2(sin(k + phase), cos(k * 1.63));
        }
        vec2 rippleField(vec2 p, vec2 velocity){
           float time = clock * (1.42 + uWindStrength * 0.25) + 2.1 * bump(p * .54);
           float a = fract(time), b = fract(time + .5);
           vec2 vel = (velocity + vec2(.002, .051)) * .574;
           return mix(domain(p - vel * (a - .5), vel, clock), domain(p + vec2(1.37, 2.91) - vel * (b - .5), vel, clock), abs(a * 2. - 1.));
        }
        float cells(vec2 v){
           vec2 z = grains(v * .36 + clock * .48);
           vec2 a = grains(v + z * 1.56);
           vec2 b = grains(rot * v + z * .9 + clock * .175);
           return pow(1. - min(length(a + b * .75) * 1.3, 1.), 4.);
        }
        void main(){
           vec2 coord = world.xz;
           vec2 uv = clip.xy / clip.w * .5 + .5;
           vec4 s = euler(coord);
           vec3 eye = normalize(cameraPosition - world);
           float depth = linearize(texture2D(bedZ, uv).r) - clip.w;
           if (depth < -.0002) discard;

           float rough = clamp(.12 + length(s.xy) * .66 + s.w * .96 + abs(s.z) * .35 + uWindStrength * 0.08, .1, 1.38);
           vec2 delta = vec2(.021, 0);
           vec4 sx = euler(coord + delta), sz = euler(coord + delta.yx);
           float h = elevation(coord, s);
           vec2 slope = (vec2(elevation(coord + delta, sx), elevation(coord + delta.yx, sz)) - h) / .021;
           vec2 micro = rippleField(coord, s.xy);
           vec2 n = slope * .48 + micro * rough * amplitude * .75;
           vec3 N = normalize(vec3(-n.x, 1., -n.y));
           vec3 R = reflect(-eye, N);

           vec3 nCam = mat3(viewMatrix) * vec3(N.x, 0., N.z);
           vec2 distort = nCam.xy;
           float ndv = max(.0, dot(N, eye));
           float fres = .02037 + .97963 * pow(1. - ndv, 5.);
           float mdepth = clamp(depth, 0., .72);
           vec2 st = uv - distort * .133 * min(1., mdepth * 3.) / max(.41, clip.w * .6);
           st.y += .012 * mdepth * (1. - ndv);
           st = clamp(st, .001, .999);
           float z = linearize(texture2D(bedZ, st).r);
           if (z < clip.w) st = uv;

           vec3 br = texture2D(bedImage, st).rgb;
           float under = max(0., min(z - clip.w, .88));
           float caustic = cells(coord * 15. + micro * 2.66 + clock * vec2(.56, -1.79));
           float dayCausticGain = mix(1.0, 0.25, uNightFactor);
           br *= .86 + gobo(world) * (.28 + 1.35 * caustic) * glisten * dayCausticGain;

           // Bioluminescent reflective water caustics intensifying at dusk & night!
           float bioMask = smoothstep(0.05, 0.78, uNightFactor) * uGlowIntensity;
           if (bioMask > 0.01) {
             float nightCaustic = cells(coord * 11.5 - micro * 1.9 + clock * vec2(-0.35, -1.12));
             float eddy = smoothstep(0.08, 0.72, length(s.xy) + s.w * 0.8);
             vec3 bioCol = mix(vec3(0.05, 0.72, 0.85), vec3(0.18, 0.98, 0.65), bump(coord * 2.4 + clock * 0.15));
             br += bioCol * (nightCaustic * 0.62 + eddy * 0.22) * bioMask * smoothstep(0.005, 0.24, under);
           }

           vec3 trans = exp(-vec3(2.25, .96, .74) * under * clarity);
           br = mix(uWaterTint, br, trans);

           vec2 ruv = vec2(uv.x, 1. - uv.y) + vec2(distort.x, -distort.y) * (.17 + .13 * rough);
           float safe = smoothstep(0., .1, min(min(ruv.x, ruv.y), min(1. - ruv.x, 1. - ruv.y)));
           vec3 mirror = texture2D(bounced, clamp(ruv, .002, .998)).rgb;
           vec2 sphere = vec2(atan(R.z, R.x) * .159154943 + .5, asin(clamp(R.y, -1., 1.)) * .318309886 + .5);
           vec3 hdr = texture2D(skyMap, sphere).rgb * mix(0.68, 0.16, uNightFactor);
           vec3 procSky = mix(uSkyHorizon, uSkyZenith, pow(clamp(R.y, 0.0, 1.0), 0.55));
           vec3 skyEnv = mix(hdr, procSky, 0.45 + 0.42 * uNightFactor);
           vec3 reflectance = mix(skyEnv, mirror, safe * .74);

           vec3 col = mix(br, reflectance * reflection, min(.99, fres + .022));

           // Dynamic Sun / Moon specular glints on moving wavelets
           vec3 L = normalize(uLightDir);
           float specPow = mix(240.0, 140.0, uNightFactor);
           float sparkle = pow(max(0., dot(R, L)), specPow) * mix(gobo(world), 0.72, uNightFactor);
           col += uLightColor * sparkle * glisten * mix(2.6, 1.45, uNightFactor);

           // Aerated whitewater foam trains along rock wakes
           float zone = smoothstep(.22, .86, s.w + .53 * abs(s.z) + .49 * length(s.xy));
           float clock2 = clock * 1.83;
           vec2 drift = s.xy * .49;
           float phase = fract(clock2);
           vec2 a = coord - drift * (phase - .5), b = coord - drift * (fract(phase + .5) - .5) + .62;
           float white = mix(bump(a * 63.), bump(b * 63.), abs(phase * 2. - 1.));
           float froth = zone * (.24 + .76 * smoothstep(.28, .76, bump(coord * 23. + micro * .96 - vec2(.3, clock * 11.))));
           froth *= .6 + 1.1 * smoothstep(.22, .93, white);
           froth *= smoothstep(.001, .062, under);
           vec3 foamTint = mix(vec3(.56, .68, .72), vec3(.22, .48, .58), uNightFactor) * (.35 + gobo(world) * .68);
           col = mix(col, foamTint, min(.96, foam * (froth * froth + .015 * zone)));

           gl_FragColor = vec4(col, 1.);
        }
      `,
    })
  )
  mesh.frustumCulled = false
  return mesh
}

// Utility to sample the D2Q9 flow.bin Uint8Array on CPU for fish steering
export function makeFlowSampler(sim, frameCount = 481) {
  const stride = 112 * 224 * 4
  return function lookup(t, x, z, out) {
    const tx = x * 20 + 55.5
    const tz = z * 20 + 111.5
    if (tx < 1 || tx > 110 || tz < 1 || tz > 222) {
      out[0] = 0; out[1] = 0.25; out[2] = 0; out[3] = 0
      return
    }
    const i = floor(tx), j = floor(tz), a = tx - i, b = tz - j
    const loopT = ((t * 4) % (frameCount - 2) + (frameCount - 2)) % (frameCount - 2)
    const k = floor(loopT), frac = loopT - k
    const d = k * stride + (i + 112 * j) * 4
    for (let c = 0; c < 4; c++) {
      const u = d + c, p = u + stride
      const ca = (1 - b) * ((1 - a) * sim[u] + a * sim[u + 4]) + b * ((1 - a) * sim[u + 448] + a * sim[u + 452])
      const cb = (1 - b) * ((1 - a) * sim[p] + a * sim[p + 4]) + b * ((1 - a) * sim[p + 448] + a * sim[p + 452])
      out[c] = ca + (cb - ca) * frac
    }
    out[0] = (out[0] - 128) * 1.2 / 127
    out[1] = (out[1] - 128) * 1.2 / 127
    out[2] = (out[2] - 128) / 127
    out[3] /= 255
  }
}
