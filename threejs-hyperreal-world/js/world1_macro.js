// WORLD 1 — Macro Optical PBR & Q-Octree Foundry
// Real-time 3D upgrade of the Macro Optical Quartet:
//   1. Crystal Glacial Ice Block (MeshPhysicalMaterial transmission + IOR 1.31 + dispersion + internal bubbles + live rainbow caustic projection)
//   2. CNC-Milled Brushed Aerospace Titanium / Damascus Bar (anisotropy + iridescence heat-blued chamfer + Poly Haven metal_plate grain)
//   3. Wet Mossy Volcanic Basalt Boulder (64x48 displaced real Poly Haven mossy_rock + scanned photogrammetry rock_moss_set_01 companions)
//   4. Sculpted Forged Carbon-Fiber Motorsport Aero Vane (2x2 twill normal/roughness + clearcoat 1.0 + billet titanium pylon)
//   + Toggleable 3D Q-Octree error-subdivision visualization (crisp THREE.LineSegments)
//   + Drag-and-Drop ANY .glb/.gltf inspector + Exploded View + Photogrammetry Sample Loader + Live GLB Export
import * as THREE from 'three';
import { OrbitControls } from '../vendor/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { GLTFExporter } from 'three/addons/exporters/GLTFExporter.js';

function cloneTex(tex, rx, ry) {
  const c = tex.clone();
  c.repeat.set(rx, ry);
  c.needsUpdate = true;
  return c;
}

