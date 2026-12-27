// Famous 3D Motorsport Circuit Splines & Environment Builders
// Circuits:
//   1. Daytona International Speedway (31-deg banked NASCAR tri-oval)
//   2. Autodromo Nazionale Monza (Temple of Speed chicanes, Lesmos, Ascari, Parabolica)
//   3. Circuit de Spa-Francorchamps (La Source, Eau Rouge / Raidillon climb, Kemmel, Blanchimont)
import * as T from 'three'

const { sin, cos, PI, min, max, abs, sqrt, hypot } = Math

function makeRng(seed = 4242) {
  let s = seed >>> 0
  return () => ((s = (Math.imul(s, 1664525) + 1013904223) >>> 0) / 4294967296)
}

function makeAsphaltTexture(kerbPalette = ['#d92323', '#f2f2ee']) {
  const c = document.createElement('canvas')
  c.width = 512; c.height = 512
  const g = c.getContext('2d')
  g.fillStyle = '#25282e'
  g.fillRect(0, 0, 512, 512)
  const rng = makeRng(8881)
  // Coarse aggregate tarmac grain
  for (let i = 0; i < 14000; i++) {
    const x = rng() * 512, y = rng() * 512
    const v = 26 + Math.floor(rng() * 32)
    g.fillStyle = `rgb(${v},${v + 1},${v + 4})`
    g.fillRect(x, y, 2, 2)
  }
  // Darker rubbered-in racing grooves
  for (const gx of [176, 336]) {
    const grd = g.createLinearGradient(gx - 55, 0, gx + 55, 0)
    grd.addColorStop(0, 'rgba(10,12,14,0)')
    grd.addColorStop(0.5, 'rgba(8,10,12,0.42)')
    grd.addColorStop(1, 'rgba(10,12,14,0)')
    g.fillStyle = grd
    g.fillRect(gx - 55, 0, 110, 512)
  }
  // White track edge boundary lines
  g.fillStyle = 'rgba(242,244,246,0.9)'
  g.fillRect(26, 0, 8, 512)
  g.fillRect(478, 0, 8, 512)
  // Subtle center reference dashes
  g.fillStyle = 'rgba(220,224,230,0.14)'
  for (let y = 0; y < 512; y += 64) g.fillRect(254, y, 4, 24)

  // Painted apex kerb strip textures on outer 24px edges
  const stripH = 64
  for (let y = 0; y < 512; y += stripH) {
    const col = kerbPalette[(y / stripH) % kerbPalette.length]
    g.fillStyle = col
    g.fillRect(0, y, 24, stripH)
    g.fillRect(488, y, 24, stripH)
  }

  const tex = new T.CanvasTexture(c)
  tex.colorSpace = T.SRGBColorSpace
  tex.wrapS = tex.wrapT = T.RepeatWrapping
  tex.anisotropy = 8
  return tex
}

function makeStartFinishTexture() {
  const c = document.createElement('canvas')
  c.width = 512; c.height = 128
  const g = c.getContext('2d')
  const sq = 32
  for (let y = 0; y < 128; y += sq) {
    for (let x = 0; x < 512; x += sq) {
      g.fillStyle = ((x / sq + y / sq) % 2 === 0) ? '#f3f5f8' : '#111317'
      g.fillRect(x, y, sq, sq)
    }
  }
  const tex = new T.CanvasTexture(c)
  tex.colorSpace = T.SRGBColorSpace
  tex.anisotropy = 8
  return tex
}

function makeBannerTexture(text, bg = '#0f1b2e', accent = '#e63946') {
  const c = document.createElement('canvas')
  c.width = 1024; c.height = 192
  const g = c.getContext('2d')
  g.fillStyle = bg; g.fillRect(0, 0, 1024, 192)
  g.fillStyle = accent; g.fillRect(0, 0, 1024, 16); g.fillRect(0, 176, 1024, 16)
  g.fillStyle = '#f6f8fa'
  g.font = '900 78px "Helvetica Neue", Arial, sans-serif'
  g.textAlign = 'center'; g.textBaseline = 'middle'
  g.fillText(text, 512, 98)
  const tex = new T.CanvasTexture(c)
  tex.colorSpace = T.SRGBColorSpace
  tex.anisotropy = 8
  return tex
}

