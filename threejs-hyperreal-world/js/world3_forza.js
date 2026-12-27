// WORLD 3 — Forza Horizon Wet-Asphalt Mountain Pass
// Real modern_buildings_night_1k.hdr / metro_noord_1k.hdr PMREM HDRI IBL + real scanned 1K
// Poly Haven asphalt_02 curved mountain highway with Planar Mirror Reflections & GLSL Rain-Puddle
// Roughness Modulation + Full 3D Sculpted High-Segment GT3 Endurance Supercar (Liquid Titanium
// Metallic clearcoat, exposed 2x2 forged-carbon aero, active hydraulic DRS wing, 4 spinning &
// steering 10-spoke bronze center-lock wheels, glowing orange-hot carbon-ceramic brake rotors,
// double-wishbone chassis roll/pitch physics, volumetric headlights, laser-red LED tailbar,
// dynamic rain-spray rooster-tail wake) + Autonomous Forza AI Apex-Line OR WASD Manual Drive + 4 Live Cams!
import * as THREE from 'three';
import { OrbitControls } from '../vendor/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

function cloneTex(tex, rx, ry) {
  const c = tex.clone();
  c.repeat.set(rx, ry);
  c.needsUpdate = true;
  return c;
}

// Closed sweeping Alpine Mountain Pass Circuit (flat y=0 tarmac deck for 100% optically exact planar puddle reflections!)
function createMountainPassCurve() {
  const pts = [
    new THREE.Vector3(0, 0, 54),
    new THREE.Vector3(42, 0, 48),
    new THREE.Vector3(68, 0, 18),
    new THREE.Vector3(56, 0, -24),
    new THREE.Vector3(24, 0, -48),
    new THREE.Vector3(-12, 0, -34),
    new THREE.Vector3(-42, 0, -56),
    new THREE.Vector3(-72, 0, -22),
    new THREE.Vector3(-62, 0, 26),
    new THREE.Vector3(-34, 0, 50),
  ];
  return new THREE.CatmullRomCurve3(pts, true, 'centripetal', 0.5);
}

