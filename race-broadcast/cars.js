// Procedural Multi-Class 3D Race Car Factory:
//   - NASCAR Cup Stock Cars (bold race numbers, liveries, rear spoiler, Goodyear slicks, draft trails)
//   - Ferrari GT3 / 499P Prototypes (sculpted aero wedge, swan-neck wing, diffuser, glowing brake discs, LED beams)
import * as T from 'three'
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js'

const PI = Math.PI

function makeNumberDecal(numStr, bgHex, fgHex, accentHex, tagText = 'CUP') {
  const c = document.createElement('canvas')
  c.width = 512; c.height = 256
  const g = c.getContext('2d')
  g.fillStyle = bgHex; g.fillRect(0, 0, 512, 256)
  // Dynamic racing stripe
  g.fillStyle = accentHex
  g.beginPath()
  g.moveTo(0, 198); g.lineTo(512, 148); g.lineTo(512, 256); g.lineTo(0, 256)
  g.closePath(); g.fill()

  // Crisp bold slanted motorsport numeral (zero blurry distortion)
  g.save()
  g.transform(1, 0, -0.18, 1, 24, 0)
  g.font = '900 176px "Helvetica Neue", "Arial Black", sans-serif'
  g.textAlign = 'center'; g.textBaseline = 'middle'
  g.lineWidth = 14; g.strokeStyle = '#0d1016'
  g.strokeText(numStr, 252, 128)
  g.fillStyle = fgHex
  g.fillText(numStr, 252, 128)
  g.restore()

  // Small crisp sponsor/series badge
  g.fillStyle = 'rgba(10,12,18,0.82)'
  g.fillRect(16, 14, 134, 42)
  g.fillStyle = '#ffffff'
  g.font = '800 24px "Helvetica Neue", Arial, sans-serif'
  g.textAlign = 'center'; g.textBaseline = 'middle'
  g.fillText(tagText, 83, 36)

  const tex = new T.CanvasTexture(c)
  tex.colorSpace = T.SRGBColorSpace
  tex.anisotropy = 8
  return tex
}

function makeTireSidewallTexture(brand = 'GOODYEAR') {
  const c = document.createElement('canvas')
  c.width = 256; c.height = 256
  const g = c.getContext('2d')
  g.fillStyle = '#141518'; g.fillRect(0, 0, 256, 256)
  g.strokeStyle = '#f5c518'; g.lineWidth = 6
  g.beginPath(); g.arc(128, 128, 96, 0.25, 1.35); g.stroke()
  g.beginPath(); g.arc(128, 128, 96, 3.40, 4.50); g.stroke()
  const tex = new T.CanvasTexture(c)
  tex.colorSpace = T.SRGBColorSpace
  return tex
}

export const GRID_ROSTER = [
  // Multi-class 8-car field: alternating Ferrari GT3/499P & NASCAR Cup contenders
  { id: 0, carClass: 'FERRARI', number: '51', code: 'PIE', name: 'A. Pier Guidi', team: 'Ferrari AF Corse 499P', color: '#d4001a', accent: '#f7d117', numCol: '#ffffff', tag: 'FERRARI', baseSkill: 1.008 },
  { id: 1, carClass: 'NASCAR',  number: '24', code: 'BYR', name: 'W. Byron',      team: 'Hendrick Cup #24',      color: '#0e4ec9', accent: '#ffe119', numCol: '#ffe119', tag: 'CUP 500', baseSkill: 1.006 },
  { id: 2, carClass: 'FERRARI', number: '83', code: 'KUB', name: 'R. Kubica',     team: 'AF Corse Giallo #83',   color: '#f2c300', accent: '#c90d19', numCol: '#111418', tag: 'FERRARI', baseSkill: 1.002 },
  { id: 3, carClass: 'NASCAR',  number: '9',  code: 'ELL', name: 'C. Elliott',    team: 'NAPA Racing #9',        color: '#eef1f6', accent: '#003c96', numCol: '#003c96', tag: 'CUP 500', baseSkill: 1.000 },
  { id: 4, carClass: 'FERRARI', number: '50', code: 'FUO', name: 'A. Fuoco',      team: 'Scuderia GT3 #50',      color: '#a80716', accent: '#ffffff', numCol: '#ffffff', tag: 'GT3 PRO', baseSkill: 0.996 },
  { id: 5, carClass: 'NASCAR',  number: '22', code: 'LOG', name: 'J. Logano',     team: 'Penske Shell #22',      color: '#f7c600', accent: '#d61c1c', numCol: '#d61c1c', tag: 'CUP 500', baseSkill: 0.994 },
  { id: 6, carClass: 'NASCAR',  number: '11', code: 'HAM', name: 'D. Hamlin',     team: 'Gibbs Sport #11',       color: '#3c166e', accent: '#ff5e14', numCol: '#ffffff', tag: 'CUP 500', baseSkill: 0.990 },
  { id: 7, carClass: 'FERRARI', number: '29', code: 'SER', name: 'D. Serra',      team: 'Risi Carbon GT3 #29',   color: '#1b1f27', accent: '#e01b24', numCol: '#f5d220', tag: 'GT3 PRO', baseSkill: 0.987 },
]