// ---------------------------------------------------------------------------
// Circuit Definitions: control points [x, y, z, bankDeg]
// ---------------------------------------------------------------------------
export const CIRCUIT_DEFS = {
  daytona: {
    id: 'daytona',
    name: 'Daytona International Speedway',
    shortName: 'DAYTONA 500',
    country: 'USA • FL',
    lengthLabel: '2.50 MI TRI-OVAL',
    width: 22.0,
    kerbs: ['#f5c518', '#154284'],
    groundColor: 0x244225,
    bannerText: 'DAYTONA INTERNATIONAL SPEEDWAY',
    bannerColor: '#0e2240',
    bannerAccent: '#e8b923',
    baseSpeedMps: 91.0, // ~203 MPH on straights
    points: [
      // Tri-oval start/finish kink (18 deg banking)
      [0, 0.5, 168, 16],
      [115, 0.4, 152, 18],
      [215, 0.2, 130, 14],
      // Turn 1-2 sweeping 31-deg high banking
      [310, 2.0, 92, 26],
      [355, 3.2, 16, 31],
      [350, 3.2, -68, 31],
      [295, 2.0, -135, 27],
      // Superstretch back straight
      [175, 0.2, -162, 6],
      [0, 0.2, -164, 4],
      [-175, 0.2, -162, 6],
      // Turn 3-4 sweeping 31-deg high banking
      [-295, 2.0, -135, 27],
      [-350, 3.2, -68, 31],
      [-355, 3.2, 16, 31],
      [-310, 2.0, 92, 26],
      // Entry back to Tri-Oval frontstretch
      [-215, 0.2, 130, 14],
      [-115, 0.4, 152, 18],
    ],
    apexCameras: [0.02, 0.22, 0.36, 0.62, 0.78, 0.92],
  },
  monza: {
    id: 'monza',
    name: 'Autodromo Nazionale Monza',
    shortName: 'MONZA GP',
    country: 'ITALY',
    lengthLabel: '5.79 KM • TEMPLE OF SPEED',
    width: 15.5,
    kerbs: ['#ce2b37', '#f4f4f0', '#009246'],
    groundColor: 0x263f22,
    bannerText: 'AUTODROMO NAZIONALE MONZA',
    bannerColor: '#12261a',
    bannerAccent: '#ce2b37',
    baseSpeedMps: 89.0,
    points: [
      // Main Rettifilo Straight
      [-20, 0, 220, 0],
      [120, 0, 220, 0],
      [250, 0, 220, 0],
      // Variante del Rettifilo (Chicane 1)
      [295, 0, 205, 0],
      [285, 0, 178, 0],
      [325, 0, 154, 2],
      // Curva Grande (Sweeping high-speed right)
      [372, 0.6, 86, 5],
      [366, 1.0, -8, 5],
      [318, 0.8, -82, 3],
      // Variante della Roggia (Chicane 2)
      [268, 0.6, -122, 0],
      [234, 0.6, -110, 0],
      [200, 0.8, -148, 2],
      // Lesmo 1 & Lesmo 2
      [146, 1.4, -206, 5],
      [62, 1.6, -218, 4],
      [4, 1.2, -172, 5],
      [-40, 0.8, -198, 4],
      // Serraglio Straight into Variante Ascari
      [-148, 0.4, -182, 0],
      [-236, 0.2, -146, 2],
      [-264, 0.2, -108, -2],
      [-318, 0.4, -96, 3],
      // Back Straight to Curva Alboreto (Parabolica)
      [-345, 0.2, 24, 0],
      [-340, 0.2, 148, 4],
      [-295, 0.5, 214, 7],
      [-185, 0.2, 222, 2],
    ],
    apexCameras: [0.12, 0.28, 0.46, 0.64, 0.80, 0.94],
  },
  spa: {
    id: 'spa',
    name: 'Circuit de Spa-Francorchamps',
    shortName: 'SPA-FRANCORCHAMPS',
    country: 'BELGIUM',
    lengthLabel: '7.00 KM • ARDENNES',
    width: 15.0,
    kerbs: ['#d61f26', '#f2c716'],
    groundColor: 0x1d3422,
    bannerText: 'SPA-FRANCORCHAMPS • EAU ROUGE',
    bannerColor: '#1b1d24',
    bannerAccent: '#e6b817',
    baseSpeedMps: 88.0,
    points: [
      // Start/Finish into La Source Hairpin
      [-45, 6.0, 235, 0],
      [85, 4.5, 245, 0],
      [148, 3.0, 232, 2],
      [168, 2.2, 198, 3],
      [136, 1.2, 174, 2],
      // Downhill plunge into Eau Rouge valley (y = -4m)
      [118, -3.5, 108, -3],
      // Iconic Eau Rouge -> Raidillon dramatic +34m elevation climb!
      [152, 4.5, 46, 6],
      [134, 18.0, -14, -5],
      [166, 29.5, -78, 3],
      // Kemmel Straight (High plateau)
      [196, 31.0, -185, 0],
      // Les Combes & Malmedy
      [144, 28.0, -252, 4],
      [88, 25.0, -228, -3],
      [42, 22.5, -264, 3],
      // Rivage hairpin & downhill to Pouhon
      [-28, 17.5, -242, 4],
      [-14, 14.0, -178, 3],
      [-105, 9.0, -158, 5],
      // Pouhon Double-Left high-speed sweeper
      [-225, 5.5, -135, 7],
      [-282, 4.0, -68, 6],
      // Campus / Stavelot
      [-240, 3.5, 16, 4],
      [-288, 5.0, 96, 5],
      // Ultra-fast Blanchimont kink
      [-236, 7.5, 186, 4],
      // Bus Stop Chicane back to Start/Finish
      [-164, 7.2, 226, 0],
      [-136, 6.8, 206, 0],
      [-112, 6.4, 236, 0],
    ],
    apexCameras: [0.16, 0.30, 0.45, 0.63, 0.80, 0.93],
  },
}

