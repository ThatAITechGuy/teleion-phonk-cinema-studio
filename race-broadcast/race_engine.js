// Multi-Car Racing Simulation Physics, AI Slipstream/Overtaking & 5-Camera TV Director
import * as T from 'three'
import { GRID_ROSTER, createRaceCar } from './cars.js'

const { sin, cos, abs, min, max, sqrt, floor, PI } = Math

export const CAMERA_MODES = [
  { id: 'auto',   name: 'Auto TV Director' },
  { id: 'chase',  name: 'Chase Cam' },
  { id: 'tcam',   name: 'Cockpit / T-Cam' },
  { id: 'heli',   name: 'Helicopter Aerial' },
  { id: 'apex',   name: 'Trackside Apex Pan' },
]

export const WEATHER_PRESETS = [
  {
    id: 'dry_grip',
    name: 'Dry High-Grip',
    shortName: 'Dry',
    grip: 1.05,
    speedMult: 1.02,
    brakeMult: 1.05,
    driftSlip: 0.05,
    roadRoughness: 0.74,
    roadMetalness: 0.08,
    roadTint: 0xffffff,
    rainIntensity: 0.0,
    snowMode: false,
    sprayIntensity: 0.0,
    headlights: false,
    sky: { bg: 0x6ea6dc, fog: 0x8db8de, fogD: 0.00052, sunCol: 0xfff7e8, sunI: 3.15, sunPos: [140, 260, 120], hemiT: 0xd6ecff, hemiB: 0x384d35, hemiI: 1.25, domeTop: 0x2162b8, domeMid: 0x9ec8eb, domeBot: 0x526b5c },
  },
  {
    id: 'monsoon_rain',
    name: 'Heavy Monsoon Rain',
    shortName: 'Monsoon',
    grip: 0.74,
    speedMult: 0.89,
    brakeMult: 0.72,
    driftSlip: 0.34,
    roadRoughness: 0.16,
    roadMetalness: 0.48,
    roadTint: 0xb8cee6,
    rainIntensity: 1.0,
    snowMode: false,
    sprayIntensity: 1.0,
    headlights: true,
    sky: { bg: 0x1e2c40, fog: 0x2f435c, fogD: 0.00105, sunCol: 0xb8d4f2, sunI: 2.05, sunPos: [-90, 175, 110], hemiT: 0x86a8cf, hemiB: 0x263547, hemiI: 1.52, domeTop: 0x142236, domeMid: 0x3b5473, domeBot: 0x1b2838 },
  },
  {
    id: 'night_endurance',
    name: 'Night Endurance Floodlights',
    shortName: 'Night',
    grip: 0.96,
    speedMult: 0.98,
    brakeMult: 0.96,
    driftSlip: 0.11,
    roadRoughness: 0.56,
    roadMetalness: 0.20,
    roadTint: 0xdbe6f5,
    rainIntensity: 0.0,
    snowMode: false,
    sprayIntensity: 0.0,
    headlights: true,
    sky: { bg: 0x081020, fog: 0x0e192e, fogD: 0.00072, sunCol: 0xd6e6ff, sunI: 1.95, sunPos: [-120, 190, 90], hemiT: 0x6b92cc, hemiB: 0x1a2230, hemiI: 1.18, domeTop: 0x030712, domeMid: 0x122242, domeBot: 0x060b14 },
  },
  {
    id: 'sunset_golden',
    name: 'Sunset Golden Hour',
    shortName: 'Sunset',
    grip: 1.00,
    speedMult: 1.00,
    brakeMult: 1.00,
    driftSlip: 0.09,
    roadRoughness: 0.68,
    roadMetalness: 0.12,
    roadTint: 0xfff3e6,
    rainIntensity: 0.0,
    snowMode: false,
    sprayIntensity: 0.0,
    headlights: false,
    sky: { bg: 0x201d2e, fog: 0x3b2c3d, fogD: 0.00075, sunCol: 0xffa65c, sunI: 2.8, sunPos: [220, 88, 160], hemiT: 0xffd2a8, hemiB: 0x2a2433, hemiI: 1.05, domeTop: 0x16244a, domeMid: 0xd47148, domeBot: 0x281e30 },
  },
  {
    id: 'ice_snow_rally',
    name: 'Ice/Snow Rally Low-Grip',
    shortName: 'Ice Rally',
    grip: 0.58,
    speedMult: 0.80,
    brakeMult: 0.55,
    driftSlip: 0.56,
    roadRoughness: 0.18,
    roadMetalness: 0.45,
    roadTint: 0xd8eefc,
    rainIntensity: 0.78,
    snowMode: true,
    sprayIntensity: 0.88,
    headlights: true,
    sky: { bg: 0x7e99b5, fog: 0xaec4db, fogD: 0.00125, sunCol: 0xe6f4ff, sunI: 2.05, sunPos: [110, 145, -130], hemiT: 0xcce3f8, hemiB: 0x5c6d7e, hemiI: 1.25, domeTop: 0x4b6b8e, domeMid: 0xbad2ea, domeBot: 0x7892ab },
  },
  {
    id: 'arcade_downforce',
    name: 'High-Downforce Arcade',
    shortName: 'Arcade',
    grip: 1.32,
    speedMult: 1.15,
    brakeMult: 1.35,
    driftSlip: 0.03,
    roadRoughness: 0.62,
    roadMetalness: 0.16,
    roadTint: 0xffffff,
    rainIntensity: 0.0,
    snowMode: false,
    sprayIntensity: 0.0,
    headlights: false,
    sky: { bg: 0x2463eb, fog: 0x4f9cf9, fogD: 0.00046, sunCol: 0xfffbeb, sunI: 3.35, sunPos: [180, 230, 140], hemiT: 0x93c5fd, hemiB: 0x1e3a5f, hemiI: 1.32, domeTop: 0x0f3b9c, domeMid: 0x60b4ff, domeBot: 0x2a4f66 },
  },
]