function buildWetAsphaltHighway(curve, assets, reflectionTex, sharedUniforms) {
  const samples = 480;
  const halfWidth = 6.2;
  const totalLen = curve.getLength();

  const positions = [];
  const uvs = [];
  const indices = [];

  const up = new THREE.Vector3(0, 1, 0);
  const p = new THREE.Vector3();
  const tan = new THREE.Vector3();
  const right = new THREE.Vector3();

  for (let i = 0; i <= samples; i++) {
    const u = (i % samples) / samples;
    const dist = (i / samples) * totalLen;
    curve.getPointAt(u, p);
    curve.getTangentAt(u, tan).normalize();
    right.crossVectors(tan, up).normalize();

    for (const side of [-1, 1]) {
      const wx = p.x + right.x * side * halfWidth;
      const wz = p.z + right.z * side * halfWidth;
      positions.push(wx, 0.0, wz);
      uvs.push(side * halfWidth, dist);
    }
    if (i > 0) {
      const j = i * 2;
      indices.push(j - 2, j - 1, j, j - 1, j + 1, j);
    }
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();

  const uniforms = {
    uAsphaltDiff: { value: assets.textures.asphalt_diff },
    uAsphaltNor: { value: assets.textures.asphalt_nor },
    uAsphaltRough: { value: assets.textures.asphalt_rough },
    uMirror: { value: reflectionTex },
    uSkyMap: { value: assets.hdris.night.equirect },
    uViewport: { value: new THREE.Vector2(window.innerWidth, window.innerHeight) },
    uCarPos: { value: new THREE.Vector3() },
    uCarFwd: { value: new THREE.Vector3(0, 0, 1) },
    uBrake: { value: 0.0 },
    uTime: sharedUniforms.uTime,
    uFogCol: { value: new THREE.Color(0x0c131d) },
    uAmbientGain: { value: 1.0 },
  };

  const mat = new THREE.ShaderMaterial({
    uniforms,
    vertexShader: `
      varying vec2 vRoadUv;
      varying vec3 vWorldPos;
      void main() {
        vRoadUv = uv;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform sampler2D uAsphaltDiff;
      uniform sampler2D uAsphaltNor;
      uniform sampler2D uAsphaltRough;
      uniform sampler2D uMirror;
      uniform sampler2D uSkyMap;
      uniform vec2 uViewport;
      uniform vec3 uCarPos;
      uniform vec3 uCarFwd;
      uniform float uBrake;
      uniform float uTime;
      uniform vec3 uFogCol;
      uniform float uAmbientGain;

      varying vec2 vRoadUv;
      varying vec3 vWorldPos;

      float hash21(vec2 p) {
        p = fract(p * vec2(127.1, 311.7));
        p += dot(p, p + 34.23);
        return fract(p.x * p.y);
      }

      float vnoise(vec2 p) {
        vec2 i = floor(p);
        vec2 f = fract(p);
        f = f * f * (3.0 - 2.0 * f);
        float a = hash21(i);
        float b = hash21(i + vec2(1.0, 0.0));
        float c = hash21(i + vec2(0.0, 1.0));
        float d = hash21(i + vec2(1.0, 1.0));
        return mix(mix(a, b, f.x), mix(c, d, f.x), f.y);
      }

      float fbm(vec2 p) {
        float v = 0.0;
        v += 0.54 * vnoise(p);
        v += 0.28 * vnoise(p * 2.13 + vec2(4.2, 1.7));
        v += 0.18 * vnoise(p * 4.41 + vec2(1.3, 6.9));
        return v;
      }

      float band(float x, float center, float halfW) {
        float w = max(0.015, fwidth(x) * 0.85);
        return 1.0 - smoothstep(halfW - w, halfW + w, abs(x - center));
      }

      float oval(vec2 p, vec2 s) {
        vec2 q = p / s;
        return exp(-dot(q, q));
      }

      void main() {
        float x = vRoadUv.x;
        float s = vRoadUv.y;
        float ax = abs(x);

        // Real scanned Poly Haven asphalt_02 PBR maps (high-frequency road aggregate micro-detail)
        vec2 texUv = vec2(x, s) * 0.42;
        vec3 aspDiff = texture2D(uAsphaltDiff, texUv).rgb;
        vec3 aspFine = texture2D(uAsphaltDiff, texUv * 2.65).rgb;
        aspDiff = mix(aspDiff, aspDiff * aspFine * 1.65, 0.42);
        vec2 aspNor = texture2D(uAsphaltNor, texUv).xy * 2.0 - 1.0;
        float aspRough = texture2D(uAsphaltRough, texUv).r;

        // Multi-scale organic GLSL Rain-Puddle Roughness Modulation
        float puddleMacro = fbm(vec2(x * 0.28, s * 0.14));
        float puddleDetail = vnoise(vec2(x * 1.15, s * 0.58));
        // Rain collects naturally along subtle wheel tracks and shoulder dips
        float trackDepression = 0.14 * exp(-pow((ax - 2.45) / 1.15, 2.0));
        float puddleMask = smoothstep(0.46, 0.72, puddleMacro * 0.72 + puddleDetail * 0.28 + trackDepression);

        // Stochastic organic raindrop splashes inside standing puddles (zero regular grid!)
        vec2 rCell = floor(vWorldPos.xz * 1.15);
        vec2 rLocal = fract(vWorldPos.xz * 1.15) - (0.22 + 0.56 * vec2(hash21(rCell), hash21(rCell + 31.7)));
        float dropT = fract(uTime * 1.15 + hash21(rCell + 9.4));
        float dropRad = length(rLocal);
        float ringEnv = (1.0 - dropT) * exp(-pow((dropRad - dropT * 0.42) / 0.045, 2.0));
        float rainRipple = ringEnv * sin(dropRad * 46.0 - uTime * 14.0) * 0.018 * puddleMask;

        // Roughness drops dramatically inside standing puddles (0.76 coarse damp asphalt -> 0.04 mirror puddle!)
        float roughness = clamp(mix(aspRough * 0.82 + 0.14, 0.045, puddleMask), 0.035, 0.88);
        vec2 microTilt = mix(aspNor * 0.18, aspNor * 0.028 + vec2(rainRipple), puddleMask);

        // Mountain Pass Road Markings: double-amber center divider + crisp white edge stripes
        float centerDouble = max(band(ax, 0.14, 0.052), 0.0);
        float edgeWhite = band(ax, 5.15, 0.078);
        float tireDarken = 1.0 - 0.22 * exp(-pow((ax - 2.55) / 0.85, 2.0));

        vec3 baseAlbedo = aspDiff * vec3(0.46, 0.49, 0.54) * tireDarken;
        float paintWear = smoothstep(0.24, 0.72, aspRough + 0.35 * puddleDetail);
        baseAlbedo += vec3(0.68, 0.44, 0.10) * centerDouble * paintWear * 0.62;
        baseAlbedo += vec3(0.76, 0.78, 0.82) * edgeWhite * paintWear * 0.76;
        // Standing water darkens underlying aggregate physically
        baseAlbedo *= mix(1.0, 0.44, puddleMask);

        // Ambient moonlight + periodic warm amber alpine streetlamp pools every 26 meters
        float lampCycle = abs(mod(s + 13.0, 26.0) - 13.0);
        float lampPool = exp(-pow(lampCycle / 6.8, 2.0)) * (0.42 + 0.58 * smoothstep(-3.0, 5.6, ax));
        vec3 illum = vec3(0.16, 0.22, 0.32) * uAmbientGain + vec3(1.45, 0.92, 0.46) * lampPool * 0.72;

        // Supercar local coordinates for dynamic headlight pools, brake reflections & contact AO!
        vec2 dCar = vWorldPos.xz - uCarPos.xz;
        vec2 cRight = vec2(-uCarFwd.z, uCarFwd.x);
        vec2 local = vec2(dot(dCar, cRight), dot(dCar, uCarFwd.xz));

        float fwd = local.y;
        float beamSpread = max(0.32, 0.54 + max(0.0, fwd - 1.8) * 0.16);
        float headDual = exp(-pow((abs(local.x) - 0.72) / beamSpread, 2.0))
                       * smoothstep(1.65, 3.2, fwd) * (1.0 - smoothstep(9.0, 34.0, fwd));
        float headFill = exp(-pow(local.x / (1.2 + beamSpread), 2.0)) * 0.52
                       * smoothstep(1.8, 7.5, fwd) * (1.0 - smoothstep(12.0, 46.0, fwd));
        illum += vec3(0.95, 1.24, 1.55) * (headDual * 3.1 + headFill * 1.45);

        // Laser-red rear tailbar + brake light glow projected directly into wet puddles behind the car
        float tailPool = oval(vec2(local.x, fwd + 2.65), vec2(1.18, 1.85));
        float brakeGain = 0.78 + uBrake * 1.95;
        illum += vec3(1.35, 0.06, 0.03) * tailPool * brakeGain * (0.75 + 1.25 * puddleMask);

        // Planar mirror reflection sampled with roughness-coupled micro-blur
        vec3 viewVec = cameraPosition - vWorldPos;
        float dist = length(viewVec);
        vec3 V = viewVec / max(0.001, dist);
        vec3 N = normalize(vec3(microTilt.x, 1.0, microTilt.y));
        vec3 R = reflect(-V, N);

        vec2 screenUv = gl_FragCoord.xy / uViewport;
        vec2 mirrorUv = vec2(screenUv.x, 1.0 - screenUv.y);
        vec2 distort = microTilt * (0.28 + 0.52 * roughness) * min(1.0, 14.0 / max(1.5, dist));

        vec3 refl = vec3(0.0);
        float blurSpan = roughness * 0.015;
        refl += texture2D(uMirror, clamp(mirrorUv + distort + vec2(0.0, -blurSpan * 2.0), 0.002, 0.998)).rgb * 0.16;
        refl += texture2D(uMirror, clamp(mirrorUv + distort + vec2(0.0, -blurSpan), 0.002, 0.998)).rgb * 0.22;
        refl += texture2D(uMirror, clamp(mirrorUv + distort, 0.002, 0.998)).rgb * 0.24;
        refl += texture2D(uMirror, clamp(mirrorUv + distort + vec2(0.0, blurSpan), 0.002, 0.998)).rgb * 0.22;
        refl += texture2D(uMirror, clamp(mirrorUv + distort + vec2(0.0, blurSpan * 2.0), 0.002, 0.998)).rgb * 0.16;

        // Blend HDRI twilight sky reflection at grazing angles for endless horizon sheen
        vec2 sphUv = vec2(atan(R.z, R.x) * 0.15915494 + 0.5, asin(clamp(R.y, -1.0, 1.0)) * 0.31830989 + 0.5);
        vec3 skyRefl = texture2D(uSkyMap, sphUv).rgb * (0.75 * uAmbientGain);
        vec3 combinedRefl = mix(skyRefl, refl, 0.78);

        float fresnel = 0.04 + 0.92 * pow(1.0 - clamp(dot(N, V), 0.0, 1.0), 4.2);
        float reflWeight = clamp(mix(0.24, 0.95, puddleMask) * fresnel + puddleMask * 0.22, 0.0, 0.96);

        vec3 col = baseAlbedo * illum + combinedRefl * reflWeight * 1.15;

        // Crisp specular amber streetlamp streaks inside wet rain puddles
        col += vec3(1.15, 0.70, 0.30) * lampPool * puddleMask * fresnel * 0.55;
        // Razor-sharp crimson brake reflection streak in mirror puddles
        col += vec3(1.1, 0.04, 0.02) * tailPool * brakeGain * puddleMask * (0.45 + 0.55 * fresnel);

        // Grounded supercar underbody & 4-wheel contact shadow
        vec2 qBody = abs(local) - vec2(0.88, 2.05);
        float underAO = 1.0 - smoothstep(0.0, 0.65, length(max(qBody, 0.0)));
        float wheelContact = oval(vec2(abs(local.x) - 0.86, min(abs(local.y - 1.38), abs(local.y + 1.34))), vec2(0.24, 0.28));
        col *= max(0.08, (1.0 - 0.72 * underAO) * (1.0 - 0.85 * wheelContact));

        // Exponential alpine night mist
        float fogAmt = 1.0 - exp(-dist * 0.0072);
        col = mix(col, uFogCol, clamp(fogAmt, 0.0, 0.88));

        gl_FragColor = vec4(col, 1.0);
      }
    `,
  });

  const mesh = new THREE.Mesh(geo, mat);
  mesh.receiveShadow = true;
  return { mesh, uniforms, totalLen };
}

function buildSculptedGT3BodyGeometry() {
  // Smooth parametric multi-station lofted GT3 Endurance Supercar bodywork (zero boxy primitives!)
  // Longitudinal stations along Z: rear diffuser (+Z = forward, -Z = rear)
  // Wait: let's adopt +Z = forward, -Z = rear consistently so lookAt/atan2 match directly!
  const stations = [
    // [z, halfWidth, bottomY, deckY, shoulderY, roofHalfW, roofY]
    [-2.26, 0.86, 0.22, 0.84, 0.74, 0.58, 0.84],
    [-2.05, 0.97, 0.16, 0.90, 0.82, 0.62, 0.90],
    [-1.62, 1.02, 0.15, 0.94, 0.86, 0.64, 0.95], // muscular rear fender haunch
    [-1.12, 0.99, 0.14, 0.92, 0.84, 0.62, 1.08], // engine deck taper
    [-0.58, 0.93, 0.14, 0.86, 0.78, 0.58, 1.15], // wasp-waist side intake
    [-0.08, 0.92, 0.14, 0.85, 0.77, 0.56, 1.16], // cockpit crown
    [0.48,  0.94, 0.14, 0.84, 0.76, 0.54, 1.09], // windshield base
    [1.04,  0.99, 0.14, 0.82, 0.75, 0.58, 0.82], // flared front wheel arch
    [1.56,  0.96, 0.13, 0.72, 0.64, 0.56, 0.72], // sculpted hood drop
    [2.02,  0.86, 0.12, 0.54, 0.46, 0.50, 0.54], // low aero nose
    [2.28,  0.66, 0.12, 0.36, 0.30, 0.38, 0.36], // wedge nose tip
  ];

  // Interpolate smoothly along Z into 34 dense longitudinal stations for silky reflections
  const dense = [];
  const subSteps = 3;
  for (let i = 0; i < stations.length - 1; i++) {
    const a = stations[i];
    const b = stations[i + 1];
    for (let k = 0; k < subSteps; k++) {
      const t = k / subSteps;
      const st = t * t * (3 - 2 * t);
      dense.push(a.map((v, idx) => v + (b[idx] - v) * st));
    }
  }
  dense.push(stations[stations.length - 1]);

  // Cross-section perimeter profile (28 smooth points around right -> roof -> left -> bottom)
  const ringSegs = 28;
  const positions = [];
  const uvs = [];
  const indices = [];

  for (let i = 0; i < dense.length; i++) {
    const [z, hw, by, dy, sy, rhw, ry] = dense[i];
    const vCoord = (z + 2.28) / 4.56;

    for (let j = 0; j <= ringSegs; j++) {
      const u = j / ringSegs; // 0 = bottom-center -> right -> top-center -> left -> bottom-center
      const a = u * Math.PI * 2;
      const sx = Math.sin(a); // + right, - left
      const cy = -Math.cos(a); // -1 bottom, +1 top

      let x, y;
      if (cy < -0.5) {
        // Flat aerodynamic undertray
        const f = (cy + 1.0) / 0.5;
        x = Math.sign(sx) * Math.pow(Math.abs(sx), 0.75) * hw * (0.72 + 0.28 * f);
        y = by + f * 0.06;
      } else if (cy < 0.35) {
        // Sculpted lower rocker -> muscular fender flare -> shoulder crease
        const f = (cy + 0.5) / 0.85;
        const flare = Math.sin(f * Math.PI) * 0.045;
        x = Math.sign(sx) * (hw + flare);
        y = by + 0.06 + (sy - by - 0.06) * Math.pow(f, 0.88);
      } else {
        // Upper fender deck sweeping cleanly inward to hood / cabin crown
        const f = (cy - 0.35) / 0.65; // 0 = shoulder, 1 = centerline top
        const ease = f * f * (3 - 2 * f);
        const w = hw * (1.0 - ease) + rhw * Math.sin((1.0 - f) * Math.PI * 0.5) * ease;
        x = Math.sign(sx) * w * (1.0 - Math.pow(f, 3.0));
        const deckTop = Math.max(dy, ry);
        y = sy + (deckTop - sy) * Math.pow(f, 0.62);
      }

      positions.push(x, y, z);
      uvs.push(u * 2.0, vCoord * 2.0);
    }
  }

  const stride = ringSegs + 1;
  for (let i = 0; i < dense.length - 1; i++) {
    for (let j = 0; j < ringSegs; j++) {
      const a = i * stride + j;
      const b = (i + 1) * stride + j;
      // Outward-facing CCW winding so sculpted metallic exterior reflects HDRI cleanly!
      indices.push(a, a + 1, b, a + 1, b + 1, b);
    }
  }

  // Cap rear & front cleanly with outward-facing normals
  const addCap = (ringIdx, zCap, yCap, isFront) => {
    const centerIdx = positions.length / 3;
    positions.push(0, yCap, zCap);
    uvs.push(0.5, isFront ? 1 : 0);
    const base = ringIdx * stride;
    for (let j = 0; j < ringSegs; j++) {
      if (isFront) indices.push(centerIdx, base + j, base + j + 1);
      else indices.push(centerIdx, base + j + 1, base + j);
    }
  };
  addCap(0, -2.28, 0.54, false);
  addCap(dense.length - 1, 2.31, 0.24, true);

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute(uvs, 2));
  geo.setIndex(indices);
  geo.computeVertexNormals();
  return geo;
}