/**
 * Build a complete 3D circuit mesh, spline sampler, banking frames, barriers, scenery & minimap.
 */
export function buildCircuit(circuitId, scene) {
  const def = CIRCUIT_DEFS[circuitId] || CIRCUIT_DEFS.daytona
  const group = new T.Group()
  group.name = `Circuit_${def.id}`

  const ctrlPos = def.points.map(p => new T.Vector3(p[0], p[1], p[2]))
  const curve = new T.CatmullRomCurve3(ctrlPos, true, 'centripetal', 0.45)

  // Dense uniform arc-length LUT (640 samples)
  const N = 640
  const lut = []
  const totalLen = curve.getLength()
  const ctrlBank = def.points.map(p => (p[3] * PI) / 180)
  const nCtrl = ctrlBank.length

  const sampleBank = u => {
    const f = ((u % 1) + 1) % 1 * nCtrl
    const i0 = Math.floor(f) % nCtrl
    const i1 = (i0 + 1) % nCtrl
    const t = f - Math.floor(f)
    const s = t * t * (3 - 2 * t)
    return ctrlBank[i0] + (ctrlBank[i1] - ctrlBank[i0]) * s
  }

  for (let i = 0; i < N; i++) {
    const u = i / N
    const pos = curve.getPointAt(u)
    const tangent = curve.getTangentAt(u).normalize()
    const worldUp = new T.Vector3(0, 1, 0)
    const flatRight = new T.Vector3().crossVectors(tangent, worldUp).normalize()
    const bankRad = sampleBank(u)
    // Rotate frame around tangent by banking angle (inner side lower, outer side raised)
    const right = flatRight.clone().applyAxisAngle(tangent, -bankRad).normalize()
    const up = new T.Vector3().crossVectors(right, tangent).normalize()
    lut.push({ u, pos, tangent, right, up, bankRad, curvature: 0, speedLimit: def.baseSpeedMps })
  }

  // Compute curvature and realistic physics corner speed limit for every sample
  for (let i = 0; i < N; i++) {
    const prev = lut[(i - 4 + N) % N]
    const next = lut[(i + 4) % N]
    const ds = (8 / N) * totalLen
    const dTan = next.tangent.clone().sub(prev.tangent)
    dTan.y *= 0.25 // emphasize horizontal cornering curvature
    const kappa = dTan.length() / max(1e-3, ds)
    lut[i].curvature = kappa
    // High banking (e.g. Daytona 31 deg) drastically increases cornering grip!
    const bankBoost = 1.0 + abs(sin(lut[i].bankRad)) * 2.25
    const lateralGrip = 26.5 * bankBoost // m/s^2 effective aero + tire + bank grip
    const cornerMax = sqrt(lateralGrip / max(0.0004, kappa))
    lut[i].speedLimit = min(def.baseSpeedMps, max(24.0, cornerMax))
  }
  // Smooth speed profile backward (braking anticipation zones)
  for (let pass = 0; pass < 4; pass++) {
    for (let i = N - 1; i >= 0; i--) {
      const next = lut[(i + 1) % N]
      const ds = totalLen / N
      const maxBrakeDecel = 31.0 // m/s^2 racing braking
      const reachable = sqrt(next.speedLimit * next.speedLimit + 2 * maxBrakeDecel * ds)
      if (lut[i].speedLimit > reachable) lut[i].speedLimit = reachable
    }
  }

  function sampleTrack(sDist, lateral = 0) {
    const sMod = ((sDist % totalLen) + totalLen) % totalLen
    const f = (sMod / totalLen) * N
    const i0 = Math.floor(f) % N
    const i1 = (i0 + 1) % N
    const a = f - Math.floor(f)
    const A = lut[i0], B = lut[i1]
    const pos = A.pos.clone().lerp(B.pos, a)
    const tangent = A.tangent.clone().lerp(B.tangent, a).normalize()
    const right = A.right.clone().lerp(B.right, a).normalize()
    const up = A.up.clone().lerp(B.up, a).normalize()
    pos.addScaledVector(right, lateral)
    return {
      u: sMod / totalLen,
      pos,
      tangent,
      right,
      up,
      bankRad: A.bankRad + (B.bankRad - A.bankRad) * a,
      curvature: A.curvature + (B.curvature - A.curvature) * a,
      speedLimit: A.speedLimit + (B.speedLimit - A.speedLimit) * a,
    }
  }

  // 1) Build lofted Road Ribbon + Apron/Runoff + SAFER/Armco Barriers
  const halfW = def.width * 0.5
  const roadPos = [], roadUV = [], roadIdx = []
  const wallPos = [], wallIdx = []
  const railPos = [], railIdx = []
  const apronPos = [], apronIdx = []

  for (let i = 0; i <= N; i++) {
    const s = lut[i % N]
    const vCoord = (i / N) * (totalLen / 14.0)
    const pL = s.pos.clone().addScaledVector(s.right, -halfW)
    const pR = s.pos.clone().addScaledVector(s.right, halfW)
    roadPos.push(pL.x, pL.y, pL.z, pR.x, pR.y, pR.z)
    roadUV.push(0, vCoord, 1, vCoord)

    // Runoff / grassy shoulder apron
    const aL = s.pos.clone().addScaledVector(s.right, -(halfW + 9.5)).addScaledVector(s.up, -0.35)
    const aR = s.pos.clone().addScaledVector(s.right, halfW + 9.5).addScaledVector(s.up, -0.35)
    apronPos.push(aL.x, aL.y, aL.z, pL.x, pL.y - 0.05, pL.z, pR.x, pR.y - 0.05, pR.z, aR.x, aR.y, aR.z)

    // Outer & inner safety barrier walls
    for (const side of [-1, 1]) {
      const dist = side * (halfW + (def.id === 'daytona' ? 2.4 : 5.5))
      const baseP = s.pos.clone().addScaledVector(s.right, dist).addScaledVector(s.up, -0.15)
      const topP = baseP.clone().addScaledVector(s.up, def.id === 'daytona' ? 1.85 : 1.25)
      const arr = side === 1 ? wallPos : railPos
      arr.push(baseP.x, baseP.y, baseP.z, topP.x, topP.y, topP.z)
    }

    if (i < N) {
      const k = i * 2
      roadIdx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2)
      wallIdx.push(k, k + 2, k + 1, k + 1, k + 2, k + 3)
      railIdx.push(k, k + 1, k + 2, k + 1, k + 3, k + 2)
      const ak = i * 4
      apronIdx.push(ak, ak + 1, ak + 4, ak + 1, ak + 5, ak + 4)
      apronIdx.push(ak + 2, ak + 3, ak + 6, ak + 3, ak + 7, ak + 6)
    }
  }

  const roadGeo = new T.BufferGeometry()
  roadGeo.setAttribute('position', new T.Float32BufferAttribute(roadPos, 3))
  roadGeo.setAttribute('uv', new T.Float32BufferAttribute(roadUV, 2))
  roadGeo.setIndex(roadIdx)
  roadGeo.computeVertexNormals()
  const roadMat = new T.MeshStandardMaterial({
    map: makeAsphaltTexture(def.kerbs),
    roughness: 0.72,
    metalness: 0.08,
    side: T.DoubleSide,
  })
  const roadMesh = new T.Mesh(roadGeo, roadMat)
  roadMesh.receiveShadow = true
  group.add(roadMesh)

  const apronGeo = new T.BufferGeometry()
  apronGeo.setAttribute('position', new T.Float32BufferAttribute(apronPos, 3))
  apronGeo.setIndex(apronIdx)
  apronGeo.computeVertexNormals()
  const apronMesh = new T.Mesh(
    apronGeo,
    new T.MeshStandardMaterial({ color: def.id === 'daytona' ? 0x3a3e46 : 0x5c5344, roughness: 0.92, side: T.DoubleSide })
  )
  group.add(apronMesh)

  const wallMat = new T.MeshStandardMaterial({ color: def.id === 'daytona' ? 0xe5e7eb : 0xb9c0c8, roughness: 0.45, metalness: 0.35, side: T.DoubleSide })
  for (const [wp, wi] of [[wallPos, wallIdx], [railPos, railIdx]]) {
    const wg = new T.BufferGeometry()
    wg.setAttribute('position', new T.Float32BufferAttribute(wp, 3))
    wg.setIndex(wi)
    wg.computeVertexNormals()
    group.add(new T.Mesh(wg, wallMat))
  }

  // 2) Rolling Terrain / Ground Plane (conforms softly below track elevation)
  const groundGeo = new T.PlaneGeometry(1800, 1800, 64, 64)
  groundGeo.rotateX(-PI / 2)
  const gp = groundGeo.attributes.position
  for (let i = 0; i < gp.count; i++) {
    const gx = gp.getX(i), gz = gp.getZ(i)
    let h = -2.2
    if (def.id === 'spa') {
      // Ardennes hillside topography matching Eau Rouge / Kemmel high plateau
      const hill = Math.exp(-((gx - 170) ** 2 + (gz + 160) ** 2) / 55000) * 28.0
      const ridge = sin(gx * 0.008) * cos(gz * 0.008) * 6.0
      h = -6.5 + hill + ridge
    } else if (def.id === 'monza') {
      h = -1.6 + sin(gx * 0.012 + gz * 0.01) * 1.1
    }
    gp.setY(i, h)
  }
  groundGeo.computeVertexNormals()
  const ground = new T.Mesh(groundGeo, new T.MeshStandardMaterial({ color: def.groundColor, roughness: 0.96 }))
  ground.receiveShadow = true
  group.add(ground)

  // Daytona Lake Lloyd infield water feature
  if (def.id === 'daytona') {
    const lake = new T.Mesh(
      new T.CircleGeometry(82, 48),
      new T.MeshStandardMaterial({ color: 0x164766, roughness: 0.14, metalness: 0.65 })
    )
    lake.rotation.x = -PI / 2
    lake.position.set(18, -1.65, -24)
    group.add(lake)
  }

  // 3) Checkered Start/Finish Strip + Overhead Broadcast Gantry
  const sf = sampleTrack(0, 0)
  const sfMat = new T.MeshStandardMaterial({ map: makeStartFinishTexture(), roughness: 0.6, side: T.DoubleSide })
  const sfPlane = new T.Mesh(new T.PlaneGeometry(def.width - 1.2, 4.2), sfMat)
  const basis = new T.Matrix4().makeBasis(sf.right, sf.up, sf.tangent)
  sfPlane.quaternion.setFromRotationMatrix(basis)
  sfPlane.rotateX(-PI / 2)
  sfPlane.position.copy(sf.pos).addScaledVector(sf.up, 0.06)
  group.add(sfPlane)

  const gantry = new T.Group()
  gantry.position.copy(sf.pos)
  gantry.quaternion.setFromRotationMatrix(basis)
  const pillarMat = new T.MeshStandardMaterial({ color: 0x222730, metalness: 0.65, roughness: 0.38 })
  for (const s of [-1, 1]) {
    const p = new T.Mesh(new T.BoxGeometry(1.4, 11.5, 1.4), pillarMat)
    p.position.set(s * (halfW + 3.2), 5.6, 0)
    gantry.add(p)
  }
  const board = new T.Mesh(
    new T.BoxGeometry(def.width + 7.2, 3.1, 1.3),
    new T.MeshStandardMaterial({ map: makeBannerTexture(def.bannerText, def.bannerColor, def.bannerAccent), roughness: 0.42 })
  )
  board.position.set(0, 10.6, 0)
  gantry.add(board)
  // Start light pods (5 red/green broadcast LEDs)
  for (let i = -2; i <= 2; i++) {
    const pod = new T.Mesh(new T.BoxGeometry(0.9, 0.55, 0.35), new T.MeshBasicMaterial({ color: 0x24ff78 }))
    pod.position.set(i * 1.6, 8.6, 0.72)
    gantry.add(pod)
  }
  group.add(gantry)

  // 4) Stadium Grandstands & Floodlight Towers along main straight / tri-oval
  const standMat = new T.MeshStandardMaterial({ color: 0x3b424d, roughness: 0.65, metalness: 0.25 })
  const crowdColors = [0xd9383a, 0x2563eb, 0xf59e0b, 0x10b981, 0xe5e7eb, 0x8b5cf6]
  const standSamples = def.id === 'daytona' ? [0.95, 0.98, 0.02, 0.05, 0.08, 0.24, 0.74] : [0.97, 0.01, 0.05, 0.48]
  for (const u of standSamples) {
    const pt = sampleTrack(u * totalLen, -(halfW + 24))
    const st = new T.Group()
    st.position.copy(pt.pos)
    st.quaternion.setFromRotationMatrix(new T.Matrix4().makeBasis(pt.right, new T.Vector3(0, 1, 0), pt.tangent))
    for (let tier = 0; tier < 5; tier++) {
      const deck = new T.Mesh(new T.BoxGeometry(3.2, 1.1, 42), standMat)
      deck.position.set(-tier * 2.8, 1.6 + tier * 2.0, 0)
      st.add(deck)
      const crowd = new T.Mesh(
        new T.BoxGeometry(1.6, 0.75, 39),
        new T.MeshStandardMaterial({ color: crowdColors[(tier + Math.floor(u * 20)) % crowdColors.length], roughness: 0.85 })
      )
      crowd.position.set(-tier * 2.8 + 0.5, 2.4 + tier * 2.0, 0)
      st.add(crowd)
    }
    const roof = new T.Mesh(new T.BoxGeometry(15, 0.6, 44), new T.MeshStandardMaterial({ color: 0xdbe2ea, metalness: 0.5, roughness: 0.4 }))
    roof.position.set(-6.5, 13.8, 0)
    st.add(roof)
    group.add(st)
  }

  // Stadium floodlight towers around perimeter
  const poleMat = new T.MeshStandardMaterial({ color: 0x5c6470, metalness: 0.7, roughness: 0.35 })
  const lampGlow = new T.MeshBasicMaterial({ color: 0xfff4dc })
  for (let i = 0; i < 16; i++) {
    const pt = sampleTrack((i / 16) * totalLen, (i % 2 === 0 ? 1 : -1) * (halfW + 17))
    const pole = new T.Mesh(new T.CylinderGeometry(0.32, 0.55, 24, 8), poleMat)
    pole.position.set(pt.pos.x, pt.pos.y + 11.5, pt.pos.z)
    const head = new T.Mesh(new T.BoxGeometry(4.6, 1.6, 1.2), lampGlow)
    head.position.set(pt.pos.x, pt.pos.y + 23.6, pt.pos.z)
    head.lookAt(pt.pos.x, pt.pos.y, pt.pos.z)
    group.add(pole, head)
  }

  // 5) Instanced Cypress / Ardennes Pine Trees (Monza Royal Park & Spa Forests, plus Daytona palm perimeter)
  const rng = makeRng(def.id.charCodeAt(0) * 997)
  const treeCount = def.id === 'daytona' ? 140 : 420
  const trunkGeo = new T.CylinderGeometry(0.35, 0.55, 5.0, 6)
  const crownGeo = new T.ConeGeometry(3.8, 12.5, 7)
  const trunks = new T.InstancedMesh(trunkGeo, new T.MeshStandardMaterial({ color: 0x453224, roughness: 0.95 }), treeCount)
  const crowns = new T.InstancedMesh(crownGeo, new T.MeshStandardMaterial({ color: def.id === 'spa' ? 0x163822 : 0x224a24, roughness: 0.9 }), treeCount)
  const M = new T.Matrix4()
  let placed = 0
  for (let attempt = 0; attempt < treeCount * 6 && placed < treeCount; attempt++) {
    const u = rng()
    const side = rng() > 0.5 ? 1 : -1
    const offset = side * (halfW + 18 + rng() * 140)
    const pt = sampleTrack(u * totalLen, offset)
    // Verify it does not intrude on another section of track
    let clear = true
    for (let k = 0; k < N; k += 16) {
      if (pt.pos.distanceToSquared(lut[k].pos) < (halfW + 13) ** 2) { clear = false; break }
    }
    if (!clear) continue
    const sc = 0.75 + rng() * 1.15
    M.makeScale(sc, sc, sc).setPosition(pt.pos.x, pt.pos.y + 2.2 * sc, pt.pos.z)
    trunks.setMatrixAt(placed, M)
    M.makeScale(sc, sc * (0.9 + rng() * 0.4), sc).setPosition(pt.pos.x, pt.pos.y + 9.2 * sc, pt.pos.z)
    crowns.setMatrixAt(placed, M)
    crowns.setColorAt(placed, new T.Color().setHSL(0.33 + (rng() - 0.5) * 0.06, 0.45, 0.16 + rng() * 0.1))
    placed++
  }
  trunks.count = crowns.count = placed
  group.add(trunks, crowns)

  scene.add(group)

  // Normalized 2D minimap points (x, z in 0..1)
  let minX = Infinity, maxX = -Infinity, minZ = Infinity, maxZ = -Infinity
  for (const s of lut) {
    if (s.pos.x < minX) minX = s.pos.x
    if (s.pos.x > maxX) maxX = s.pos.x
    if (s.pos.z < minZ) minZ = s.pos.z
    if (s.pos.z > maxZ) maxZ = s.pos.z
  }
  const span = max(maxX - minX, maxZ - minZ) * 1.12
  const cx = (minX + maxX) * 0.5
  const cz = (minZ + maxZ) * 0.5
  const mapProject = (x, z) => ({
    mx: 0.5 + (x - cx) / span,
    my: 0.5 + (z - cz) / span,
  })
  const minimapPath = lut.filter((_, i) => i % 2 === 0).map(s => mapProject(s.pos.x, s.pos.z))

  return {
    def,
    group,
    totalLen,
    width: def.width,
    lut,
    sampleTrack,
    mapProject,
    minimapPath,
    apexCameras: def.apexCameras.map(u => {
      // Position broadcast trackside telephoto towers on clear infield apexes elevated above barriers
      const s = sampleTrack(u * totalLen, -(halfW + 4.8))
      return { u, sDist: u * totalLen, camPos: s.pos.clone().add(new T.Vector3(0, 4.8, 0)) }
    }),
  }
}