export function getWeatherPreset(idOrIdx) {
  if (typeof idOrIdx === 'number') {
    const n = WEATHER_PRESETS.length
    return WEATHER_PRESETS[((idOrIdx % n) + n) % n]
  }
  return WEATHER_PRESETS.find(w => w.id === idOrIdx) || WEATHER_PRESETS[3]
}

export function createRaceSimulation(circuit, scene) {
  const racers = GRID_ROSTER.map((spec, idx) => {
    const visual = createRaceCar(spec)
    scene.add(visual.root)
    // Staggered 2x2 rolling start grid behind start/finish
    const row = floor(idx / 2)
    const side = idx % 2 === 0 ? -3.4 : 3.4
    return {
      spec,
      visual,
      sDist: circuit.totalLen - 22 - row * 11.5,
      totalProgress: -22 - row * 11.5,
      lateral: side,
      targetLateral: side,
      speed: 58.0, // rolling start ~130 MPH
      throttle: 1.0,
      brake: 0.0,
      drafting: false,
      gear: 4,
      rpm: 6800,
      latG: 0,
      lonG: 0,
      wheelSpin: 0,
      steer: 0,
      pitch: 0,
      roll: 0,
      lap: 1,
      lapStartTime: 0,
      lastLapTime: null,
      sector: 1,
      pos: new T.Vector3(),
      tangent: new T.Vector3(0, 0, 1),
      right: new T.Vector3(1, 0, 0),
      up: new T.Vector3(0, 1, 0),
      passCooldown: idx * 1.4,
      paceWave: idx * 0.95,
      slipAngle: 0,
      sprayMesh: null,
    }
  })

  let raceTime = 0
  let nightMode = false
  let weather = WEATHER_PRESETS[3] // Default: Sunset Golden Hour (matches original boot!)
  let focusedIdx = 0
  let camModeIdx = 0 // 0 = Auto TV Director
  let directorTimer = 0
  let directorSubMode = 1 // cycles between chase(1), tcam(2), heli(3), apex(4)
  const camPos = new T.Vector3(0, 12, 30)
  const camTarget = new T.Vector3()
  const _basis = new T.Matrix4()
  const _quat = new T.Quaternion()

  // Weather FX Group: Falling Rain/Snow Curtain + Per-Car Tire Rooster-Tail Spray Plumes
  const weatherGroup = new T.Group()
  scene.add(weatherGroup)

  const PRECIP_COUNT = 900
  const precipGeo = new T.BufferGeometry()
  const precipPos = new Float32Array(PRECIP_COUNT * 3)
  let pSeed = 918273
  const pRand = () => ((pSeed = (Math.imul(pSeed, 1664525) + 1013904223) >>> 0) / 4294967296)
  for (let i = 0; i < PRECIP_COUNT; i++) {
    precipPos[i * 3] = (pRand() - 0.5) * 90
    precipPos[i * 3 + 1] = pRand() * 44
    precipPos[i * 3 + 2] = (pRand() - 0.5) * 90
  }
  precipGeo.setAttribute('position', new T.BufferAttribute(precipPos, 3))
  const precipMat = new T.PointsMaterial({
    color: 0xcbe4ff,
    size: 0.34,
    transparent: true,
    opacity: 0.0,
    depthWrite: false,
  })
  const precipPoints = new T.Points(precipGeo, precipMat)
  precipPoints.visible = false
  weatherGroup.add(precipPoints)

  // Soft radial-gradient mist texture for realistic translucent tire rooster-tail spray
  const sprayCanvas = document.createElement('canvas')
  sprayCanvas.width = 128; sprayCanvas.height = 128
  const sg = sprayCanvas.getContext('2d')
  const sGrad = sg.createRadialGradient(64, 64, 6, 64, 64, 62)
  sGrad.addColorStop(0.0, 'rgba(230,242,255,0.68)')
  sGrad.addColorStop(0.45, 'rgba(200,224,248,0.28)')
  sGrad.addColorStop(1.0, 'rgba(180,210,240,0.0)')
  sg.fillStyle = sGrad
  sg.fillRect(0, 0, 128, 128)
  const sprayTex = new T.CanvasTexture(sprayCanvas)

  const sprayMat = new T.MeshBasicMaterial({
    map: sprayTex,
    color: 0xdceeff,
    transparent: true,
    opacity: 0.0,
    depthWrite: false,
    blending: T.NormalBlending,
    side: T.DoubleSide,
  })
  const sprayGeo = new T.PlaneGeometry(1.45, 4.6)
  for (const r of racers) {
    const sGrp = new T.Group()
    for (const side of [-0.76, 0.76]) {
      const pH = new T.Mesh(sprayGeo, sprayMat)
      pH.rotation.x = -PI / 2 + 0.14
      pH.position.set(side, 0.52, -3.95)
      const pV = new T.Mesh(sprayGeo, sprayMat)
      pV.rotation.y = PI / 2
      pV.rotation.z = PI / 2 - 0.14
      pV.position.set(side, 0.56, -3.95)
      sGrp.add(pH, pV)
    }
    sGrp.visible = false
    r.visual.body.add(sGrp)
    r.sprayMesh = sGrp
  }

  // Locate circuit's road material cleanly (zero modifications required to tracks.js!)
  let roadMaterial = null
  if (circuit && circuit.group) {
    circuit.group.traverse(obj => {
      if (!roadMaterial && obj.isMesh && obj.receiveShadow && obj.material && obj.material.map) {
        roadMaterial = obj.material
      }
    })
  }

  function applyRoadSurface(w) {
    if (roadMaterial) {
      roadMaterial.roughness = w.roadRoughness
      roadMaterial.metalness = w.roadMetalness
      roadMaterial.color.setHex(w.roadTint)
      roadMaterial.needsUpdate = true
    }
    precipPoints.visible = w.rainIntensity > 0.02
    precipMat.opacity = w.rainIntensity * (w.snowMode ? 0.85 : 0.68)
    precipMat.size = w.snowMode ? 0.46 : 0.28
    precipMat.color.setHex(w.snowMode ? 0xf8fbff : 0xbadcff)
    sprayMat.color.setHex(w.snowMode ? 0xf0f7ff : 0xcbe3fa)
    for (const r of racers) {
      if (r.sprayMesh) r.sprayMesh.visible = w.sprayIntensity > 0.02
    }
  }
  applyRoadSurface(weather)

  function updateGearAndRpm(r) {
    const isFerrari = r.spec.carClass === 'FERRARI'
    const topV = circuit.def.baseSpeedMps * 1.06
    const ratios = [0.0, 0.24, 0.42, 0.59, 0.75, 0.89, 1.05]
    const norm = min(1.03, r.speed / topV)
    let g = 1
    for (let i = 1; i <= 6; i++) {
      if (norm >= ratios[i - 1] * 0.94) g = i
    }
    const low = ratios[g - 1] * topV
    const high = ratios[g] * topV
    const frac = max(0, min(1, (r.speed - low) / max(1, high - low)))
    const maxRpm = isFerrari ? 9200 : 8900
    const minRpm = g === 1 ? 3400 : 5400
    r.gear = g
    r.rpm = Math.round(minRpm + frac * (maxRpm - minRpm) + sin(raceTime * 28 + r.spec.id) * 65)
  }

  function step(dt) {
    const h = min(0.05, max(0.002, dt))
    raceTime += h

    // 1) Physics & AI step per car
    for (let i = 0; i < racers.length; i++) {
      const r = racers[i]
      const nowSample = circuit.sampleTrack(r.sDist, r.lateral)
      const aheadSample = circuit.sampleTrack(r.sDist + max(24, r.speed * 0.72), r.lateral)

      // Check slipstream draft & traffic ahead
      let carAhead = null
      let minGap = 999
      for (let j = 0; j < racers.length; j++) {
        if (i === j) continue
        const o = racers[j]
        let ds = (o.sDist - r.sDist) % circuit.totalLen
        if (ds < -circuit.totalLen * 0.5) ds += circuit.totalLen
        if (ds > circuit.totalLen * 0.5) ds -= circuit.totalLen
        if (ds > 4.5 && ds < 34.0 && abs(o.lateral - r.lateral) < 3.6 && ds < minGap) {
          minGap = ds
          carAhead = o
        }
      }

      r.drafting = !!(carAhead && minGap < 28.0 && r.speed > 48.0)

      // Overtaking lane decision & racing-line apex clipping
      r.passCooldown -= h
      const maxLat = circuit.width * 0.36
      if (carAhead && minGap < 15.0 && r.passCooldown <= 0) {
        // Pull out to pass cleanly on the open side!
        const openSide = carAhead.lateral > 0 ? -1 : 1
        r.targetLateral = max(-maxLat, min(maxLat, carAhead.lateral + openSide * 4.4))
        r.passCooldown = 2.6
      } else if (r.passCooldown <= -1.2) {
        // Gravitate smoothly toward optimal apex / banking groove
        const groove = circuit.def.id === 'daytona'
          ? (i % 2 === 0 ? -3.2 : 2.8) // 2-wide Daytona pack racing!
          : sin(nowSample.u * PI * 6 + r.paceWave) * (maxLat * 0.52)
        r.targetLateral += (groove - r.targetLateral) * min(1, h * 0.8)
      }

      // Lateral collision avoidance with side-by-side cars
      for (let j = 0; j < racers.length; j++) {
        if (i === j) continue
        const o = racers[j]
        let ds = (o.sDist - r.sDist) % circuit.totalLen
        if (ds < -circuit.totalLen * 0.5) ds += circuit.totalLen
        if (ds > circuit.totalLen * 0.5) ds -= circuit.totalLen
        if (abs(ds) < 6.2 && abs(o.lateral - r.lateral) < 2.85) {
          const push = r.lateral >= o.lateral ? 1 : -1
          r.targetLateral = max(-maxLat, min(maxLat, r.targetLateral + push * 2.2 * h * 8))
        }
      }

      const latErr = r.targetLateral - r.lateral
      const latVel = max(-5.5, min(5.5, latErr * 2.4))
      r.lateral = max(-maxLat, min(maxLat, r.lateral + latVel * h))

      // Target velocity: class balance + rubber-band competitive battles + draft boost + weather physics
      const classBonus = r.spec.carClass === 'NASCAR'
        ? (circuit.def.id === 'daytona' ? 1.028 : 0.985)
        : (circuit.def.id === 'daytona' ? 0.992 : 1.026)
      const wave = 1.0 + 0.024 * sin(raceTime * 0.34 + r.paceWave)
      const draftBoost = r.drafting ? 1.085 : 1.0
      const gripFactor = sqrt(max(0.35, weather.grip))
      const baseLimit = min(nowSample.speedLimit, aheadSample.speedLimit) * gripFactor * weather.speedMult
      const targetV = baseLimit * r.spec.baseSkill * classBonus * wave * draftBoost

      const prevV = r.speed
      if (r.speed < targetV) {
        const accel = (r.spec.carClass === 'FERRARI' ? 16.5 : 15.2) * weather.grip * (1.0 - 0.55 * (r.speed / (circuit.def.baseSpeedMps * 1.15 * weather.speedMult)))
        r.speed = min(targetV, r.speed + max(2.4, accel) * h)
        r.throttle = min(1.0, (targetV - prevV) / 6.0 + 0.45)
        r.brake = max(0, r.brake - h * 5.0)
      } else {
        const decel = min(38.0, ((r.speed - targetV) * 3.2 + 8.5) * weather.brakeMult)
        r.speed = max(targetV, r.speed - decel * h)
        r.brake = min(1.0, decel / 24.0)
        r.throttle = max(0, r.throttle - h * 6.0)
      }

      // Advance along spline & track laps/sectors
      const ds = r.speed * h
      const oldLap = floor(max(0, r.totalProgress) / circuit.totalLen) + 1
      r.totalProgress += ds
      r.sDist = ((r.sDist + ds) % circuit.totalLen + circuit.totalLen) % circuit.totalLen
      const newLap = floor(max(0, r.totalProgress) / circuit.totalLen) + 1
      if (newLap > oldLap && r.totalProgress > 0) {
        r.lastLapTime = raceTime - r.lapStartTime
        r.lapStartTime = raceTime
        r.lap = newLap
      }
      const normU = r.sDist / circuit.totalLen
      r.sector = normU < 0.333 ? 1 : normU < 0.666 ? 2 : 3

      // Evaluate world 3D transform on banked surface
      const pt = circuit.sampleTrack(r.sDist, r.lateral)
      r.pos.copy(pt.pos)
      r.tangent.copy(pt.tangent)
      r.right.copy(pt.right)
      r.up.copy(pt.up)

      // Compute G-forces, pitch dive, corner roll, steer angle
      const lonAccel = (r.speed - prevV) / h
      r.lonG = lonAccel / 9.81
      const latSign = pt.curvature > 0.001 ? (latVel >= 0 ? 1 : -1) : 0
      r.latG = (r.speed * r.speed * pt.curvature) / 9.81 * (sin(pt.u * PI * 8) >= 0 ? 1 : -1) + latSign * 0.25
      r.pitch = max(-0.045, min(0.055, -r.lonG * 0.018))
      r.roll = max(-0.07, min(0.07, -latVel * 0.012))
      r.steer = max(-0.32, min(0.32, latVel * 0.055))
      r.wheelSpin += ds / 0.35
      updateGearAndRpm(r)

      // Apply 3D pose (+Z forward, +Y track normal, +X right) + weather-driven drift slip angle!
      r.visual.root.position.copy(pt.pos).addScaledVector(pt.up, 0.03)
      const cornerDir = sin(pt.u * PI * 8) >= 0 ? 1 : -1
      const targetSlip = max(-0.34, min(0.34, pt.curvature * r.speed * weather.driftSlip * 0.42 * cornerDir))
      r.slipAngle += (targetSlip - r.slipAngle) * min(1, h * 6.0)
      const yawOffset = (latVel / max(18, r.speed)) + r.slipAngle
      const yawedTan = pt.tangent.clone().addScaledVector(pt.right, yawOffset).normalize()
      const yawedRight = new T.Vector3().crossVectors(pt.up, yawedTan).normalize()
      _basis.makeBasis(yawedRight, pt.up, yawedTan)
      _quat.setFromRotationMatrix(_basis)
      r.visual.root.quaternion.copy(_quat)

      const beamsActive = nightMode || weather.headlights
      r.visual.updateVisuals({
        wheelSpin: r.wheelSpin,
        steer: max(-0.42, min(0.42, r.steer - r.slipAngle * 0.7)),
        brake: r.brake,
        speedMps: r.speed,
        drafting: r.drafting,
        pitch: r.pitch,
        roll: r.roll - r.slipAngle * 0.14,
        nightMode: beamsActive,
      })

      if (r.sprayMesh && weather.sprayIntensity > 0.02) {
        const sScale = 0.55 + (r.speed / 75.0) * 0.85
        r.sprayMesh.scale.set(0.85 + weather.sprayIntensity * 0.25, 0.85, sScale)
        sprayMat.opacity = min(0.32, weather.sprayIntensity * (r.speed / 82.0) * 0.30)
      }
    }

    // Animate Rain / Snow Curtain centered around the focused car
    if (precipPoints.visible) {
      const focusCar = racers[focusedIdx] || racers[0]
      precipPoints.position.set(focusCar.pos.x, focusCar.pos.y, focusCar.pos.z)
      const arr = precipGeo.attributes.position.array
      const fallSpeed = weather.snowMode ? 7.5 : 44.0
      const windDrift = weather.snowMode ? 5.2 : 12.0
      for (let i = 0; i < PRECIP_COUNT; i++) {
        arr[i * 3] += sin(raceTime * 1.4 + i) * windDrift * h * 0.25
        arr[i * 3 + 1] -= fallSpeed * h
        arr[i * 3 + 2] -= windDrift * h * 0.45
        if (arr[i * 3 + 1] < -2) {
          arr[i * 3 + 1] = 36 + (i % 8)
          arr[i * 3] = ((i * 37 % 90) - 45)
          arr[i * 3 + 2] = ((i * 53 % 90) - 45)
        }
      }
      precipGeo.attributes.position.needsUpdate = true
    }

    // 2) Auto TV Director cuts intelligently between dramatic shots every ~6.5s
    if (camModeIdx === 0) {
      directorTimer += h
      if (directorTimer >= 6.5) {
        directorTimer = 0
        const seq = [1, 4, 2, 3, 1, 4]
        directorSubMode = seq[(floor(raceTime / 6.5)) % seq.length]
        // Focus on closest lead battle!
        const standings = getStandings()
        focusedIdx = standings[floor(raceTime / 13) % 2 === 0 ? 0 : 1].spec.id
      }
    }
  }

  function getStandings() {
    return [...racers].sort((a, b) => b.totalProgress - a.totalProgress)
  }

  function updateCamera(camera, dt) {
    const activeMode = camModeIdx === 0 ? directorSubMode : camModeIdx
    const car = racers[focusedIdx] || racers[0]
    const lerpK = min(1, dt * 7.5)

    if (activeMode === 1) {
      // Chase Cam — dynamic FOV & smooth banking follow
      const desired = car.pos.clone()
        .addScaledVector(car.tangent, -9.2)
        .addScaledVector(car.up, 3.05)
        .addScaledVector(car.right, sin(raceTime * 0.4) * 0.65)
      const look = car.pos.clone().addScaledVector(car.tangent, 12.0).addScaledVector(car.up, 1.0)
      camPos.lerp(desired, lerpK)
      camTarget.lerp(look, lerpK * 1.4)
      camera.fov += (54 + max(0, (car.speed - 55) * 0.25) - camera.fov) * lerpK
      camera.up.lerp(car.up.clone().lerp(new T.Vector3(0, 1, 0), 0.55).normalize(), lerpK)
    } else if (activeMode === 2) {
      // Cockpit / Broadcast T-Cam mounted above greenhouse looking over hood/aero
      const desired = car.pos.clone()
        .addScaledVector(car.up, car.spec.carClass === 'FERRARI' ? 1.38 : 1.48)
        .addScaledVector(car.tangent, -0.35)
      const look = car.pos.clone().addScaledVector(car.tangent, 28.0).addScaledVector(car.up, 0.95)
      camPos.copy(desired)
      camTarget.copy(look)
      camera.fov = 66
      camera.up.copy(car.up)
    } else if (activeMode === 3) {
      // Helicopter Aerial broadcast shot sweeping over the pack
      const angle = raceTime * 0.22
      const desired = car.pos.clone()
        .add(new T.Vector3(cos(angle) * 36, 29, sin(angle) * 36))
      const look = car.pos.clone().addScaledVector(car.tangent, 14)
      camPos.lerp(desired, min(1, dt * 4.5))
      camTarget.lerp(look, lerpK)
      camera.fov += (42 - camera.fov) * lerpK
      camera.up.set(0, 1, 0)
    } else {
      // Trackside Apex Pan — telephoto camera stationed at nearest apex/banking point!
      let best = circuit.apexCameras[0]
      let bestDist = Infinity
      for (const ap of circuit.apexCameras) {
        const d = ap.camPos.distanceTo(car.pos)
        if (d < bestDist) { bestDist = d; best = ap }
      }
      camPos.copy(best.camPos)
      const look = car.pos.clone().addScaledVector(car.up, 0.95)
      camTarget.lerp(look, min(1, dt * 16))
      // Broadcast telephoto zoom tightens when car is farther away
      const targetFov = max(18, min(46, 780 / max(16, bestDist)))
      camera.fov += (targetFov - camera.fov) * min(1, dt * 8)
      camera.up.set(0, 1, 0)
    }

    camera.position.copy(camPos)
    camera.lookAt(camTarget)
    camera.updateProjectionMatrix()
    return activeMode
  }

  return {
    racers,
    step,
    getStandings,
    updateCamera,
    getTime: () => raceTime,
    setFocus: idx => { focusedIdx = max(0, min(racers.length - 1, idx)) },
    getFocus: () => racers[focusedIdx],
    setCameraMode: idx => { camModeIdx = idx % CAMERA_MODES.length; directorTimer = 0 },
    getCameraModeIdx: () => camModeIdx,
    getEffectiveCameraIdx: () => (camModeIdx === 0 ? directorSubMode : camModeIdx),
    setNightMode: v => { nightMode = !!v },
    setWeather: idOrIdx => {
      weather = getWeatherPreset(idOrIdx)
      applyRoadSurface(weather)
      return weather
    },
    getWeather: () => weather,
    dispose: () => {
      for (const r of racers) scene.remove(r.visual.root)
      scene.remove(weatherGroup)
      precipGeo.dispose()
      precipMat.dispose()
      sprayGeo.dispose()
      sprayMat.dispose()
      sprayTex.dispose()
    },
  }
}