function buildGT3Supercar(assets) {
  const root = new THREE.Group();
  root.name = 'GT3EnduranceSupercar';

  const chassis = new THREE.Group();
  chassis.name = 'GT3Chassis';
  root.add(chassis);

  // Liquid Titanium Metallic Paint (clearcoat: 1.0 + real PMREM HDRI reflection!)
  const paintMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0xa6b2be),
    normalMap: cloneTex(assets.textures.metal_nor, 3, 3),
    normalScale: new THREE.Vector2(0.05, 0.05),
    metalness: 0.88,
    roughness: 0.16,
    clearcoat: 1.0,
    clearcoatRoughness: 0.032,
    envMapIntensity: 1.85,
  });

  // Exposed 2x2 Twill Forged-Carbon Aero Package
  const carbonMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x282d33),
    map: cloneTex(assets.procedural.carbon.diff, 4, 4),
    normalMap: cloneTex(assets.procedural.carbon.nor, 4, 4),
    normalScale: new THREE.Vector2(0.68, 0.68),
    roughnessMap: cloneTex(assets.procedural.carbon.rough, 4, 4),
    metalness: 0.24,
    roughness: 0.26,
    clearcoat: 1.0,
    clearcoatRoughness: 0.04,
    envMapIntensity: 1.65,
  });

  // Smoked Endurance Cockpit Glass
  const glassMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x0c131d),
    metalness: 0.18,
    roughness: 0.045,
    clearcoat: 1.0,
    clearcoatRoughness: 0.02,
    transparent: true,
    opacity: 0.88,
    envMapIntensity: 2.1,
  });

  // Sculpted widebody main shell
  const bodyMesh = new THREE.Mesh(buildSculptedGT3BodyGeometry(), paintMat);
  bodyMesh.castShadow = true;
  bodyMesh.receiveShadow = true;
  chassis.add(bodyMesh);

  // Recessed sculpted dark carbon rear mesh fascia + carbon engine deck louver slats + aero wing mirrors
  const darkFasciaMat = new THREE.MeshStandardMaterial({
    color: 0x101318,
    map: cloneTex(assets.procedural.carbon.diff, 4, 2),
    normalMap: cloneTex(assets.procedural.carbon.nor, 4, 2),
    roughness: 0.48,
    metalness: 0.42,
  });
  const rearFascia = new THREE.Mesh(new RoundedBoxGeometry(1.56, 0.34, 0.14, 6, 0.04), darkFasciaMat);
  rearFascia.position.set(0, 0.56, -2.22);
  chassis.add(rearFascia);

  // Sculpted forged-carbon wheel-arch fender flares tucking smoothly over all 4 wide bronze wheels
  for (const [fx, fy, fz, rad] of [[-0.95, 0.35, 1.38, 0.41], [0.95, 0.35, 1.38, 0.41], [-0.98, 0.365, -1.34, 0.43], [0.98, 0.365, -1.34, 0.43]]) {
    const arch = new THREE.Mesh(new THREE.TorusGeometry(rad, 0.048, 16, 28, Math.PI), carbonMat);
    arch.rotation.y = Math.PI / 2;
    arch.position.set(fx, fy, fz);
    chassis.add(arch);
  }

  for (let l = 0; l < 5; l++) {
    const louver = new THREE.Mesh(new RoundedBoxGeometry(0.92 - l * 0.05, 0.026, 0.14, 3, 0.008), carbonMat);
    louver.position.set(0, 0.96 - l * 0.018, -0.82 - l * 0.22);
    louver.rotation.x = 0.22;
    chassis.add(louver);
  }

  for (const s of [-1, 1]) {
    const mirror = new THREE.Mesh(new RoundedBoxGeometry(0.18, 0.08, 0.12, 4, 0.03), carbonMat);
    mirror.position.set(s * 0.96, 0.89, 0.52);
    chassis.add(mirror);
  }

  // Teardrop smoked glass greenhouse canopy
  const canopyGeo = new THREE.SphereGeometry(1, 36, 24);
  canopyGeo.scale(0.66, 0.34, 1.32);
  const canopy = new THREE.Mesh(canopyGeo, glassMat);
  canopy.position.set(0, 0.96, -0.04);
  chassis.add(canopy);

  // Forged-carbon roof snorkel scoop + shark-fin stabilizer
  const scoop = new THREE.Mesh(new RoundedBoxGeometry(0.28, 0.12, 0.72, 6, 0.04), carbonMat);
  scoop.position.set(0, 1.24, -0.34);
  chassis.add(scoop);

  const fin = new THREE.Mesh(new RoundedBoxGeometry(0.032, 0.24, 0.92, 4, 0.01), carbonMat);
  fin.position.set(0, 1.12, -1.24);
  chassis.add(fin);

  // Razor-sharp forged-carbon front splitter + side skirts + dive-plane canards
  const splitter = new THREE.Mesh(new RoundedBoxGeometry(2.04, 0.048, 0.68, 6, 0.018), carbonMat);
  splitter.position.set(0, 0.12, 2.08);
  splitter.castShadow = true;
  chassis.add(splitter);

  for (const s of [-1, 1]) {
    const skirt = new THREE.Mesh(new RoundedBoxGeometry(0.16, 0.075, 2.55, 4, 0.02), carbonMat);
    skirt.position.set(s * 0.96, 0.14, 0.0);
    chassis.add(skirt);

    const canard = new THREE.Mesh(new RoundedBoxGeometry(0.18, 0.028, 0.38, 4, 0.008), carbonMat);
    canard.position.set(s * 0.94, 0.32, 1.88);
    canard.rotation.z = s * 0.24;
    canard.rotation.y = s * -0.18;
    chassis.add(canard);

    // Side NACA cooling intake recess
    const intake = new THREE.Mesh(new RoundedBoxGeometry(0.14, 0.38, 0.78, 4, 0.03), carbonMat);
    intake.position.set(s * 0.92, 0.52, -0.45);
    chassis.add(intake);
  }

  // Multi-strake Rear Venturi Diffuser + Titanium Twin Exhaust Tips
  const diffuserBase = new THREE.Mesh(new RoundedBoxGeometry(1.76, 0.22, 0.52, 6, 0.03), carbonMat);
  diffuserBase.position.set(0, 0.21, -2.14);
  chassis.add(diffuserBase);

  for (const fx of [-0.66, -0.34, 0.0, 0.34, 0.66]) {
    const strake = new THREE.Mesh(new RoundedBoxGeometry(0.028, 0.20, 0.48, 3, 0.006), carbonMat);
    strake.position.set(fx, 0.18, -2.20);
    chassis.add(strake);
  }

  const exhaustMat = new THREE.MeshPhysicalMaterial({
    color: 0x7a8599,
    metalness: 0.96,
    roughness: 0.18,
    iridescence: 0.78,
    iridescenceThicknessRange: [220, 420],
  });
  for (const sx of [-0.36, 0.36]) {
    const pipe = new THREE.Mesh(new THREE.CylinderGeometry(0.068, 0.068, 0.24, 24), exhaustMat);
    pipe.rotation.x = Math.PI / 2;
    pipe.position.set(sx, 0.38, -2.28);
    chassis.add(pipe);
  }

  // Active Hydraulic DRS Swan-Neck Carbon Rear Wing!
  const wingMount = new THREE.Group();
  wingMount.position.set(0, 1.18, -2.06);
  chassis.add(wingMount);

  for (const sx of [-0.46, 0.46]) {
    const pylon = new THREE.Mesh(new RoundedBoxGeometry(0.036, 0.42, 0.24, 4, 0.01), carbonMat);
    pylon.position.set(sx, -0.18, 0.08);
    pylon.rotation.x = -0.22;
    wingMount.add(pylon);
  }

  const wingFlap = new THREE.Group();
  wingFlap.name = 'ActiveDRSWing';
  wingMount.add(wingFlap);

  const wingBlade = new THREE.Mesh(new RoundedBoxGeometry(1.98, 0.048, 0.34, 8, 0.018), carbonMat);
  wingBlade.castShadow = true;
  wingFlap.add(wingBlade);

  for (const s of [-1, 1]) {
    const endplate = new THREE.Mesh(new RoundedBoxGeometry(0.026, 0.28, 0.44, 4, 0.008), carbonMat);
    endplate.position.set(s * 0.99, -0.04, -0.02);
    wingFlap.add(endplate);
  }

  // Twin Sharp Cool-White LED Matrix Headlights + Volumetric Mist Beams + SpotLight
  const headEmissive = new THREE.MeshStandardMaterial({
    color: 0xffffff,
    emissive: new THREE.Color(0xcce8ff),
    emissiveIntensity: 8.5,
    roughness: 0.08,
  });
  const beamGeo = new THREE.ConeGeometry(1.45, 11.5, 28, 1, true);
  beamGeo.translate(0, -5.75, 0);
  beamGeo.rotateX(-Math.PI / 2);
  const beamMat = new THREE.MeshBasicMaterial({
    color: 0xbfe2ff,
    transparent: true,
    opacity: 0.11,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });

  for (const s of [-1, 1]) {
    const hl = new THREE.Mesh(new RoundedBoxGeometry(0.36, 0.075, 0.16, 4, 0.02), headEmissive);
    hl.position.set(s * 0.68, 0.56, 2.02);
    hl.rotation.y = s * 0.26;
    chassis.add(hl);

    const beam = new THREE.Mesh(beamGeo, beamMat);
    beam.position.set(s * 0.68, 0.54, 2.12);
    beam.rotation.x = 0.065;
    chassis.add(beam);
  }

  const spotTarget = new THREE.Object3D();
  spotTarget.position.set(0, 0.0, 22.0);
  chassis.add(spotTarget);
  const headSpot = new THREE.SpotLight(0xdaf0ff, 34, 44, Math.PI * 0.28, 0.65, 1.35);
  headSpot.position.set(0, 0.72, 2.25);
  headSpot.target = spotTarget;
  chassis.add(headSpot);

  // Signature Twin-Blade Laser-Red LED Tailbar + Pulsing FIA Rain Light (rich unclipped crimson!)
  const tailMat = new THREE.MeshStandardMaterial({
    color: 0xcc0a06,
    emissive: new THREE.Color(0xff1006),
    emissiveIntensity: 2.6,
    roughness: 0.12,
  });
  const tailBar = new THREE.Mesh(new RoundedBoxGeometry(1.64, 0.044, 0.08, 4, 0.014), tailMat);
  tailBar.position.set(0, 0.72, -2.27);
  chassis.add(tailBar);
  for (const sx of [-0.56, 0.56]) {
    const subBar = new THREE.Mesh(new RoundedBoxGeometry(0.42, 0.032, 0.07, 4, 0.01), tailMat);
    subBar.position.set(sx, 0.64, -2.27);
    chassis.add(subBar);
  }

  const rainLightMat = new THREE.MeshStandardMaterial({
    color: 0xff2410,
    emissive: new THREE.Color(0xff1a0a),
    emissiveIntensity: 5.0,
    roughness: 0.12,
  });
  const rainLight = new THREE.Mesh(new RoundedBoxGeometry(0.11, 0.11, 0.06, 4, 0.01), rainLightMat);
  rainLight.position.set(0, 0.31, -2.29);
  chassis.add(rainLight);

  const tailGlow = new THREE.PointLight(0xff1e10, 4.8, 9.5, 1.6);
  tailGlow.position.set(0, 0.62, -2.75);
  chassis.add(tailGlow);

  // 4 Spinning & Front-Steering 10-Spoke Satin Bronze Center-Lock Wheels + Glowing Carbon-Ceramic Brake Rotors!
  const tireMat = new THREE.MeshStandardMaterial({
    color: 0x1a1c1f,
    normalMap: cloneTex(assets.textures.asphalt_nor, 3, 1),
    normalScale: new THREE.Vector2(0.28, 0.28),
    roughness: 0.68,
    metalness: 0.06,
  });
  const bronzeMat = new THREE.MeshPhysicalMaterial({
    color: 0xb48a52,
    metalness: 0.94,
    roughness: 0.24,
    clearcoat: 0.45,
    envMapIntensity: 1.65,
  });
  const caliperMat = new THREE.MeshPhysicalMaterial({
    color: 0xc91a16,
    metalness: 0.45,
    roughness: 0.28,
    clearcoat: 0.85,
  });
  const rotorMat = new THREE.MeshStandardMaterial({
    color: 0x45494e,
    metalness: 0.82,
    roughness: 0.34,
    emissive: new THREE.Color(0xff4200),
    emissiveIntensity: 0.0,
  });
  const centerLockMat = new THREE.MeshStandardMaterial({
    color: 0xcc1d18,
    metalness: 0.85,
    roughness: 0.22,
  });

  const axleSpecs = [
    { x: -0.92, y: 0.35, z: 1.38, isFront: true },
    { x: 0.92, y: 0.35, z: 1.38, isFront: true },
    { x: -0.95, y: 0.365, z: -1.34, isFront: false },
    { x: 0.95, y: 0.365, z: -1.34, isFront: false },
  ];

  const wheels = [];
  for (const ax of axleSpecs) {
    const knuckle = new THREE.Group();
    knuckle.position.set(ax.x, ax.y, ax.z);
    root.add(knuckle);

    const spinGroup = new THREE.Group();
    knuckle.add(spinGroup);

    const r = ax.y;
    const width = ax.isFront ? 0.31 : 0.36;
    const sideSign = Math.sign(ax.x);

    // Smooth curved tire carcass
    const tireMesh = new THREE.Mesh(new THREE.CylinderGeometry(r, r, width, 36), tireMat);
    tireMesh.rotation.z = Math.PI / 2;
    tireMesh.castShadow = true;
    spinGroup.add(tireMesh);

    // Concave forged bronze barrel lip
    const rimOuter = new THREE.Mesh(new THREE.TorusGeometry(r * 0.68, 0.026, 16, 36), bronzeMat);
    rimOuter.rotation.y = Math.PI / 2;
    rimOuter.position.x = sideSign * (width * 0.48);
    spinGroup.add(rimOuter);

    const rimBarrel = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.66, r * 0.66, width * 0.92, 32, 1, true), bronzeMat);
    rimBarrel.rotation.z = Math.PI / 2;
    spinGroup.add(rimBarrel);

    // 10 crisp forged bronze Y-spokes
    for (let sp = 0; sp < 10; sp++) {
      const ang = (sp / 10) * Math.PI * 2;
      const spoke = new THREE.Mesh(new RoundedBoxGeometry(0.026, r * 0.64, 0.028, 3, 0.006), bronzeMat);
      spoke.position.set(
        sideSign * (width * 0.40),
        Math.cos(ang) * r * 0.33,
        Math.sin(ang) * r * 0.33
      );
      spoke.rotation.x = ang;
      spinGroup.add(spoke);
    }

    // Anodized red center-lock hub nut
    const lockNut = new THREE.Mesh(new THREE.CylinderGeometry(0.056, 0.062, 0.05, 20), centerLockMat);
    lockNut.rotation.z = Math.PI / 2;
    lockNut.position.x = sideSign * (width * 0.46);
    spinGroup.add(lockNut);

    // Carbon-ceramic brake rotor (spins with wheel, glows orange-hot under braking!)
    const rotor = new THREE.Mesh(new THREE.CylinderGeometry(r * 0.56, r * 0.56, 0.036, 32), rotorMat);
    rotor.rotation.z = Math.PI / 2;
    rotor.position.x = sideSign * (width * 0.14);
    spinGroup.add(rotor);

    // Non-spinning 6-piston red brake caliper mounted to knuckle
    const caliper = new THREE.Mesh(new RoundedBoxGeometry(0.09, 0.18, 0.12, 4, 0.02), caliperMat);
    caliper.position.set(sideSign * (width * 0.16), 0.02, ax.isFront ? -r * 0.46 : r * 0.46);
    knuckle.add(caliper);

    wheels.push({ knuckle, spinGroup, isFront: ax.isFront, radius: r });
  }

  return {
    root,
    chassis,
    wheels,
    wingFlap,
    paintMat,
    tailMat,
    rainLightMat,
    tailGlow,
    rotorMat,
  };
}