/**
 * Create a detailed 3D NASCAR Stock Car or Ferrari GT3/499P Prototype.
 * Forward axis is +Z (matching spline tangent), Y up, length ~4.7m, width ~1.98m.
 */
export function createRaceCar(spec) {
  const root = new T.Group()
  const body = new T.Group()
  root.add(body)

  const isFerrari = spec.carClass === 'FERRARI'
  const paint = new T.MeshPhysicalMaterial({
    color: spec.color,
    metalness: isFerrari ? 0.55 : 0.42,
    roughness: isFerrari ? 0.16 : 0.22,
    clearcoat: 1.0,
    clearcoatRoughness: 0.06,
  })
  const accentMat = new T.MeshStandardMaterial({ color: spec.accent, metalness: 0.35, roughness: 0.28 })
  const carbon = new T.MeshStandardMaterial({ color: 0x15181d, metalness: 0.25, roughness: 0.44 })
  const glass = new T.MeshPhysicalMaterial({ color: 0x0a131f, metalness: 0.2, roughness: 0.08, clearcoat: 1.0 })
  const alloy = new T.MeshStandardMaterial({ color: isFerrari ? 0xd2b778 : 0xcbd0d6, metalness: 0.85, roughness: 0.22 })
  const rubber = new T.MeshStandardMaterial({ color: 0x151619, roughness: 0.78 })
  const brakeGlowMat = new T.MeshBasicMaterial({ color: new T.Color(0.22, 0.04, 0.02) })
  const tailMat = new T.MeshBasicMaterial({ color: new T.Color(2.4, 0.08, 0.04) })
  const headMat = new T.MeshBasicMaterial({ color: new T.Color(4.0, 4.4, 5.2) })
  const numTex = makeNumberDecal(spec.number, spec.color, spec.numCol, spec.accent, spec.tag)
  const decalMat = new T.MeshStandardMaterial({ map: numTex, roughness: 0.28, metalness: 0.22 })

  const addBox = (parent, dims, pos, mat, bevel = 0, rot = [0, 0, 0]) => {
    const geo = bevel > 0 ? new RoundedBoxGeometry(...dims, 2, bevel) : new T.BoxGeometry(...dims)
    const m = new T.Mesh(geo, mat)
    m.position.set(...pos)
    m.rotation.set(...rot)
    m.castShadow = true
    parent.add(m)
    return m
  }

  if (isFerrari) {
    // --- FERRARI GT3 / 499P ENDURANCE PROTOTYPE ---
    // Low carbon floor & front splitter + aggressive dive planes
    addBox(body, [2.02, 0.08, 4.68], [0, 0.16, 0], carbon, 0.02)
    addBox(body, [2.04, 0.06, 0.65], [0, 0.14, 2.22], carbon, 0.02)
    for (const s of [-1, 1]) {
      addBox(body, [0.18, 0.04, 0.34], [s * 0.98, 0.28, 2.02], accentMat, 0.01, [0.18, s * 0.22, 0])
    }
    // Sculpted wedge nose & wide front/rear fenders
    addBox(body, [1.82, 0.38, 1.45], [0, 0.42, 1.55], paint, 0.14, [0.12, 0, 0])
    addBox(body, [1.98, 0.48, 2.25], [0, 0.45, -0.05], paint, 0.12)
    addBox(body, [1.96, 0.50, 1.38], [0, 0.49, -1.52], paint, 0.14)
    // Sculpted black sidepod air intakes
    for (const s of [-1, 1]) {
      addBox(body, [0.16, 0.34, 1.45], [s * 0.95, 0.44, -0.25], carbon, 0.04)
      addBox(body, [0.04, 0.30, 1.05], [s * 1.00, 0.48, 0.05], decalMat)
    }
    // Teardrop endurance cockpit canopy + dorsal shark fin
    addBox(body, [1.26, 0.46, 1.72], [0, 0.86, 0.02], glass, 0.18)
    addBox(body, [1.14, 0.12, 1.15], [0, 1.06, -0.18], paint, 0.05)
    addBox(body, [0.06, 0.36, 1.35], [0, 0.94, -1.25], accentMat, 0.02) // Le Mans dorsal fin
    // Hood & roof number panel
    addBox(body, [0.95, 0.03, 0.85], [0, 0.65, 1.48], decalMat, 0, [0.12, 0, 0])
    // Swan-neck GT3/Hypercar Rear Wing + Endplates
    addBox(body, [2.04, 0.06, 0.42], [0, 1.14, -2.18], carbon, 0.015, [-0.12, 0, 0])
    for (const s of [-1, 1]) {
      addBox(body, [0.05, 0.44, 0.12], [s * 0.42, 0.90, -2.06], carbon, 0.01, [0.22, 0, 0])
      addBox(body, [0.04, 0.36, 0.58], [s * 1.02, 1.06, -2.18], accentMat, 0.01)
    }
    // Multi-strake Rear Diffuser & Twin Exhausts
    addBox(body, [1.72, 0.24, 0.38], [0, 0.24, -2.24], carbon, 0.02)
    for (let i = -2; i <= 2; i++) addBox(body, [0.04, 0.24, 0.42], [i * 0.32, 0.24, -2.26], carbon)
    // Slim Ferrari LED headlights & rear lightbar + FIA center rain LED
    for (const s of [-1, 1]) {
      addBox(body, [0.36, 0.08, 0.12], [s * 0.66, 0.52, 2.26], headMat, 0.02)
      addBox(body, [0.56, 0.07, 0.08], [s * 0.58, 0.68, -2.24], tailMat, 0.02)
    }
    addBox(body, [0.09, 0.16, 0.06], [0, 0.36, -2.28], tailMat) // FIA rain/hybrid pulse LED
  } else {
    // --- NASCAR NEXT-GEN CUP STOCK CAR ---
    // Wide muscular stock-car body, flat front valence, hood louvers, tall greenhouse
    addBox(body, [1.98, 0.10, 4.78], [0, 0.18, 0], carbon, 0.02)
    addBox(body, [1.98, 0.52, 4.72], [0, 0.48, 0], paint, 0.14)
    // Racing accent skirt & hood center stripe
    addBox(body, [2.01, 0.14, 4.65], [0, 0.26, 0], accentMat, 0.03)
    addBox(body, [1.18, 0.03, 1.32], [0, 0.76, 1.46], decalMat) // Hood sponsor/number
    addBox(body, [1.16, 0.03, 1.08], [0, 1.24, -0.05], decalMat) // Roof number for chopper cam!
    for (const s of [-1, 1]) {
      // Oversized crisp NASCAR door numbers
      addBox(body, [0.04, 0.42, 1.38], [s * 1.00, 0.50, 0.08], decalMat)
      // Side-exit exhaust pipes
      addBox(body, [0.06, 0.08, 0.36], [s * 1.01, 0.22, -0.58], alloy)
    }
    // Stock-car greenhouse + windshield brow banner + rear decklid clear spoiler
    addBox(body, [1.56, 0.50, 2.15], [0, 0.96, -0.06], glass, 0.16)
    addBox(body, [1.46, 0.14, 1.32], [0, 1.18, -0.08], paint, 0.06)
    addBox(body, [1.52, 0.09, 0.12], [0, 1.12, 0.92], accentMat) // Windshield header banner
    // Authentic NASCAR polycarbonate rear spoiler blade + struts
    const spoilerMat = new T.MeshPhysicalMaterial({ color: 0xe6eef5, transparent: true, opacity: 0.72, roughness: 0.12, metalness: 0.2 })
    addBox(body, [1.86, 0.24, 0.05], [0, 0.86, -2.32], spoilerMat, 0.01, [0.22, 0, 0])
    // Painted front grille & decal headlights + NASCAR rear tail decals
    addBox(body, [1.18, 0.22, 0.06], [0, 0.38, 2.38], carbon, 0.02)
    for (const s of [-1, 1]) {
      addBox(body, [0.38, 0.12, 0.06], [s * 0.68, 0.56, 2.38], headMat, 0.02)
      addBox(body, [0.46, 0.14, 0.06], [s * 0.62, 0.58, -2.38], tailMat, 0.02)
    }
  }

  // Volumetric headlight beams (visible in dusk/night modes)
  const beamGroup = new T.Group()
  const beamMat = new T.MeshBasicMaterial({
    color: 0xeaf4ff,
    transparent: true,
    opacity: 0.11,
    blending: T.AdditiveBlending,
    depthWrite: false,
    side: T.DoubleSide,
  })
  for (const s of [-1, 1]) {
    const cone = new T.Mesh(new T.ConeGeometry(1.5, 13.5, 12, 1, true), beamMat)
    cone.rotation.x = -PI / 2
    cone.position.set(s * 0.64, 0.44, 9.0)
    beamGroup.add(cone)
  }
  beamGroup.visible = false
  body.add(beamGroup)

  // Aerodynamic slipstream draft ribbons trailing off rear corners when >140 MPH
  const draftMat = new T.MeshBasicMaterial({
    color: isFerrari ? 0xdbeafe : 0xfef3c7,
    transparent: true,
    opacity: 0.0,
    blending: T.AdditiveBlending,
    depthWrite: false,
    side: T.DoubleSide,
  })
  const draftRibbons = []
  for (const s of [-1, 1]) {
    const r = new T.Mesh(new T.PlaneGeometry(0.14, 6.2), draftMat)
    r.rotation.x = -PI / 2
    r.position.set(s * 0.88, isFerrari ? 1.12 : 0.88, -5.3)
    body.add(r)
    draftRibbons.push(r)
  }

  // Four wheels with spinning slicks, multi-spoke rims, and glowing carbon brake rotors!
  const wheels = []
  const tireGeo = new T.CylinderGeometry(0.35, 0.35, 0.34, 24)
  tireGeo.rotateZ(PI / 2)
  const rimGeo = new T.CylinderGeometry(0.23, 0.23, 0.355, 14)
  rimGeo.rotateZ(PI / 2)
  const rotorGeo = new T.CylinderGeometry(0.19, 0.19, 0.06, 16)
  rotorGeo.rotateZ(PI / 2)
  const tireTex = makeTireSidewallTexture()
  const tireMat = new T.MeshStandardMaterial({ color: 0x16171a, roughness: 0.72, map: tireTex })

  const axlePos = [
    [-0.95, 0.35, 1.44, true],
    [0.95, 0.35, 1.44, true],
    [-0.96, 0.35, -1.42, false],
    [0.96, 0.35, -1.42, false],
  ]
  for (const [wx, wy, wz, isFront] of axlePos) {
    const steerGrp = new T.Group()
    steerGrp.position.set(wx, wy, wz)
    const spinGrp = new T.Group()
    const tire = new T.Mesh(tireGeo, tireMat)
    const rim = new T.Mesh(rimGeo, alloy)
    const rotor = new T.Mesh(rotorGeo, brakeGlowMat)
    rotor.position.x = wx > 0 ? -0.07 : 0.07
    spinGrp.add(tire, rim, rotor)
    steerGrp.add(spinGrp)
    root.add(steerGrp)
    wheels.push({ steerGrp, spinGrp, isFront })
  }

  function updateVisuals({ wheelSpin, steer, brake, speedMps, drafting, pitch, roll, nightMode }) {
    body.rotation.x = pitch
    body.rotation.z = roll
    for (const w of wheels) {
      if (w.isFront) w.steerGrp.rotation.y = steer
      w.spinGrp.rotation.x = wheelSpin
    }
    // Glowing hot carbon-ceramic brake discs & bright brake lamps under corner braking
    const heat = Math.min(1, brake * 1.45)
    brakeGlowMat.color.setRGB(0.2 + heat * 3.8, 0.03 + heat * 1.15, 0.01 + heat * 0.12)
    tailMat.color.setRGB(1.8 + brake * 5.2, 0.05 + brake * 0.3, 0.03)
    beamGroup.visible = !!nightMode
    beamMat.opacity = nightMode ? 0.14 : 0.0
    // Aerodynamic vortex trails appear above 62 m/s (~138 MPH), stronger while slipstreaming
    const aero = Math.max(0, (speedMps - 62) / 30) * (drafting ? 0.32 : 0.13)
    draftMat.opacity = Math.min(0.42, aero)
  }

  return { root, body, spec, updateVisuals }
}