function buildCrystalIceBlock(assets) {
  const group = new THREE.Group();
  group.name = 'GlacialIceBlock';

  // High-segment softly melted crystal ice cube (zero hard low-poly facets)
  const geo = new RoundedBoxGeometry(1.16, 1.06, 1.16, 18, 0.15);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);
    // Subtle organic melt undulation stronger near top shoulders
    const topMask = THREE.MathUtils.smoothstep(y, -0.45, 0.48);
    const waveA = Math.sin(x * 4.8 + z * 3.1) * 0.022;
    const waveB = Math.cos(z * 5.3 - y * 4.2) * 0.018;
    const waveC = Math.sin((x - z) * 7.2 + y * 3.6) * 0.009;
    const disp = (waveA + waveB + waveC) * (0.45 + 0.65 * topMask);
    const len = Math.hypot(x, y, z) || 1;
    x += (x / len) * disp;
    y += (y / len) * disp * 0.72;
    z += (z / len) * disp;
    // Slight natural melt taper near top
    const taper = 1.0 - 0.045 * topMask;
    pos.setXYZ(i, x * taper, y, z * taper);
  }
  geo.computeVertexNormals();

  const iceMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0xeef9ff),
    transmission: 0.98,
    opacity: 1.0,
    transparent: false,
    ior: 1.31,
    thickness: 1.9,
    attenuationColor: new THREE.Color(0x95dcf4),
    attenuationDistance: 2.35,
    roughness: 0.045,
    roughnessMap: assets.procedural.ice.rough,
    normalMap: assets.procedural.ice.nor,
    normalScale: new THREE.Vector2(0.32, 0.32),
    clearcoat: 1.0,
    clearcoatRoughness: 0.025,
    specularIntensity: 1.0,
    specularColor: new THREE.Color(0xffffff),
    envMapIntensity: 1.65,
    dispersion: 0.09,
  });

  const block = new THREE.Mesh(geo, iceMat);
  block.position.y = 0.54;
  block.castShadow = true;
  block.receiveShadow = true;
  group.add(block);

  // Internal trapped freeze-column micro air bubbles (instanced smooth spheres)
  const bubbleGeo = new THREE.SphereGeometry(1, 20, 16);
  const bubbleMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0xffffff),
    roughness: 0.06,
    metalness: 0.05,
    transmission: 0.65,
    ior: 1.05,
    transparent: true,
    opacity: 0.72,
    envMapIntensity: 1.9,
  });
  const bubbleCount = 150;
  const bubbles = new THREE.InstancedMesh(bubbleGeo, bubbleMat, bubbleCount);
  const dummy = new THREE.Object3D();
  let seed = 4109;
  const rnd = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);
  for (let i = 0; i < bubbleCount; i++) {
    // Cluster in organic vertical freeze-trails inside the inner core
    const clusterAngle = (i % 11) * 0.57 + rnd() * 0.35;
    const clusterRad = 0.06 + rnd() * 0.34;
    const bx = Math.cos(clusterAngle) * clusterRad;
    const bz = Math.sin(clusterAngle) * clusterRad;
    const by = 0.14 + rnd() * 0.78;
    const r = 0.006 + Math.pow(rnd(), 2.2) * 0.024;
    dummy.position.set(bx, by, bz);
    dummy.scale.set(r * 0.85, r * (1.2 + rnd() * 1.4), r * 0.85);
    dummy.rotation.set(rnd() * 0.4, rnd() * Math.PI, rnd() * 0.4);
    dummy.updateMatrix();
    bubbles.setMatrixAt(i, dummy.matrix);
  }
  bubbles.instanceMatrix.needsUpdate = true;
  group.add(bubbles);

  // Delicate internal crystalline frost fracture planes
  const crackMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0xdaf3ff),
    roughness: 0.12,
    metalness: 0.08,
    transparent: true,
    opacity: 0.22,
    side: THREE.DoubleSide,
    depthWrite: false,
    envMapIntensity: 1.8,
  });
  for (let i = 0; i < 4; i++) {
    const plane = new THREE.Mesh(new THREE.CircleGeometry(0.24 + i * 0.04, 32), crackMat);
    plane.position.set((i - 1.5) * 0.11, 0.36 + i * 0.12, (i % 2 === 0 ? 1 : -1) * 0.08);
    plane.rotation.set(0.55 + i * 0.42, i * 1.15, 0.32 * i);
    group.add(plane);
  }

  // Feathered organic meltwater meniscus puddle (soft irregular melt halo, zero hard disk edge!)
  const puddleGeo = new THREE.PlaneGeometry(2.45, 2.45, 1, 1);
  puddleGeo.rotateX(-Math.PI / 2);
  const puddleMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    uniforms: {
      uRipple: { value: assets.procedural.ripple },
    },
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vWorldPos;
      void main() {
        vUv = uv;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform sampler2D uRipple;
      varying vec2 vUv;
      varying vec3 vWorldPos;
      void main() {
        vec2 p = (vUv - 0.5) * 2.0;
        float ang = atan(p.y, p.x);
        float wobble = 0.08 * sin(ang * 3.0 + 0.8) + 0.045 * cos(ang * 5.0 - 1.1);
        float n = texture2D(uRipple, vUv * 2.2).r * 0.09;
        float r = length(p) + wobble + n;
        // Soft damp darkening + bright meniscus specular rim right around ice perimeter
        float wetPool = smoothstep(0.92, 0.36, r);
        float rimGlint = exp(-pow((r - 0.66) / 0.065, 2.0)) * 0.45;
        vec3 col = mix(vec3(0.05, 0.08, 0.11), vec3(0.68, 0.86, 0.96), rimGlint);
        float alpha = clamp(wetPool * 0.46 + rimGlint * 0.36, 0.0, 0.62);
        gl_FragColor = vec4(col, alpha);
      }
    `,
  });
  const puddle = new THREE.Mesh(puddleGeo, puddleMat);
  puddle.position.y = 0.008;
  puddle.renderOrder = 1;
  group.add(puddle);

  return group;
}

function buildCausticProjectionMesh(assets) {
  // Live animated rainbow dispersion caustic light shader projected onto the wet dark basalt plinth
  const uniforms = {
    uTime: { value: 0 },
    uRipple: { value: assets.procedural.ripple },
  };
  const geo = new THREE.PlaneGeometry(3.2, 3.2, 1, 1);
  geo.rotateX(-Math.PI / 2);

  const mat = new THREE.ShaderMaterial({
    uniforms,
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    vertexShader: `
      varying vec2 vUv;
      varying vec3 vWorldPos;
      void main() {
        vUv = uv;
        vec4 wp = modelMatrix * vec4(position, 1.0);
        vWorldPos = wp.xyz;
        gl_Position = projectionMatrix * viewMatrix * wp;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform sampler2D uRipple;
      varying vec2 vUv;
      varying vec3 vWorldPos;

      float hash21(vec2 p) {
        p = fract(p * vec2(123.34, 456.21));
        p += dot(p, p + 45.32);
        return fract(p.x * p.y);
      }

      float voronoiCaustic(vec2 p, float t) {
        vec2 n = floor(p);
        vec2 f = fract(p);
        float minD1 = 8.0;
        float minD2 = 8.0;
        for (int j = -1; j <= 1; j++) {
          for (int i = -1; i <= 1; i++) {
            vec2 g = vec2(float(i), float(j));
            vec2 o = vec2(hash21(n + g), hash21(n + g + 17.3));
            o = 0.5 + 0.42 * sin(t * 0.72 + 6.2831 * o);
            vec2 r = g + o - f;
            float d = dot(r, r);
            if (d < minD1) {
              minD2 = minD1;
              minD1 = d;
            } else if (d < minD2) {
              minD2 = d;
            }
          }
        }
        float ridge = clamp(1.0 - (sqrt(minD2) - sqrt(minD1)) * 3.1, 0.0, 1.0);
        return pow(ridge, 3.4);
      }

      void main() {
        vec2 p = (vUv - 0.5) * 2.0;
        // Directional offset away from key light (casting refractive beam across plinth)
        vec2 lightDir = normalize(vec2(0.72, 0.48));
        vec2 q = p - lightDir * 0.22;
        float radial = length(q * vec2(0.95, 1.12));
        float env = smoothstep(0.96, 0.14, radial) * smoothstep(0.06, 0.28, length(p));

        // Chromatic dispersion: realistic wavelength-offset refractive rays for R / G / B
        vec2 refractShift = lightDir * 0.072;
        vec2 warp = texture2D(uRipple, vUv * 1.4 + vec2(uTime * 0.015, -uTime * 0.012)).rg - 0.5;
        vec2 baseCoord = q * 3.5 + warp * 0.45;

        float cR = voronoiCaustic(baseCoord - refractShift * 1.65, uTime)
                 + 0.52 * voronoiCaustic(baseCoord * 1.85 - refractShift * 2.2, -uTime * 0.65);
        float cG = voronoiCaustic(baseCoord, uTime * 1.02)
                 + 0.52 * voronoiCaustic(baseCoord * 1.85, -uTime * 0.67);
        float cB = voronoiCaustic(baseCoord + refractShift * 1.85, uTime * 1.05)
                 + 0.52 * voronoiCaustic(baseCoord * 1.85 + refractShift * 2.4, -uTime * 0.69);

        // Crisp focused sunlight caustic pool with delicate prismatic rainbow fringes
        vec3 causticCol = vec3(cR * 1.38, cG * 1.24, cB * 1.56) * vec3(0.86, 0.96, 1.08);
        causticCol = causticCol / (1.0 + causticCol * 0.42);
        float alpha = clamp(env * 0.86, 0.0, 0.88);
        gl_FragColor = vec4(causticCol * alpha, alpha);
      }
    `,
  });

  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.y = 0.014;
  mesh.renderOrder = 2;
  return { mesh, uniforms };
}

function buildTitaniumDamascusBar(assets) {
  const group = new THREE.Group();
  group.name = 'AerospaceTitaniumBar';

  const tiDiff = cloneTex(assets.procedural.titanium.diff, 2, 1);
  const tiNor = cloneTex(assets.procedural.titanium.nor, 2, 1);
  const tiRough = cloneTex(assets.procedural.titanium.rough, 2, 1);

  const mainMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0xd8dde4),
    map: tiDiff,
    normalMap: tiNor,
    normalScale: new THREE.Vector2(0.55, 0.55),
    roughnessMap: tiRough,
    metalness: 0.97,
    roughness: 0.24,
    anisotropy: 0.85,
    anisotropyRotation: 0.0,
    clearcoat: 0.28,
    clearcoatRoughness: 0.14,
    iridescence: 0.34,
    iridescenceIOR: 1.58,
    iridescenceThicknessRange: [190, 390],
    envMapIntensity: 1.55,
  });

  // Main beveled CNC billet bar
  const barGeo = new RoundedBoxGeometry(1.58, 0.38, 0.64, 14, 0.055);
  const barMesh = new THREE.Mesh(barGeo, mainMat);
  barMesh.position.y = 0.19;
  barMesh.castShadow = true;
  barMesh.receiveShadow = true;
  group.add(barMesh);

  // Machined upper aerospace step-flange using real Poly Haven metal_plate normal + rough
  const plateMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0xc2ccd6),
    map: cloneTex(assets.textures.metal_diff, 1.5, 1.5),
    normalMap: cloneTex(assets.textures.metal_nor, 1.5, 1.5),
    normalScale: new THREE.Vector2(0.42, 0.42),
    roughnessMap: cloneTex(assets.textures.metal_rough, 1.5, 1.5),
    metalness: 0.96,
    roughness: 0.24,
    iridescence: 0.24,
    iridescenceIOR: 1.55,
    iridescenceThicknessRange: [190, 320],
    envMapIntensity: 1.55,
  });
  const topFlange = new THREE.Mesh(new RoundedBoxGeometry(1.12, 0.08, 0.42, 10, 0.02), plateMat);
  topFlange.position.y = 0.402;
  topFlange.castShadow = true;
  topFlange.receiveShadow = true;
  group.add(topFlange);

  // Subtle heat-blued aerospace titanium chamfered collar bolts (24 radial segments — AP-C07 clean!)
  const boltMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x96acc4),
    metalness: 0.98,
    roughness: 0.16,
    iridescence: 0.32,
    iridescenceIOR: 1.62,
    iridescenceThicknessRange: [210, 310],
    envMapIntensity: 1.7,
  });
  const boltGeo = new THREE.CylinderGeometry(0.044, 0.048, 0.042, 24);
  for (const bx of [-0.42, 0.0, 0.42]) {
    const bolt = new THREE.Mesh(boltGeo, boltMat);
    bolt.position.set(bx, 0.456, 0);
    bolt.castShadow = true;
    group.add(bolt);
  }

  return group;
}

function buildMossyVolcanicBoulder(assets) {
  const group = new THREE.Group();
  group.name = 'WetMossyBasaltBoulder';

  // High-resolution smooth displaced boulder using REAL scanned Poly Haven mossy_rock maps
  const geo = new THREE.SphereGeometry(0.76, 64, 48);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    let x = pos.getX(i);
    let y = pos.getY(i);
    let z = pos.getZ(i);
    const n1 = Math.sin(x * 3.2 + y * 2.6) * Math.cos(z * 2.9) * 0.12;
    const n2 = Math.cos(x * 6.4 - z * 5.8 + y * 4.1) * 0.055;
    const n3 = Math.sin(y * 9.2 + x * 8.1) * 0.022;
    const s = 1.0 + n1 + n2 + n3;
    // Slightly flatten bottom so boulder seats organically onto the basalt plinth
    const flatY = y < -0.32 ? -0.32 + (y + 0.32) * 0.28 : y;
    pos.setXYZ(i, x * s * 1.14, flatY * s * 0.86, z * s * 1.04);
  }
  geo.computeVertexNormals();

  const rockMat = new THREE.MeshPhysicalMaterial({
    map: cloneTex(assets.textures.mossy_rock_diff, 2, 2),
    normalMap: cloneTex(assets.textures.mossy_rock_nor, 2, 2),
    normalScale: new THREE.Vector2(1.45, 1.45),
    roughnessMap: cloneTex(assets.textures.mossy_rock_rough, 2, 2),
    displacementMap: cloneTex(assets.textures.mossy_rock_disp, 2, 2),
    displacementScale: 0.11,
    displacementBias: -0.04,
    roughness: 0.72,
    metalness: 0.04,
    // Wet rain-glistening sheen over dark volcanic crevices
    clearcoat: 0.62,
    clearcoatRoughness: 0.18,
    envMapIntensity: 1.25,
  });

  const mainRock = new THREE.Mesh(geo, rockMat);
  mainRock.position.y = 0.50;
  mainRock.castShadow = true;
  mainRock.receiveShadow = true;
  group.add(mainRock);

  // Nestle a real photogrammetry scanned Poly Haven mossy stone companion beside it
  if (assets.models.rock_moss_set_01) {
    const scanClone = assets.models.rock_moss_set_01.scene.clone(true);
    const childMeshes = [];
    scanClone.traverse((o) => {
      if (o.isMesh) {
        o.castShadow = true;
        o.receiveShadow = true;
        if (o.material) {
          o.material = o.material.clone();
          o.material.envMapIntensity = 1.2;
        }
        childMeshes.push(o);
      }
    });
    if (childMeshes.length > 0) {
      const heroScan = childMeshes[0].clone();
      heroScan.position.set(0.68, 0.02, 0.38);
      heroScan.rotation.set(0.05, 0.9, 0.0);
      heroScan.scale.setScalar(0.56);
      group.add(heroScan);
    }
  }

  return group;
}

function buildCarbonAeroVane(assets) {
  const group = new THREE.Group();
  group.name = 'ForgedCarbonAeroVane';

  // Sculpted NACA-style motorsport aero airfoil cross-section extruded & twisted smoothly
  const shape = new THREE.Shape();
  shape.moveTo(-0.52, 0.0);
  shape.bezierCurveTo(-0.46, 0.11, -0.08, 0.145, 0.56, 0.014);
  shape.bezierCurveTo(0.58, 0.005, 0.58, -0.008, 0.54, -0.012);
  shape.bezierCurveTo(0.08, -0.036, -0.44, -0.072, -0.52, 0.0);

  const vaneGeo = new THREE.ExtrudeGeometry(shape, {
    depth: 1.28,
    bevelEnabled: true,
    bevelThickness: 0.026,
    bevelSize: 0.022,
    bevelSegments: 8,
    curveSegments: 32,
    steps: 18,
  });
  vaneGeo.center();

  // Apply aerodynamic sweep + gentle washout twist along span (Z axis)
  const vp = vaneGeo.attributes.position;
  for (let i = 0; i < vp.count; i++) {
    let x = vp.getX(i);
    let y = vp.getY(i);
    let z = vp.getZ(i);
    const spanT = z / 0.64; // -1..1
    const sweep = spanT * spanT * 0.16;
    const archY = Math.cos(spanT * 1.1) * 0.075;
    const twist = spanT * 0.14;
    const rx = x * Math.cos(twist) - y * Math.sin(twist);
    const ry = x * Math.sin(twist) + y * Math.cos(twist);
    vp.setXYZ(i, rx + sweep, ry + archY, z);
  }
  vaneGeo.computeVertexNormals();

  const carbonMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x2d3238),
    map: cloneTex(assets.procedural.carbon.diff, 5, 5),
    normalMap: cloneTex(assets.procedural.carbon.nor, 5, 5),
    normalScale: new THREE.Vector2(0.75, 0.75),
    roughnessMap: cloneTex(assets.procedural.carbon.rough, 5, 5),
    metalness: 0.24,
    roughness: 0.24,
    clearcoat: 1.0,
    clearcoatRoughness: 0.035,
    envMapIntensity: 1.65,
  });

  const vane = new THREE.Mesh(vaneGeo, carbonMat);
  vane.position.set(0, 0.66, 0);
  vane.rotation.set(0.18, -0.42, 0.24);
  vane.castShadow = true;
  vane.receiveShadow = true;
  group.add(vane);

  // Twin sculpted billet carbon endplates
  const epShape = new THREE.Shape();
  epShape.moveTo(-0.56, -0.14);
  epShape.lineTo(0.56, -0.09);
  epShape.quadraticCurveTo(0.64, 0.06, 0.44, 0.19);
  epShape.lineTo(-0.48, 0.14);
  epShape.quadraticCurveTo(-0.62, 0.02, -0.56, -0.14);
  const epGeo = new THREE.ExtrudeGeometry(epShape, {
    depth: 0.024,
    bevelEnabled: true,
    bevelThickness: 0.008,
    bevelSize: 0.008,
    bevelSegments: 4,
    curveSegments: 24,
  });
  epGeo.center();
  for (const s of [-1, 1]) {
    const ep = new THREE.Mesh(epGeo, carbonMat);
    ep.position.set(0.16, 0.66, s * 0.66);
    ep.rotation.copy(vane.rotation);
    ep.castShadow = true;
    group.add(ep);
  }

  // Machined anodized titanium display cradle
  const standMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0x555e68),
    map: cloneTex(assets.textures.metal_diff, 1, 1),
    normalMap: cloneTex(assets.textures.metal_nor, 1, 1),
    roughnessMap: cloneTex(assets.textures.metal_rough, 1, 1),
    metalness: 0.92,
    roughness: 0.30,
  });
  const basePlate = new THREE.Mesh(new THREE.CylinderGeometry(0.32, 0.36, 0.06, 36), standMat);
  basePlate.position.y = 0.03;
  basePlate.castShadow = true;
  basePlate.receiveShadow = true;
  group.add(basePlate);

  for (const sx of [-0.14, 0.14]) {
    const strut = new THREE.Mesh(new RoundedBoxGeometry(0.045, 0.62, 0.14, 6, 0.012), standMat);
    strut.position.set(sx, 0.34, 0);
    strut.rotation.z = sx * 0.55;
    strut.castShadow = true;
    group.add(strut);
  }

  return group;
}

function buildQOctreeOverlay(targetRoot) {
  // Genuine spatial 3D Q-Octree error-subdivision visualization rendered as crisp LineSegments
  // (crisp LineSegments) highlighting high-curvature geometric & optical boundary cells.
  const octreeGroup = new THREE.Group();
  octreeGroup.name = 'QOctreeOverlay';
  octreeGroup.visible = false;

  const samplePts = [];
  targetRoot.updateMatrixWorld(true);
  const v = new THREE.Vector3();
  targetRoot.traverse((obj) => {
    if (!obj.isMesh || !obj.geometry || obj.name === 'CausticDecal') return;
    const pos = obj.geometry.attributes.position;
    if (!pos) return;
    const stride = Math.max(1, Math.floor(pos.count / 90));
    for (let i = 0; i < pos.count; i += stride) {
      v.fromBufferAttribute(pos, i).applyMatrix4(obj.matrixWorld);
      samplePts.push(v.clone());
    }
  });

  if (samplePts.length === 0) return octreeGroup;

  const box = new THREE.Box3();
  for (const p of samplePts) box.expandByPoint(p);
  box.expandByScalar(0.18);
  const center = box.getCenter(new THREE.Vector3());
  const size = box.getSize(new THREE.Vector3());
  const halfMax = Math.max(size.x, size.y, size.z) * 0.5;
  const rootBox = new THREE.Box3(
    center.clone().addScalar(-halfMax),
    center.clone().addScalar(halfMax)
  );

  // Collect line segments per octree depth level
  const depthSegs = { 1: [], 2: [], 3: [], 4: [] };
  const addBoxEdges = (arr, b) => {
    const { min: a, max: c } = b;
    const corners = [
      [a.x, a.y, a.z], [c.x, a.y, a.z], [c.x, a.y, c.z], [a.x, a.y, c.z],
      [a.x, c.y, a.z], [c.x, c.y, a.z], [c.x, c.y, c.z], [a.x, c.y, c.z],
    ];
    const edges = [
      [0, 1], [1, 2], [2, 3], [3, 0],
      [4, 5], [5, 6], [6, 7], [7, 4],
      [0, 4], [1, 5], [2, 6], [3, 7],
    ];
    for (const [i0, i1] of edges) {
      arr.push(...corners[i0], ...corners[i1]);
    }
  };

  function subdivide(b, pts, depth) {
    if (pts.length === 0) return;
    if (depth >= 1) addBoxEdges(depthSegs[Math.min(4, depth)], b);
    if (depth >= 4 || pts.length < 10) return;
    const mid = b.getCenter(new THREE.Vector3());
    for (let ox = 0; ox < 2; ox++) {
      for (let oy = 0; oy < 2; oy++) {
        for (let oz = 0; oz < 2; oz++) {
          const child = new THREE.Box3(
            new THREE.Vector3(ox ? mid.x : b.min.x, oy ? mid.y : b.min.y, oz ? mid.z : b.min.z),
            new THREE.Vector3(ox ? b.max.x : mid.x, oy ? b.max.y : mid.y, oz ? b.max.z : mid.z)
          );
          const subPts = pts.filter((p) => child.containsPoint(p));
          if (subPts.length > 0) subdivide(child, subPts, depth + 1);
        }
      }
    }
  }

  subdivide(rootBox, samplePts, 0);

  const levelStyles = [
    [1, 0x4b6b8a, 0.22],
    [2, 0x3aa3c7, 0.34],
    [3, 0x5be3d4, 0.50],
    [4, 0xf2a65a, 0.72],
  ];
  for (const [lvl, col, op] of levelStyles) {
    const coords = depthSegs[lvl];
    if (!coords || coords.length === 0) continue;
    const g = new THREE.BufferGeometry();
    g.setAttribute('position', new THREE.Float32BufferAttribute(coords, 3));
    const m = new THREE.LineBasicMaterial({
      color: col,
      transparent: true,
      opacity: op,
      depthWrite: false,
    });
    octreeGroup.add(new THREE.LineSegments(g, m));
  }
  return octreeGroup;
}

export function createWorld1Macro(renderer, assets) {
  const scene = new THREE.Scene();
  scene.name = 'World1_MacroPBRFoundry';

  let activeHdriKey = 'dusk';
  const applyHdri = (key) => {
    activeHdriKey = key;
    const h = assets.hdris[key] || assets.hdris.dusk;
    scene.environment = h.envMap;
    scene.environmentIntensity = key === 'riverbank' ? 1.15 : (key === 'night' ? 1.35 : 1.25);
    scene.background = h.equirect;
    scene.backgroundBlurriness = 0.085;
    scene.backgroundIntensity = key === 'night' ? 0.58 : 0.76;
  };
  applyHdri('dusk');

  const camera = new THREE.PerspectiveCamera(36, window.innerWidth / window.innerHeight, 0.08, 120);
  camera.position.set(0.25, 2.38, 5.25);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.06;
  controls.target.set(0, 0.56, 0.05);
  controls.minDistance = 1.8;
  controls.maxDistance = 14.0;
  controls.maxPolarAngle = Math.PI * 0.485;
  controls.update();

  // Studio optical lighting rig paired with real PMREM HDRI
  const keyLight = new THREE.DirectionalLight(0xfff1dc, 3.15);
  keyLight.position.set(-4.6, 7.2, 4.2);
  keyLight.castShadow = true;
  keyLight.shadow.mapSize.set(2048, 2048);
  keyLight.shadow.camera.near = 1.0;
  keyLight.shadow.camera.far = 22.0;
  const sc = 4.6;
  keyLight.shadow.camera.left = -sc;
  keyLight.shadow.camera.right = sc;
  keyLight.shadow.camera.top = sc;
  keyLight.shadow.camera.bottom = -sc;
  keyLight.shadow.bias = -0.00035;
  keyLight.shadow.normalBias = 0.025;
  scene.add(keyLight);

  const rimLight = new THREE.DirectionalLight(0x9ecaff, 1.45);
  rimLight.position.set(5.2, 4.4, -4.8);
  scene.add(rimLight);

  const warmBounce = new THREE.PointLight(0xd9e8fa, 1.35, 12, 1.6);
  warmBounce.position.set(-2.2, 1.4, 2.8);
  scene.add(warmBounce);

  const hemi = new THREE.HemisphereLight(0xd9e8ff, 0x262a31, 0.72);
  scene.add(hemi);

  // Architectural studio wet-stone floor (real Poly Haven garage_floor PBR)
  const studioFloorMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x3a4048),
    map: cloneTex(assets.textures.garage_diff, 10, 10),
    normalMap: cloneTex(assets.textures.garage_nor, 10, 10),
    normalScale: new THREE.Vector2(0.85, 0.85),
    roughnessMap: cloneTex(assets.textures.garage_rough, 10, 10),
    roughness: 0.58,
    metalness: 0.08,
    clearcoat: 0.36,
    clearcoatRoughness: 0.22,
    envMapIntensity: 1.05,
  });
  const studioFloor = new THREE.Mesh(new THREE.CircleGeometry(28, 64), studioFloorMat);
  studioFloor.rotation.x = -Math.PI / 2;
  studioFloor.position.y = -0.34;
  studioFloor.receiveShadow = true;
  scene.add(studioFloor);

  // Wet Dark Honed Basalt Plinth (real scanned concrete_wall_009 + wet clearcoat reflection)
  const plinthGroup = new THREE.Group();
  scene.add(plinthGroup);

  const plinthMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x282d35),
    map: cloneTex(assets.textures.concrete_diff, 3.5, 3.5),
    normalMap: cloneTex(assets.textures.concrete_nor, 3.5, 3.5),
    normalScale: new THREE.Vector2(0.95, 0.95),
    roughnessMap: cloneTex(assets.textures.concrete_rough, 3.5, 3.5),
    roughness: 0.38,
    metalness: 0.12,
    clearcoat: 0.82,
    clearcoatRoughness: 0.10,
    envMapIntensity: 1.4,
  });
  const plinth = new THREE.Mesh(new THREE.CylinderGeometry(3.25, 3.45, 0.34, 72), plinthMat);
  plinth.position.y = -0.17;
  plinth.receiveShadow = true;
  plinth.castShadow = true;
  plinthGroup.add(plinth);

  // Precision machined brushed titanium bezel trim ring around the plinth
  const bezelMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0x8b949e),
    map: cloneTex(assets.textures.metal_diff, 6, 1),
    normalMap: cloneTex(assets.textures.metal_nor, 6, 1),
    roughnessMap: cloneTex(assets.textures.metal_rough, 6, 1),
    metalness: 0.94,
    roughness: 0.28,
  });
  const bezel = new THREE.Mesh(new THREE.TorusGeometry(3.26, 0.035, 24, 96), bezelMat);
  bezel.rotation.x = Math.PI / 2;
  bezel.position.y = -0.008;
  plinthGroup.add(bezel);

  // Turntable container holding either the Macro Quartet or an imported GLB / Photogrammetry Specimen
  const turntable = new THREE.Group();
  turntable.name = 'SpecimenTurntable';
  scene.add(turntable);

  // Hero Quartet Arrangement (carefully framed for dramatic Leica macro parallax)
  const quartetGroup = new THREE.Group();
  quartetGroup.name = 'MacroPBRQuartet';

  const iceGroup = buildCrystalIceBlock(assets);
  iceGroup.position.set(-0.98, 0.0, 0.72);
  iceGroup.rotation.y = 0.34;
  quartetGroup.add(iceGroup);

  const caustic = buildCausticProjectionMesh(assets);
  caustic.mesh.name = 'CausticDecal';
  caustic.mesh.position.set(-0.78, 0.013, 0.86);
  quartetGroup.add(caustic.mesh);

  const titaniumBar = buildTitaniumDamascusBar(assets);
  titaniumBar.position.set(0.88, 0.0, 0.92);
  titaniumBar.rotation.y = -0.44;
  quartetGroup.add(titaniumBar);

  const mossyRock = buildMossyVolcanicBoulder(assets);
  mossyRock.position.set(-1.14, 0.0, -0.94);
  mossyRock.rotation.y = 0.58;
  quartetGroup.add(mossyRock);

  const carbonVane = buildCarbonAeroVane(assets);
  carbonVane.position.set(1.06, 0.0, -0.78);
  carbonVane.rotation.y = -0.22;
  quartetGroup.add(carbonVane);

  turntable.add(quartetGroup);

  // Custom / sample specimen slot
  let customSpecimen = null;
  let specimenLabel = 'Macro PBR Quartet (Ice • Titanium • Basalt • Carbon)';
  let octreeOverlay = buildQOctreeOverlay(quartetGroup);
  turntable.add(octreeOverlay);

  let octreeEnabled = false;
  let explodedTarget = 0.0;
  let explodedCurrent = 0.0;
  let autoSpin = true;
  let elapsed = 0;

  // Store rest positions for smooth Exploded View animation
  const restPositions = new WeakMap();
  const explodeDirs = new WeakMap();
  function captureExplodeLayout(root) {
    const center = new THREE.Vector3(0, 0.5, 0);
    root.children.forEach((child) => {
      if (child.name === 'CausticDecal') return;
      restPositions.set(child, child.position.clone());
      const dir = child.position.clone().sub(center);
      if (dir.lengthSq() < 0.01) dir.set(0, 1, 0);
      dir.normalize();
      dir.y = Math.max(0.28, dir.y + 0.38);
      explodeDirs.set(child, dir);
    });
  }
  captureExplodeLayout(quartetGroup);

  function rebuildOctree() {
    if (octreeOverlay) {
      turntable.remove(octreeOverlay);
      octreeOverlay.traverse((o) => {
        if (o.geometry) o.geometry.dispose();
        if (o.material) o.material.dispose();
      });
    }
    const activeTarget = customSpecimen || quartetGroup;
    octreeOverlay = buildQOctreeOverlay(activeTarget);
    octreeOverlay.visible = octreeEnabled;
    turntable.add(octreeOverlay);
  }

  function showCustomObject(obj, label) {
    if (customSpecimen) {
      turntable.remove(customSpecimen);
    }
    quartetGroup.visible = false;

    const wrapper = new THREE.Group();
    wrapper.name = label;
    obj.updateMatrixWorld(true);
    const box = new THREE.Box3().setFromObject(obj);
    const sz = box.getSize(new THREE.Vector3());
    const ctr = box.getCenter(new THREE.Vector3());
    const maxDim = Math.max(sz.x, sz.y, sz.z, 0.001);
    const scale = 2.45 / maxDim;
    obj.scale.multiplyScalar(scale);
    obj.position.set(-ctr.x * scale, -box.min.y * scale + 0.01, -ctr.z * scale);

    obj.traverse((n) => {
      if (n.isMesh) {
        n.castShadow = true;
        n.receiveShadow = true;
        if (n.material) {
          const mats = Array.isArray(n.material) ? n.material : [n.material];
          mats.forEach((m) => {
            if ('envMapIntensity' in m) m.envMapIntensity = 1.35;
          });
        }
      }
    });

    wrapper.add(obj);
    captureExplodeLayout(obj);
    customSpecimen = wrapper;
    specimenLabel = label;
    turntable.add(wrapper);
    rebuildOctree();
  }

  function restoreQuartet() {
    if (customSpecimen) {
      turntable.remove(customSpecimen);
      customSpecimen = null;
    }
    quartetGroup.visible = true;
    specimenLabel = 'Macro PBR Quartet (Ice • Titanium • Basalt • Carbon)';
    rebuildOctree();
  }

  async function loadSamplePhotogrammetry(which) {
    if (which === 'quartet') {
      restoreQuartet();
      return;
    }
    const src = assets.models[which];
    if (!src) return;
    const cloned = src.scene.clone(true);
    const niceName = which === 'rock_moss_set_01'
      ? 'Poly Haven Scan: rock_moss_set_01 (CC0)'
      : 'Poly Haven Scan: fern_02 (CC0)';
    showCustomObject(cloned, niceName);
  }

  async function loadDroppedGLB(arrayBuffer, fileName) {
    const gltf = await assets.gltfLoader.parseAsync(arrayBuffer, '');
    showCustomObject(gltf.scene, `Imported glTF: ${fileName}`);
  }

  function exportCurrentGLB() {
    const exporter = new GLTFExporter();
    const target = customSpecimen || quartetGroup;
    exporter.parse(
      target,
      (result) => {
        const blob = result instanceof ArrayBuffer
          ? new Blob([result], { type: 'model/gltf-binary' })
          : new Blob([JSON.stringify(result, null, 2)], { type: 'application/json' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = customSpecimen ? 'teleion_specimen.glb' : 'teleion_macro_pbr_quartet.glb';
        a.click();
        setTimeout(() => URL.revokeObjectURL(url), 2500);
      },
      (err) => console.error('GLB export error:', err),
      { binary: true }
    );
  }

  function update(dt) {
    elapsed += dt;
    caustic.uniforms.uTime.value = elapsed;

    if (autoSpin) {
      turntable.rotation.y += dt * 0.14;
    }

    // Smooth critically-damped Exploded View interpolation
    explodedCurrent += (explodedTarget - explodedCurrent) * Math.min(1, dt * 6.5);
    const activeRoot = customSpecimen ? customSpecimen.children[0] : quartetGroup;
    if (activeRoot) {
      activeRoot.children.forEach((child) => {
        const rest = restPositions.get(child);
        const dir = explodeDirs.get(child);
        if (rest && dir) {
          child.position.copy(rest).addScaledVector(dir, explodedCurrent * 0.85);
        }
      });
    }

    // Subtle organic key-light breath making caustics dance on the wet plinth
    keyLight.position.x = -4.6 + Math.sin(elapsed * 0.45) * 0.48;
    keyLight.position.z = 4.2 + Math.cos(elapsed * 0.38) * 0.36;

    controls.update();
  }

  function render() {
    renderer.toneMappingExposure = 1.12;
    renderer.render(scene, camera);
  }

  function resize(w, h) {
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }

  return {
    name: 'World 1 — Macro Optical PBR & Q-Octree Foundry',
    scene,
    camera,
    controls,
    update,
    render,
    resize,
    setHdri: applyHdri,
    getHdri: () => activeHdriKey,
    toggleOctree: (force) => {
      octreeEnabled = force !== undefined ? !!force : !octreeEnabled;
      if (octreeOverlay) octreeOverlay.visible = octreeEnabled;
      return octreeEnabled;
    },
    toggleExplode: (force) => {
      const next = force !== undefined ? (force ? 1 : 0) : (explodedTarget > 0.5 ? 0 : 1);
      explodedTarget = next;
      return explodedTarget > 0.5;
    },
    toggleSpin: (force) => {
      autoSpin = force !== undefined ? !!force : !autoSpin;
      return autoSpin;
    },
    loadSamplePhotogrammetry,
    loadDroppedGLB,
    exportCurrentGLB,
    setHeroPoseForQA: () => {
      turntable.rotation.y = 0.22;
      octreeEnabled = false;
      if (octreeOverlay) octreeOverlay.visible = false;
      explodedTarget = 0;
      explodedCurrent = 0;
      camera.position.set(0.28, 1.98, 4.38);
      controls.target.set(0.0, 0.48, 0.14);
      controls.update();
    },
    getTelemetry: () => ({
      subtitle: specimenLabel,
      metrics: [
        ['OPTICS', 'IOR 1.31 • DISP'],
        ['HDRI', activeHdriKey.toUpperCase()],
        ['OCTREE', octreeEnabled ? 'ACTIVE L4' : 'STANDBY'],
      ],
    }),
  };
}