function buildRainSprayWake(assets) {
  const count = 300;
  const positions = new Float32Array(count * 3);
  const sizes = new Float32Array(count);
  const alphas = new Float32Array(count);
  const pts = [];
  let seed = 6211;
  const rnd = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);

  for (let i = 0; i < count; i++) {
    pts.push({
      x: 0, y: -10, z: 0,
      vx: 0, vy: 0, vz: 0,
      life: rnd(),
      maxLife: 0.4 + rnd() * 0.55,
      size: 0.35 + rnd() * 0.72,
    });
  }

  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(positions, 3));
  geo.setAttribute('aSize', new THREE.BufferAttribute(sizes, 1));
  geo.setAttribute('aAlpha', new THREE.BufferAttribute(alphas, 1));

  const mat = new THREE.ShaderMaterial({
    uniforms: {
      uTex: { value: assets.procedural.particle },
      uPixelRatio: { value: Math.min(2, window.devicePixelRatio || 1) },
    },
    transparent: true,
    depthWrite: false,
    vertexShader: `
      attribute float aSize;
      attribute float aAlpha;
      uniform float uPixelRatio;
      varying float vAlpha;
      void main() {
        vAlpha = aAlpha;
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        gl_PointSize = clamp(aSize * 320.0 * uPixelRatio / max(0.8, -mv.z), 2.0, 72.0);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform sampler2D uTex;
      varying float vAlpha;
      void main() {
        vec4 s = texture2D(uTex, gl_PointCoord);
        gl_FragColor = vec4(vec3(0.76, 0.84, 0.92), s.a * vAlpha * 0.44);
      }
    `,
  });

  const points = new THREE.Points(geo, mat);
  points.frustumCulled = false;
  points.renderOrder = 3;

  function update(dt, carPos, carFwd, speed) {
    const right = new THREE.Vector3(-carFwd.z, 0, carFwd.x);
    const speedRatio = THREE.MathUtils.clamp(speed / 45.0, 0.15, 1.25);

    for (let i = 0; i < count; i++) {
      const p = pts[i];
      p.life += dt;
      if (p.life >= p.maxLife) {
        const side = i % 2 === 0 ? -1 : 1;
        const spreadX = side * (0.76 + (rnd() - 0.5) * 0.45);
        const backZ = -1.75 - rnd() * 0.65;
        p.x = carPos.x + carFwd.x * backZ + right.x * spreadX;
        p.z = carPos.z + carFwd.z * backZ + right.z * spreadX;
        p.y = 0.08 + rnd() * 0.24;
        const kick = 4.5 + speed * 0.28 + rnd() * 3.5;
        p.vx = -carFwd.x * kick + right.x * side * (0.8 + rnd() * 1.6);
        p.vz = -carFwd.z * kick + right.z * side * (0.8 + rnd() * 1.6);
        p.vy = (1.1 + rnd() * 1.6) * speedRatio;
        p.life = 0;
        p.maxLife = 0.34 + rnd() * 0.48;
      }
      p.vy -= 2.6 * dt;
      p.vx *= 1.0 - dt * 1.8;
      p.vz *= 1.0 - dt * 1.8;
      p.x += p.vx * dt;
      p.y = Math.max(0.05, p.y + p.vy * dt);
      p.z += p.vz * dt;

      const u = p.life / p.maxLife;
      positions[i * 3] = p.x;
      positions[i * 3 + 1] = p.y;
      positions[i * 3 + 2] = p.z;
      sizes[i] = p.size * (0.65 + u * 1.8) * speedRatio;
      alphas[i] = Math.sin(u * Math.PI) * speedRatio;
    }
    geo.attributes.position.needsUpdate = true;
    geo.attributes.aSize.needsUpdate = true;
    geo.attributes.aAlpha.needsUpdate = true;
  }

  return { points, update };
}

function buildMountainPassScenery(curve, assets) {
  const group = new THREE.Group();
  const up = new THREE.Vector3(0, 1, 0);
  const p = new THREE.Vector3();
  const tan = new THREE.Vector3();
  const right = new THREE.Vector3();

  // 1. Metallic Corrugated W-Beam Roadside Guardrails (both sides)
  const railMat = new THREE.MeshStandardMaterial({
    color: 0x87929e,
    map: cloneTex(assets.textures.metal_diff, 40, 1),
    normalMap: cloneTex(assets.textures.metal_nor, 40, 1),
    roughnessMap: cloneTex(assets.textures.metal_rough, 40, 1),
    metalness: 0.84,
    roughness: 0.34,
  });

  for (const side of [-1, 1]) {
    const railPts = [];
    const nPts = 140;
    for (let i = 0; i < nPts; i++) {
      const u = i / nPts;
      curve.getPointAt(u, p);
      curve.getTangentAt(u, tan).normalize();
      right.crossVectors(tan, up).normalize();
      railPts.push(new THREE.Vector3(p.x + right.x * side * 6.55, 0.58, p.z + right.z * side * 6.55));
    }
    const railCurve = new THREE.CatmullRomCurve3(railPts, true);
    const railGeo = new THREE.TubeGeometry(railCurve, 260, 0.14, 16, true);
    const railMesh = new THREE.Mesh(railGeo, railMat);
    group.add(railMesh);
  }

  // 2. Retro-reflective red/amber delineator posts & sweeping amber mountain pass lamps
  const totalLen = curve.getLength();
  const lampCount = Math.floor(totalLen / 26);
  const postMat = new THREE.MeshStandardMaterial({ color: 0x3b424c, metalness: 0.78, roughness: 0.36 });
  const lampHeadMat = new THREE.MeshStandardMaterial({
    color: 0xffdca4,
    emissive: new THREE.Color(0xffaa44),
    emissiveIntensity: 7.5,
    roughness: 0.12,
  });
  const reflectorMat = new THREE.MeshStandardMaterial({
    color: 0xff5a20,
    emissive: new THREE.Color(0xff4410),
    emissiveIntensity: 3.4,
    roughness: 0.2,
  });

  const poleGeo = new THREE.CylinderGeometry(0.08, 0.12, 7.6, 18);
  poleGeo.translate(0, 3.8, 0);
  const armGeo = new THREE.CylinderGeometry(0.055, 0.07, 2.8, 16);
  armGeo.rotateZ(Math.PI / 2);

  for (let i = 0; i < lampCount; i++) {
    const u = i / lampCount;
    const side = i % 2 === 0 ? 1 : -1;
    curve.getPointAt(u, p);
    curve.getTangentAt(u, tan).normalize();
    right.crossVectors(tan, up).normalize();

    const lamp = new THREE.Group();
    lamp.position.set(p.x + right.x * side * 7.25, 0, p.z + right.z * side * 7.25);
    lamp.rotation.y = Math.atan2(right.x * -side, right.z * -side);

    const pole = new THREE.Mesh(poleGeo, postMat);
    const arm = new THREE.Mesh(armGeo, postMat);
    arm.position.set(0, 7.45, 1.35);
    arm.rotation.y = Math.PI / 2;

    const bulb = new THREE.Mesh(new RoundedBoxGeometry(0.42, 0.14, 0.72, 4, 0.03), lampHeadMat);
    bulb.position.set(0, 7.36, 2.55);

    lamp.add(pole, arm, bulb);
    group.add(lamp);
  }

  // Instanced roadside delineator posts every 9m
  const postCount = Math.floor(totalLen / 9) * 2;
  const delinGeo = new THREE.CylinderGeometry(0.042, 0.048, 0.92, 16);
  delinGeo.translate(0, 0.46, 0);
  const delinInst = new THREE.InstancedMesh(delinGeo, postMat, postCount);
  const reflGeo = new THREE.BoxGeometry(0.11, 0.14, 0.11);
  const reflInst = new THREE.InstancedMesh(reflGeo, reflectorMat, postCount);

  const dummy = new THREE.Object3D();
  let idx = 0;
  for (let i = 0; i < postCount / 2; i++) {
    const u = i / (postCount / 2);
    curve.getPointAt(u, p);
    curve.getTangentAt(u, tan).normalize();
    right.crossVectors(tan, up).normalize();
    for (const side of [-1, 1]) {
      const px = p.x + right.x * side * 6.45;
      const pz = p.z + right.z * side * 6.45;
      dummy.position.set(px, 0, pz);
      dummy.rotation.set(0, Math.atan2(tan.x, tan.z), 0);
      dummy.scale.setScalar(1);
      dummy.updateMatrix();
      delinInst.setMatrixAt(idx, dummy.matrix);

      dummy.position.set(px, 0.80, pz);
      dummy.updateMatrix();
      reflInst.setMatrixAt(idx, dummy.matrix);
      idx++;
    }
  }
  delinInst.instanceMatrix.needsUpdate = true;
  reflInst.instanceMatrix.needsUpdate = true;
  group.add(delinInst, reflInst);

  // 3. Sculpted Misty Alpine Terrain Surroundings (keeping a clear flat road corridor!)
  const terrainGeo = new THREE.PlaneGeometry(340, 340, 128, 128);
  terrainGeo.rotateX(-Math.PI / 2);
  const tPos = terrainGeo.attributes.position;

  // Pre-sample road curve for fast distance-to-road corridor clearance
  const roadPts = curve.getSpacedPoints(180);
  for (let i = 0; i < tPos.count; i++) {
    const x = tPos.getX(i);
    const z = tPos.getZ(i);
    let minD2 = 1e9;
    for (let k = 0; k < roadPts.length; k++) {
      const dx = x - roadPts[k].x;
      const dz = z - roadPts[k].z;
      const d2 = dx * dx + dz * dz;
      if (d2 < minD2) minD2 = d2;
    }
    const dist = Math.sqrt(minD2);
    if (dist < 8.4) {
      tPos.setY(i, -0.18);
    } else {
      const rise = THREE.MathUtils.smoothstep(dist, 8.4, 34.0);
      const ridge1 = Math.sin(x * 0.038 + z * 0.029) * 14.5 + Math.cos(x * 0.062 - z * 0.051) * 9.5;
      const ridge2 = Math.abs(Math.sin(x * 0.018 - z * 0.022)) * 22.0;
      const h = -0.18 + rise * (6.5 + Math.max(0, ridge1 + ridge2));
      tPos.setY(i, h);
    }
  }
  terrainGeo.computeVertexNormals();

  const mountainMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0x525e63),
    map: cloneTex(assets.textures.mossy_rock_diff, 46, 46),
    normalMap: cloneTex(assets.textures.mossy_rock_nor, 46, 46),
    normalScale: new THREE.Vector2(2.3, 2.3),
    roughnessMap: cloneTex(assets.textures.mossy_rock_rough, 46, 46),
    roughness: 0.90,
    metalness: 0.04,
  });
  const mountain = new THREE.Mesh(terrainGeo, mountainMat);
  mountain.receiveShadow = true;
  group.add(mountain);

  // 4. Misty Alpine Conifers using feathery alpha-masked pine needle boughs (ZERO primitive cones!)
  const trunkMat = new THREE.MeshStandardMaterial({
    map: cloneTex(assets.textures.bark_diff, 1, 3),
    normalMap: cloneTex(assets.textures.bark_nor, 1, 3),
    roughness: 0.92,
  });
  const pineBoughMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0x3a4e45),
    map: assets.procedural.pineBranch.diff,
    alphaMap: assets.procedural.pineBranch.alpha,
    alphaTest: 0.38,
    side: THREE.DoubleSide,
    roughness: 0.86,
    metalness: 0.02,
  });
  const pineCount = 72;
  const tiers = 4;
  const fronds = 5;
  const trunkGeo = new THREE.CylinderGeometry(0.14, 0.28, 7.6, 18);
  trunkGeo.translate(0, 3.8, 0);
  const boughGeo = new THREE.PlaneGeometry(3.2, 3.2, 3, 3);
  const trunkInst = new THREE.InstancedMesh(trunkGeo, trunkMat, pineCount);
  const boughInst = new THREE.InstancedMesh(boughGeo, pineBoughMat, pineCount * tiers * fronds);

  let seed = 4421;
  const rnd = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);
  let placed = 0;
  let bPlaced = 0;
  for (let i = 0; i < 240 && placed < pineCount; i++) {
    const u = rnd();
    const side = rnd() > 0.5 ? 1 : -1;
    curve.getPointAt(u, p);
    curve.getTangentAt(u, tan).normalize();
    right.crossVectors(tan, up).normalize();
    const offset = 10.8 + rnd() * 20.0;
    const px = p.x + right.x * side * offset;
    const pz = p.z + right.z * side * offset;

    let safe = true;
    for (let k = 0; k < roadPts.length; k += 3) {
      const dx = px - roadPts[k].x;
      const dz = pz - roadPts[k].z;
      if (dx * dx + dz * dz < 96.0) { safe = false; break; }
    }
    if (!safe) continue;

    const sc = 0.9 + rnd() * 0.85;
    const baseYaw = rnd() * Math.PI * 2;
    dummy.position.set(px, -0.2, pz);
    dummy.rotation.set(0, baseYaw, 0);
    dummy.scale.setScalar(sc);
    dummy.updateMatrix();
    trunkInst.setMatrixAt(placed, dummy.matrix);

    for (let t = 0; t < tiers; t++) {
      const tf = t / (tiers - 1);
      const ty = (2.1 + tf * 4.8) * sc;
      const ts = (1.35 - tf * 0.55) * sc;
      for (let f = 0; f < fronds; f++) {
        const ang = baseYaw + (f / fronds) * Math.PI * 2 + t * 0.65;
        dummy.position.set(px + Math.cos(ang) * 0.5 * ts, ty, pz + Math.sin(ang) * 0.5 * ts);
        dummy.rotation.set(0.75 + tf * 0.25, -ang + Math.PI / 2, 0);
        dummy.scale.setScalar(ts);
        dummy.updateMatrix();
        boughInst.setMatrixAt(bPlaced++, dummy.matrix);
      }
    }
    placed++;
  }
  trunkInst.count = placed;
  boughInst.count = bPlaced;
  trunkInst.instanceMatrix.needsUpdate = true;
  boughInst.instanceMatrix.needsUpdate = true;
  group.add(trunkInst, boughInst);

  // 5. Photorealistic Alpine Twilight Sky Dome (while real PMREM HDRI drives all metallic & puddle reflections!)
  const skyDome = new THREE.Mesh(
    new THREE.SphereGeometry(260, 48, 32),
    new THREE.ShaderMaterial({
      side: THREE.BackSide,
      depthWrite: false,
      uniforms: {
        uTime: { value: 0 },
        uDuskMix: { value: 0.0 },
      },
      vertexShader: `
        varying vec3 vDir;
        void main() {
          vDir = normalize(position);
          gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
        }
      `,
      fragmentShader: `
        uniform float uTime;
        uniform float uDuskMix;
        varying vec3 vDir;
        float h21(vec2 p) {
          p = fract(p * vec2(127.1, 311.7));
          p += dot(p, p + 34.12);
          return fract(p.x * p.y);
        }
        float vn(vec2 p) {
          vec2 i = floor(p);
          vec2 f = fract(p);
          f = f * f * (3.0 - 2.0 * f);
          return mix(mix(h21(i), h21(i + vec2(1.0, 0.0)), f.x),
                     mix(h21(i + vec2(0.0, 1.0)), h21(i + vec2(1.0, 1.0)), f.x), f.y);
        }
        void main() {
          float h = clamp(vDir.y, 0.0, 1.0);
          vec3 nightZenith = vec3(0.032, 0.056, 0.11);
          vec3 nightHorizon = vec3(0.11, 0.16, 0.25);
          vec3 duskZenith = vec3(0.08, 0.13, 0.22);
          vec3 duskHorizon = vec3(0.32, 0.26, 0.29);
          vec3 zCol = mix(nightZenith, duskZenith, uDuskMix);
          vec3 hCol = mix(nightHorizon, duskHorizon, uDuskMix);
          vec3 col = mix(hCol, zCol, pow(h, 0.55));
          // Subtle post-sunset amber horizon glow along western pass gap
          float westGlow = pow(max(0.0, dot(normalize(vec3(vDir.x, 0.0, vDir.z)), normalize(vec3(0.75, 0.0, -0.66)))), 3.0);
          col += vec3(0.42, 0.22, 0.12) * westGlow * exp(-h * 5.2) * (0.45 + 0.55 * uDuskMix);
          // Soft stratified twilight alpine clouds
          vec2 cUv = vDir.xz / max(0.14, vDir.y + 0.18) * 1.4 + vec2(uTime * 0.008, 0.0);
          float cl = vn(cUv) * 0.55 + vn(cUv * 2.3 + 4.1) * 0.30 + vn(cUv * 5.1 + 1.7) * 0.15;
          float cloudBand = smoothstep(0.46, 0.78, cl) * smoothstep(0.02, 0.22, h) * smoothstep(0.85, 0.18, h);
          vec3 cloudCol = mix(vec3(0.15, 0.21, 0.31), vec3(0.42, 0.36, 0.40), uDuskMix);
          col = mix(col, cloudCol, cloudBand * 0.65);
          gl_FragColor = vec4(col, 1.0);
        }
      `,
    })
  );
  skyDome.name = 'AlpineSkyDome';
  group.add(skyDome);

  return { group, skyDomeUniforms: skyDome.material.uniforms };
}

const LIVERIES = {
  titanium: { label: 'Liquid Titanium', color: 0xa6b2be, metalness: 0.88, roughness: 0.16 },
  rosso: { label: 'Rosso Corsa', color: 0xb8191e, metalness: 0.58, roughness: 0.18 },
  emerald: { label: 'Emerald Carbon', color: 0x164a3e, metalness: 0.72, roughness: 0.17 },
  sapphire: { label: 'Midnight Sapphire', color: 0x1b3b66, metalness: 0.78, roughness: 0.16 },
};

const CAM_MODES = ['Forza Chase', 'Wheel-Well Action', 'Helicopter Orbit', 'Trackside Pass'];

export function createWorld3Forza(renderer, assets) {
  const scene = new THREE.Scene();
  scene.name = 'World3_ForzaWetMountainPass';

  const camera = new THREE.PerspectiveCamera(50, window.innerWidth / window.innerHeight, 0.12, 320);
  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.enabled = false; // Enabled automatically in Helicopter Orbit manual drag if desired

  const sharedUniforms = { uTime: { value: 0 } };
  const curve = createMountainPassCurve();

  // Planar mirror reflection RenderTarget (0.5x res)
  const reflW = Math.max(320, Math.round(window.innerWidth * 0.5));
  const reflH = Math.max(180, Math.round(window.innerHeight * 0.5));
  const reflectionRT = new THREE.WebGLRenderTarget(reflW, reflH, {
    type: THREE.HalfFloatType,
    depthBuffer: true,
  });
  const mirrorCam = new THREE.PerspectiveCamera();

  const highway = buildWetAsphaltHighway(curve, assets, reflectionRT.texture, sharedUniforms);
  scene.add(highway.mesh);

  const sceneryObj = buildMountainPassScenery(curve, assets);
  scene.add(sceneryObj.group);

  const car = buildGT3Supercar(assets);
  scene.add(car.root);

  const spray = buildRainSprayWake(assets);
  scene.add(spray.points);

  // Dramatic Twilight Lighting
  const moonKey = new THREE.DirectionalLight(0xaad0ff, 2.25);
  moonKey.position.set(-28, 36, 22);
  moonKey.castShadow = true;
  moonKey.shadow.mapSize.set(1024, 1024);
  scene.add(moonKey);

  const warmHorizon = new THREE.DirectionalLight(0xffaa68, 1.15);
  warmHorizon.position.set(34, 14, -28);
  scene.add(warmHorizon);

  const hemi = new THREE.HemisphereLight(0x88b2e2, 0x1e2430, 0.92);
  scene.add(hemi);

  // HDRI switcher: 'night' (modern_buildings_night_1k) or 'dusk' (metro_noord_1k)
  let activeHdriKey = 'night';
  const applyHdri = (key) => {
    activeHdriKey = key === 'dusk' ? 'dusk' : 'night';
    const h = assets.hdris[activeHdriKey];
    scene.environment = h.envMap;
    scene.environmentIntensity = activeHdriKey === 'dusk' ? 1.42 : 1.52;
    scene.background = null; // Clean Alpine Twilight Sky Dome handles horizon cleanly while PMREM drives metallic reflections!
    sceneryObj.skyDomeUniforms.uDuskMix.value = activeHdriKey === 'dusk' ? 1.0 : 0.15;
    const fogHex = activeHdriKey === 'dusk' ? 0x262e3a : 0x0e1622;
    scene.fog = new THREE.FogExp2(fogHex, 0.0064);
    // Use clean overcast sky reflection in puddles so zero bright billboard color spots bleed onto mountain highway!
    highway.uniforms.uSkyMap.value = assets.hdris.dusk.equirect;
    highway.uniforms.uFogCol.value.setHex(fogHex);
    highway.uniforms.uAmbientGain.value = activeHdriKey === 'dusk' ? 1.55 : 1.12;
  };
  applyHdri('night');

  // Subtle falling atmospheric alpine rain streaks catching headlight & pass-lamp light
  const rainCount = 420;
  const rainPos = new Float32Array(rainCount * 6);
  const rainGeo = new THREE.BufferGeometry();
  rainGeo.setAttribute('position', new THREE.BufferAttribute(rainPos, 3));
  const rainMat = new THREE.LineBasicMaterial({
    color: 0xc2d8ee,
    transparent: true,
    opacity: 0.24,
    depthWrite: false,
  });
  const rainLines = new THREE.LineSegments(rainGeo, rainMat);
  rainLines.frustumCulled = false;
  scene.add(rainLines);

  const rainSeeds = Array.from({ length: rainCount }, (_, i) => {
    const a = Math.sin(i * 12.9898) * 43758.5453;
    const b = Math.sin(i * 78.233) * 43758.5453;
    const c = Math.sin(i * 39.425) * 43758.5453;
    return [a - Math.floor(a), b - Math.floor(b), c - Math.floor(c)];
  });

  function updateRain(t) {
    const cx = carPos.x;
    const cz = carPos.z;
    for (let i = 0; i < rainCount; i++) {
      const [rx, ry, rz] = rainSeeds[i];
      const px = cx + (rx - 0.5) * 28.0;
      const pz = cz + (rz - 0.5) * 28.0;
      const py = ((ry * 14.0 - t * 18.0) % 14.0 + 14.0) % 14.0;
      const k = i * 6;
      rainPos[k] = px;
      rainPos[k + 1] = py;
      rainPos[k + 2] = pz;
      rainPos[k + 3] = px + 0.14;
      rainPos[k + 4] = py - 0.68;
      rainPos[k + 5] = pz + 0.08;
    }
    rainGeo.attributes.position.needsUpdate = true;
  }

  // Driving Physics & Autonomous Forza AI Apex-Line State
  let autopilot = true;
  let camMode = 0; // 0: Forza Chase, 1: Wheel-Well Action, 2: Helicopter Orbit, 3: Trackside Pass
  let liveryKey = 'titanium';
  let elapsed = 0;

  let trackU = 0.14;
  let lateralOffset = -0.8;
  let speed = 34.0; // m/s (~122 km/h)
  let carHeading = 0;
  let steerAngle = 0;
  let brakeIntensity = 0;
  let rotorHeat = 0.25;
  let bodyRoll = 0;
  let bodyPitch = 0;
  let wheelSpinAccum = 0;

  const carPos = new THREE.Vector3();
  const carFwd = new THREE.Vector3(0, 0, 1);
  const smoothCamPos = new THREE.Vector3();
  const smoothCamLook = new THREE.Vector3();
  let camInitialized = false;

  // Keyboard input state
  const keys = { w: false, a: false, s: false, d: false, space: false };
  const onKeyDown = (e) => {
    const k = e.key.toLowerCase();
    if (k === 'w' || e.key === 'ArrowUp') { keys.w = true; autopilot = false; }
    if (k === 's' || e.key === 'ArrowDown') { keys.s = true; autopilot = false; }
    if (k === 'a' || e.key === 'ArrowLeft') { keys.a = true; autopilot = false; }
    if (k === 'd' || e.key === 'ArrowRight') { keys.d = true; autopilot = false; }
    if (e.code === 'Space') { keys.space = true; autopilot = false; }
  };
  const onKeyUp = (e) => {
    const k = e.key.toLowerCase();
    if (k === 'w' || e.key === 'ArrowUp') keys.w = false;
    if (k === 's' || e.key === 'ArrowDown') keys.s = false;
    if (k === 'a' || e.key === 'ArrowLeft') keys.a = false;
    if (k === 'd' || e.key === 'ArrowRight') keys.d = false;
    if (e.code === 'Space') keys.space = false;
  };
  window.addEventListener('keydown', onKeyDown);
  window.addEventListener('keyup', onKeyUp);

  // Initialize car cleanly on the spline
  const initPt = curve.getPointAt(trackU);
  const initTan = curve.getTangentAt(trackU).normalize();
  carPos.copy(initPt);
  carFwd.copy(initTan);
  carHeading = Math.atan2(initTan.x, initTan.z);

  const upVec = new THREE.Vector3(0, 1, 0);
  const tmpTanA = new THREE.Vector3();
  const tmpTanB = new THREE.Vector3();
  const tmpPt = new THREE.Vector3();
  const tmpRight = new THREE.Vector3();

  function updatePhysics(dt) {
    const step = Math.min(0.05, Math.max(0.001, dt));

    // Measure upcoming curve curvature for realistic Forza braking & racing-line apex clipping
    curve.getTangentAt(trackU, tmpTanA).normalize();
    curve.getTangentAt((trackU + 0.032) % 1.0, tmpTanB).normalize();
    const cornerCrossY = tmpTanA.z * tmpTanB.x - tmpTanA.x * tmpTanB.z; // + right turn, - left turn
    const curvature = Math.min(1.0, Math.abs(cornerCrossY) * 3.8);

    let throttle = 0;
    let brake = 0;
    let targetSteer = 0;

    if (autopilot) {
      // Racing-line speed target: 60 m/s (~216 km/h) on straights, braking into tight hairpins
      const targetSpeed = THREE.MathUtils.lerp(56.0, 26.0, Math.pow(curvature, 0.72));
      if (speed < targetSpeed - 1.5) {
        throttle = 1.0;
      } else if (speed > targetSpeed + 1.5) {
        brake = THREE.MathUtils.clamp((speed - targetSpeed) / 14.0, 0.25, 1.0);
      } else {
        throttle = 0.45;
      }
      // Smooth apex-clipping lateral offset (-2.4m to +2.4m toward inside of corner)
      const desiredLat = THREE.MathUtils.clamp(cornerCrossY * 6.8, -2.6, 2.6);
      lateralOffset += (desiredLat - lateralOffset) * Math.min(1, step * 2.2);
      targetSteer = THREE.MathUtils.clamp(cornerCrossY * 1.45 + (desiredLat - lateralOffset) * 0.12, -0.44, 0.44);
    } else {
      throttle = keys.w ? 1.0 : 0.0;
      brake = (keys.s || keys.space) ? 1.0 : 0.0;
      const steerInput = (keys.a ? 1 : 0) - (keys.d ? 1 : 0);
      targetSteer = steerInput * 0.38;
      lateralOffset = THREE.MathUtils.clamp(lateralOffset - steerInput * speed * step * 0.26, -4.3, 4.3);
    }

    // Longitudinal acceleration + drag + carbon-ceramic braking
    const accel = throttle * 16.5 - brake * 28.0 - 0.0042 * speed * speed - 0.35;
    speed = THREE.MathUtils.clamp(speed + accel * step, 4.0, 64.0);
    trackU = (trackU + (speed * step) / highway.totalLen) % 1.0;

    curve.getPointAt(trackU, tmpPt);
    curve.getTangentAt(trackU, tmpTanA).normalize();
    tmpRight.crossVectors(tmpTanA, upVec).normalize();

    carPos.set(
      tmpPt.x + tmpRight.x * lateralOffset,
      0.0,
      tmpPt.z + tmpRight.z * lateralOffset
    );
    carFwd.copy(tmpTanA);
    // Slight realistic slip angle into fast corners
    carHeading = Math.atan2(carFwd.x, carFwd.z) + targetSteer * 0.14;

    steerAngle += (targetSteer - steerAngle) * Math.min(1, step * 10.0);
    brakeIntensity += (brake - brakeIntensity) * Math.min(1, step * 12.0);

    // Incandescent carbon-ceramic brake rotor thermal glow model!
    const heatGain = brakeIntensity * (speed / 35.0) * 1.95;
    rotorHeat = THREE.MathUtils.clamp(rotorHeat + (heatGain - rotorHeat * 0.42) * step, 0.08, 1.0);
    car.rotorMat.emissiveIntensity = Math.pow(rotorHeat, 1.45) * 6.8;
    car.rotorMat.emissive.setRGB(1.0, 0.22 + 0.35 * rotorHeat, 0.02);

    // Active double-wishbone chassis suspension pitch & roll
    const targetRoll = THREE.MathUtils.clamp(-steerAngle * (speed / 36.0) * 0.11, -0.068, 0.068);
    const targetPitch = THREE.MathUtils.clamp(brakeIntensity * 0.048 - throttle * 0.022, -0.032, 0.055);
    bodyRoll += (targetRoll - bodyRoll) * Math.min(1, step * 8.5);
    bodyPitch += (targetPitch - bodyPitch) * Math.min(1, step * 9.0);

    // Apply transforms to rigged GT3 supercar
    car.root.position.copy(carPos);
    car.root.rotation.y = carHeading;
    car.chassis.rotation.z = bodyRoll;
    car.chassis.rotation.x = bodyPitch;
    car.chassis.position.y = Math.sin(elapsed * 22.0) * 0.0045;

    // Active Hydraulic DRS Swan-Neck Rear Wing (flattens at high speed, pitches up as airbrake on braking!)
    const targetWingAngle = brakeIntensity > 0.15 ? (0.42 * brakeIntensity) : (speed > 44.0 ? -0.14 : 0.05);
    car.wingFlap.rotation.x += (targetWingAngle - car.wingFlap.rotation.x) * Math.min(1, step * 11.0);

    // Laser-red brake light & pulsing FIA rain light (vibrant unclipped crimson under ACES!)
    car.tailMat.emissiveIntensity = 2.2 + brakeIntensity * 3.4;
    car.tailGlow.intensity = 4.2 + brakeIntensity * 8.5;
    car.rainLightMat.emissiveIntensity = 1.6 + (Math.sin(elapsed * 14.0) > 0 ? 4.2 : 0.6);

    // Spin & front-steer all 4 multi-spoke bronze wheels
    wheelSpinAccum += (speed * step) / 0.355;
    for (const w of car.wheels) {
      w.knuckle.rotation.y = w.isFront ? steerAngle : 0;
      w.spinGroup.rotation.x = wheelSpinAccum;
    }

    // Feed live car transforms & brake state to wet-asphalt reflection shader & rain spray wake
    highway.uniforms.uCarPos.value.copy(carPos);
    highway.uniforms.uCarFwd.value.set(Math.sin(carHeading), 0, Math.cos(carHeading));
    highway.uniforms.uBrake.value = brakeIntensity;

    spray.update(step, carPos, highway.uniforms.uCarFwd.value, speed);
  }

  function updateCamera(dt) {
    const fwd = highway.uniforms.uCarFwd.value;
    const right = new THREE.Vector3(-fwd.z, 0, fwd.x);
    const desiredPos = new THREE.Vector3();
    const desiredLook = new THREE.Vector3();
    let targetFov = 50;

    if (camMode === 0) {
      // 1. Forza Horizon Chase Cam (dynamic speed FOV + subtle corner lead)
      desiredPos.copy(carPos)
        .addScaledVector(fwd, -5.65)
        .addScaledVector(right, steerAngle * 2.1)
        .add(new THREE.Vector3(0, 1.72, 0));
      desiredLook.copy(carPos)
        .addScaledVector(fwd, 5.2)
        .add(new THREE.Vector3(0, 0.78, 0));
      targetFov = 48 + THREE.MathUtils.clamp((speed - 24) * 0.35, 0, 12);
    } else if (camMode === 1) {
      // 2. Low Wheel-Well Action Cam (fender-level spinning bronze wheel + hot ceramic rotor + mirror puddles!)
      desiredPos.copy(carPos)
        .addScaledVector(fwd, -2.55)
        .addScaledVector(right, 2.15)
        .add(new THREE.Vector3(0, 0.62, 0));
      desiredLook.copy(carPos)
        .addScaledVector(fwd, 1.35)
        .add(new THREE.Vector3(0, 0.56, 0));
      targetFov = 44;
    } else if (camMode === 2) {
      // 3. Cinematic Helicopter Orbit
      const ang = elapsed * 0.35;
      desiredPos.copy(carPos).add(new THREE.Vector3(Math.cos(ang) * 9.5, 4.4, Math.sin(ang) * 9.5));
      desiredLook.copy(carPos).add(new THREE.Vector3(0, 0.72, 0));
      targetFov = 42;
    } else {
      // 4. Trackside Apex Pass Cam
      const aheadPt = curve.getPointAt((trackU + 0.035) % 1.0);
      const aheadTan = curve.getTangentAt((trackU + 0.035) % 1.0).normalize();
      const aheadRight = new THREE.Vector3().crossVectors(aheadTan, upVec).normalize();
      desiredPos.copy(aheadPt).addScaledVector(aheadRight, 5.1).add(new THREE.Vector3(0, 1.15, 0));
      desiredLook.copy(carPos).add(new THREE.Vector3(0, 0.68, 0));
      targetFov = 34;
    }

    if (!camInitialized) {
      smoothCamPos.copy(desiredPos);
      smoothCamLook.copy(desiredLook);
      camInitialized = true;
    } else {
      const k = camMode === 3 ? 1.0 : Math.min(1, dt * 7.5);
      smoothCamPos.lerp(desiredPos, k);
      smoothCamLook.lerp(desiredLook, Math.min(1, dt * 11.0));
    }

    camera.position.copy(smoothCamPos);
    camera.lookAt(smoothCamLook);
    camera.fov += (targetFov - camera.fov) * Math.min(1, dt * 5.0);
    camera.updateProjectionMatrix();
  }

  function update(dt) {
    elapsed += dt;
    sharedUniforms.uTime.value = elapsed;
    sceneryObj.skyDomeUniforms.uTime.value = elapsed;
    updatePhysics(dt);
    updateRain(elapsed);
    updateCamera(dt);
  }

  function render() {
    // Pass 1: Planar Mirror Reflection across y = 0 tarmac plane
    mirrorCam.copy(camera);
    mirrorCam.position.y = -camera.position.y;
    const f = new THREE.Vector3();
    camera.getWorldDirection(f);
    f.y = -f.y;
    mirrorCam.up.set(0, 1, 0).applyQuaternion(camera.quaternion);
    mirrorCam.up.x = -mirrorCam.up.x;
    mirrorCam.up.z = -mirrorCam.up.z;
    mirrorCam.lookAt(mirrorCam.position.clone().add(f));
    mirrorCam.updateMatrixWorld();

    highway.mesh.visible = false;
    renderer.toneMappingExposure = activeHdriKey === 'dusk' ? 1.14 : 1.24;
    renderer.setRenderTarget(reflectionRT);
    renderer.render(scene, mirrorCam);
    renderer.setRenderTarget(null);
    highway.mesh.visible = true;

    // Pass 2: Main wet mountain pass render
    renderer.render(scene, camera);
  }

  function resize(w, h) {
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    highway.uniforms.uViewport.value.set(w, h);
    reflectionRT.setSize(Math.max(320, Math.round(w * 0.5)), Math.max(180, Math.round(h * 0.5)));
  }

  return {
    name: 'World 3 — Forza Horizon Wet-Asphalt Mountain Pass',
    scene,
    camera,
    controls,
    update,
    render,
    resize,
    setHdri: applyHdri,
    getHdri: () => activeHdriKey,
    cycleCamera: (idx) => {
      camMode = idx !== undefined ? ((idx % CAM_MODES.length) + CAM_MODES.length) % CAM_MODES.length : (camMode + 1) % CAM_MODES.length;
      camInitialized = false;
      return CAM_MODES[camMode];
    },
    toggleAutopilot: (force) => {
      autopilot = force !== undefined ? !!force : !autopilot;
      return autopilot;
    },
    cycleLivery: () => {
      const order = Object.keys(LIVERIES);
      liveryKey = order[(order.indexOf(liveryKey) + 1) % order.length];
      const lv = LIVERIES[liveryKey];
      car.paintMat.color.setHex(lv.color);
      car.paintMat.metalness = lv.metalness;
      car.paintMat.roughness = lv.roughness;
      return lv.label;
    },
    setHeroPoseForQA: () => {
      // Iconic Forza Horizon rear-3/4 braking action shot showing sculpted Liquid Titanium haunches,
      // spinning 10-spoke bronze forged wheels with glowing orange-hot carbon-ceramic brake rotors,
      // active carbon DRS wing, twin laser-red LED tailbars, rain streaks & mirror wet-asphalt puddles!
      applyHdri('dusk');
      autopilot = true;
      camMode = 0;
      trackU = 0.245;
      lateralOffset = -0.6;
      speed = 38.0;
      brakeIntensity = 0.90;
      rotorHeat = 0.98;
      elapsed = 4.0;
      updatePhysics(0.016);
      updateRain(elapsed);
      for (let k = 0; k < 24; k++) spray.update(0.025, carPos, highway.uniforms.uCarFwd.value, 42.0);
      const fwd = highway.uniforms.uCarFwd.value;
      const right = new THREE.Vector3(-fwd.z, 0, fwd.x);
      camera.fov = 40;
      camera.position.copy(carPos)
        .addScaledVector(fwd, -3.45)
        .addScaledVector(right, 3.65)
        .add(new THREE.Vector3(0, 1.15, 0));
      camera.lookAt(carPos.clone().addScaledVector(fwd, 0.55).add(new THREE.Vector3(0, 0.55, 0)));
      camera.updateProjectionMatrix();
      smoothCamPos.copy(camera.position);
      smoothCamLook.copy(carPos).addScaledVector(fwd, 0.55).add(new THREE.Vector3(0, 0.55, 0));
      camInitialized = true;
    },
    getTelemetry: () => ({
      subtitle: `${autopilot ? 'Forza AI Apex-Line' : 'Manual WASD'} • ${CAM_MODES[camMode]} • ${LIVERIES[liveryKey].label}`,
      metrics: [
        ['SPEED', `${Math.round(speed * 3.6)} KM/H`],
        ['DRS', brakeIntensity > 0.15 ? 'AIRBRAKE' : (speed > 44 ? 'OPEN' : 'LOCKED')],
        ['ROTOR', `${Math.round(240 + rotorHeat * 680)}°C`],
      ],
    }),
  };
}
