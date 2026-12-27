// WORLD 2 — Fernwater Flowing-River Canyon
// Real monbachtal_riverbank_1k.hdr PMREM IBL + volumetric dawn sunbeams + real scanned CC0
// Poly Haven ganges_river_pebbles / mossy_rock / forest_ground_04 / bark_willow + real 3D
// scanned fern_02 (wind-swaying) & rock_moss_set_01 boulders + Fernwater v2 planar-reflection
// GLSL flowing river with Beer-Lambert absorption, Voronoi underwater caustics & obstacle foam
// wakes + Full 3D Rigged & Animated MBT Tank Fording + Articulated MANN-Lite Red Fox on Shore!
import * as THREE from 'three';
import { OrbitControls } from '../vendor/OrbitControls.js';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';

function cloneTex(tex, rx, ry) {
  const c = tex.clone();
  c.repeat.set(rx, ry);
  c.needsUpdate = true;
  return c;
}

// Analytical canyon river geometry shared identically by terrain, water shader, rocks, tank & fox
function riverCenterX(z) {
  return Math.sin(z * 0.13) * 2.15 + Math.cos(z * 0.06) * 0.85;
}

function riverHalfWidth(z) {
  return 3.75 + 0.45 * Math.sin(z * 0.19 + 0.8);
}

function smoothstepJS(e0, e1, x) {
  const t = Math.max(0, Math.min(1, (x - e0) / (e1 - e0)));
  return t * t * (3 - 2 * t);
}

function terrainHeight(x, z) {
  const cx = riverCenterX(z);
  const hw = riverHalfWidth(z);
  const dx = Math.abs(x - cx);
  const u = dx / hw;

  // Riverbed channel dips down to -0.62m at center, smoothly rising onto mossy canyon banks
  const channel = -0.62 * (1.0 - smoothstepJS(0.18, 1.05, u));
  const bankStep = smoothstepJS(0.82, 1.55, u) * 0.88;
  const canyonWall = Math.pow(Math.max(0, dx - hw * 1.15), 1.42) * 0.24;

  // Natural organic terrain undulation (cobbles in bed, terraced banks outside)
  const undul =
    Math.sin(x * 0.45 + z * 0.31) * 0.16 +
    Math.cos(x * 0.92 - z * 0.68) * 0.08 +
    Math.sin(x * 2.1 + z * 1.9) * 0.032;
  const bedDamp = smoothstepJS(0.55, 1.2, u);
  return channel + bankStep + canyonWall + undul * (0.28 + 0.72 * bedDamp);
}

function buildCanyonTerrain(assets, sharedUniforms) {
  const geo = new THREE.PlaneGeometry(46, 54, 176, 192);
  geo.rotateX(-Math.PI / 2);
  const pos = geo.attributes.position;
  for (let i = 0; i < pos.count; i++) {
    const x = pos.getX(i);
    const z = pos.getZ(i);
    pos.setY(i, terrainHeight(x, z));
  }
  geo.computeVertexNormals();

  // Multi-material PBR canyon terrain using REAL Poly Haven forest_ground_04 + ganges_river_pebbles + mossy_rock
  const mat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0x6e785b),
    map: cloneTex(assets.textures.forest_diff, 18, 20),
    normalMap: cloneTex(assets.textures.forest_nor, 18, 20),
    normalScale: new THREE.Vector2(1.45, 1.45),
    roughnessMap: cloneTex(assets.textures.forest_rough, 18, 20),
    roughness: 0.90,
    metalness: 0.02,
    envMapIntensity: 0.92,
  });

  mat.onBeforeCompile = (shader) => {
    shader.uniforms.uPebblesDiff = { value: assets.textures.pebbles_diff };
    shader.uniforms.uMossRockDiff = { value: assets.textures.mossy_rock_diff };
    shader.uniforms.uTime = sharedUniforms.uTime;

    shader.vertexShader =
      `varying vec3 vWPos;\nvarying vec3 vWNorm;\n` +
      shader.vertexShader.replace(
        '#include <begin_vertex>',
        `#include <begin_vertex>
         vWPos = (modelMatrix * vec4(transformed, 1.0)).xyz;
         vWNorm = normalize(mat3(modelMatrix) * objectNormal);`
      );

    shader.fragmentShader =
      `uniform sampler2D uPebblesDiff;\nuniform sampler2D uMossRockDiff;\nuniform float uTime;\nvarying vec3 vWPos;\nvarying vec3 vWNorm;\n` +
      shader.fragmentShader.replace(
        '#include <map_fragment>',
        `#include <map_fragment>
        {
          vec2 pUv = vWPos.xz * 0.48;
          vec2 rUv = vWPos.xz * 0.34;
          vec3 pebCol = texture2D(uPebblesDiff, pUv).rgb * vec3(0.84, 0.85, 0.80);
          vec3 rockCol = texture2D(uMossRockDiff, rUv).rgb * vec3(0.76, 0.82, 0.68);
          // Transition pebbles near waterline (-0.8..+0.42) -> rich mossy forest floor -> crisp rocky slopes
          float shoreMask = 1.0 - smoothstep(-0.08, 0.48, vWPos.y);
          float slopeMask = smoothstep(0.18, 0.58, 1.0 - clamp(vWNorm.y, 0.0, 1.0));
          diffuseColor.rgb = mix(diffuseColor.rgb, pebCol, shoreMask * 0.92);
          diffuseColor.rgb = mix(diffuseColor.rgb, rockCol, slopeMask * 0.86);

          // Rich organic forest moss & pine-duff variation across elevated banks
          float mossNoise = 0.5 + 0.5 * sin(vWPos.x * 0.85 + cos(vWPos.z * 0.72) * 2.1);
          diffuseColor.rgb = mix(diffuseColor.rgb, diffuseColor.rgb * vec3(0.68, 0.86, 0.56), mossNoise * (1.0 - shoreMask) * 0.50);

          // Wet-bank darkening right along the river splash zone (y < 0.28m)
          float wetBand = 1.0 - smoothstep(-0.04, 0.28, vWPos.y);
          diffuseColor.rgb *= mix(1.0, 0.42, wetBand);
        }`
      ).replace(
        '#include <roughnessmap_fragment>',
        `#include <roughnessmap_fragment>
        {
          float wetBandR = 1.0 - smoothstep(-0.04, 0.26, vWPos.y);
          roughnessFactor = mix(roughnessFactor, 0.085, wetBandR * 0.92);
        }`
      );
  };
  mat.customProgramCacheKey = () => 'fernwater_canyon_terrain_v1';

  const mesh = new THREE.Mesh(geo, mat);
  mesh.receiveShadow = true;
  return mesh;
}

function buildFernwaterRiver(assets, sharedUniforms, reflectionTex, boulderUniforms) {
  // High-density water surface plane spanning the river canyon
  const geo = new THREE.PlaneGeometry(16, 48, 128, 256);
  geo.rotateX(-Math.PI / 2);

  const uniforms = {
    uTime: sharedUniforms.uTime,
    uRipple: { value: assets.procedural.ripple },
    uPebblesDiff: { value: assets.textures.pebbles_diff },
    uSkyMap: { value: assets.hdris.riverbank.equirect },
    uReflection: { value: reflectionTex },
    uSunDir: { value: new THREE.Vector3(-0.46, 0.68, -0.56).normalize() },
    uTankPos: { value: new THREE.Vector3(0, 0, 0) },
    uTankFwd: { value: new THREE.Vector2(0, 1) },
    uBoulders: { value: boulderUniforms },
  };

  const mat = new THREE.ShaderMaterial({
    uniforms,
    transparent: true,
    depthWrite: true,
    vertexShader: `
      uniform float uTime;
      uniform vec3 uTankPos;
      varying vec3 vWorldPos;
      varying vec4 vClipPos;

      float riverCenterX(float z) {
        return sin(z * 0.13) * 2.15 + cos(z * 0.06) * 0.85;
      }

      void main() {
        vec3 p = position;
        // Center mesh along river curve for dense vertex resolution right in the stream
        p.x += riverCenterX(p.z);
        vec4 wp = modelMatrix * vec4(p, 1.0);

        // Subtle live surface wave & tank bow-wave swell
        float dTank = length(wp.xz - uTankPos.xz);
        float bowRing = exp(-dTank * 0.42) * sin(dTank * 5.2 - uTime * 7.5) * 0.045;
        float w1 = sin(wp.x * 2.6 + wp.z * 3.1 - uTime * 3.4) * 0.014;
        float w2 = cos(wp.x * 4.4 - wp.z * 2.7 + uTime * 2.9) * 0.009;
        wp.y += w1 + w2 + bowRing;

        vWorldPos = wp.xyz;
        vClipPos = projectionMatrix * viewMatrix * wp;
        gl_Position = vClipPos;
      }
    `,
    fragmentShader: `
      uniform float uTime;
      uniform sampler2D uRipple;
      uniform sampler2D uPebblesDiff;
      uniform sampler2D uSkyMap;
      uniform sampler2D uReflection;
      uniform vec3 uSunDir;
      uniform vec3 uTankPos;
      uniform vec2 uTankFwd;
      uniform vec4 uBoulders[8];

      varying vec3 vWorldPos;
      varying vec4 vClipPos;

      const mat2 ROT = mat2(0.871, 0.49, -0.49, 0.871);

      float riverCenterX(float z) {
        return sin(z * 0.13) * 2.15 + cos(z * 0.06) * 0.85;
      }
      float riverHalfWidth(float z) {
        return 3.75 + 0.45 * sin(z * 0.19 + 0.8);
      }
      float bedHeight(vec2 xz) {
        float cx = riverCenterX(xz.y);
        float hw = riverHalfWidth(xz.y);
        float dx = abs(xz.x - cx);
        float u = dx / hw;
        float channel = -0.62 * (1.0 - smoothstep(0.18, 1.05, u));
        float bankStep = smoothstep(0.82, 1.55, u) * 0.88;
        return channel + bankStep;
      }

      float bump(vec2 p) { return texture2D(uRipple, p / 24.0).x; }
      vec2 grains(vec2 p) { return texture2D(uRipple, p / 24.0).yz - 0.5; }

      float canopyGobo(vec3 p) {
        vec2 uv = p.xz * 0.28 + p.y * vec2(0.32, 0.47);
        float a = bump(uv * 2.4);
        float b = bump(uv * 5.6 + vec2(3.1, 1.7));
        return smoothstep(0.32, 0.72, a * 0.62 + b * 0.38);
      }

      // Dual-phase advected Fernwater v2 ripple normal field
      vec2 domainWaves(vec2 p, float phase) {
        vec2 a = ROT * p;
        vec2 w = grains(a * 4.2) * 0.52 + grains(ROT * a * 8.6) * 0.24 + grains(p * 17.0) * 0.11;
        float k = p.x * 7.8 + p.y * 4.4 + bump(p * 1.8) * 5.2;
        return w + 0.068 * vec2(sin(k + phase), cos(k * 1.53));
      }

      vec2 flowRipple(vec2 p, vec2 vel) {
        float t = uTime * 1.25 + 1.9 * bump(p * 0.22);
        float phA = fract(t);
        float phB = fract(t + 0.5);
        vec2 v = vel * 0.78;
        vec2 sA = domainWaves(p - v * (phA - 0.5), uTime * 1.4);
        vec2 sB = domainWaves(p + vec2(1.73, 2.91) - v * (phB - 0.5), uTime * 1.4);
        return mix(sA, sB, abs(phA * 2.0 - 1.0));
      }

      // Dual-layer animated Voronoi-style caustics
      float causticCells(vec2 v) {
        vec2 z = grains(v * 0.45 + uTime * 0.35);
        vec2 a = grains(v + z * 1.45);
        vec2 b = grains(ROT * v + z * 0.85 + uTime * 0.22);
        return pow(1.0 - min(length(a + b * 0.78) * 1.35, 1.0), 3.8);
      }

      void main() {
        vec2 xz = vWorldPos.xz;
        float bedY = bedHeight(xz);
        float depth = -bedY;
        if (depth < -0.02) discard;

        float shallowEdge = smoothstep(-0.015, 0.08, depth);

        // Streamline velocity following canyon curve (+Z downstream)
        float slopeX = cos(xz.y * 0.13) * 0.13 * 2.15 - sin(xz.y * 0.06) * 0.06 * 0.85;
        vec2 flowVel = normalize(vec2(slopeX, 1.0)) * (1.25 + 0.45 * smoothstep(0.05, 0.55, depth));

        // Obstacle wake & deflection around mid-stream boulders and the fording tank
        float wakeEnergy = 0.0;
        for (int i = 0; i < 8; i++) {
          vec4 b = uBoulders[i];
          if (b.w <= 0.01) continue;
          vec2 rel = xz - b.xy;
          float d = length(rel);
          float r = b.w;
          // Deflect streamlines around rock
          if (d < r * 2.8) {
            vec2 away = rel / max(0.05, d);
            flowVel += away * exp(-d / (r * 1.2)) * 0.65;
          }
          // Aerated foam collar + downstream trailing V-wake
          float collar = exp(-pow((d - r * 0.92) / (r * 0.38), 2.0));
          float down = rel.y;
          float trail = smoothstep(-0.2, 0.3, down) * exp(-down * 0.42) * exp(-abs(rel.x) / (r * 0.72 + max(0.0, down) * 0.24));
          wakeEnergy += collar * 0.85 + trail * 0.78;
        }

        // Fording MBT tank bow wave, track churn & stern wake
        vec2 tRel = xz - uTankPos.xz;
        vec2 tRight = vec2(uTankFwd.y, -uTankFwd.x);
        vec2 tLocal = vec2(dot(tRel, tRight), dot(tRel, uTankFwd));
        float hullBox = max(abs(tLocal.x) - 1.55, abs(tLocal.y) - 2.65);
        float tankCollar = smoothstep(1.35, -0.15, hullBox) * smoothstep(-0.65, 0.12, hullBox);
        float bowV = smoothstep(-0.4, 2.2, tLocal.y) * exp(-abs(abs(tLocal.x) - (1.05 + max(0.0, 2.4 - tLocal.y) * 0.48)) * 1.45) * smoothstep(3.6, 1.2, tLocal.y);
        float treadChurn = exp(-abs(abs(tLocal.x) - 1.18) * 2.2) * smoothstep(2.4, 1.2, tLocal.y) * smoothstep(-4.8, -1.8, tLocal.y);
        float tankWake = clamp(tankCollar * 1.15 + bowV * 1.05 + treadChurn * 1.1, 0.0, 1.6);
        wakeEnergy += tankWake;

        // Water surface normal
        vec2 ripple = flowRipple(xz * 0.95, flowVel);
        float turb = clamp(0.32 + wakeEnergy * 0.85, 0.25, 1.55);
        vec3 N = normalize(vec3(-ripple.x * turb * 0.56, 1.0, -ripple.y * turb * 0.56));
        vec3 V = normalize(cameraPosition - vWorldPos);
        vec3 R = reflect(-V, N);

        float ndv = max(0.0, dot(N, V));
        float fresnel = 0.02037 + 0.97963 * pow(1.0 - ndv, 5.0);

        // Refracted submerged riverbed pebbles + dual-layer animated Voronoi caustics
        vec2 refrUv = (xz + N.xz * min(0.45, depth) * 0.65) * 0.42;
        vec3 pebBed = texture2D(uPebblesDiff, refrUv).rgb * 0.62;
        // Soft underwater contact shadow beneath the fording tank
        float tankShadow = 1.0 - 0.72 * smoothstep(2.6, 1.2, max(abs(tLocal.x) * 1.35, abs(tLocal.y) * 0.75));
        pebBed *= tankShadow;

        float gobo = canopyGobo(vWorldPos);
        float caust = causticCells(xz * 3.1 + ripple * 1.65 - vec2(0.0, uTime * 0.92))
                    + 0.65 * causticCells(xz * 5.2 - ripple * 1.1 - vec2(uTime * 0.35, uTime * 1.45));
        pebBed *= 0.88 + (0.34 + 2.15 * caust) * (0.55 + 0.45 * gobo);

        // Beer-Lambert optical depth absorption toward emerald-teal (#0d3b38)
        vec3 deepWaterCol = vec3(0.032, 0.125, 0.118);
        vec3 transmittance = exp(-vec3(2.25, 0.96, 0.78) * max(0.0, depth) * 1.55);
        vec3 refrCol = mix(deepWaterCol, pebBed, transmittance);

        // Planar mirror reflection + monbachtal_riverbank HDRI sky fallback
        vec2 screenUv = vClipPos.xy / vClipPos.w * 0.5 + 0.5;
        vec2 rUv = vec2(screenUv.x, 1.0 - screenUv.y) + vec2(N.x, -N.z) * 0.11;
        float safeRefl = smoothstep(0.0, 0.09, min(min(rUv.x, rUv.y), min(1.0 - rUv.x, 1.0 - rUv.y)));
        vec3 planarRefl = texture2D(uReflection, clamp(rUv, 0.002, 0.998)).rgb;
        vec2 sphUv = vec2(atan(R.z, R.x) * 0.15915494 + 0.5, asin(clamp(R.y, -1.0, 1.0)) * 0.31830989 + 0.5);
        vec3 hdrSky = texture2D(uSkyMap, sphUv).rgb * 0.85;
        vec3 envRefl = mix(hdrSky, planarRefl, safeRefl * 0.82);

        vec3 col = mix(refrCol, envRefl, clamp(fresnel + 0.06, 0.0, 0.96));

        // Crisp golden sunlight specular sparkle glints
        float spec = pow(max(0.0, dot(R, uSunDir)), 210.0) * (0.42 + 0.58 * gobo);
        col += vec3(2.65, 2.25, 1.65) * spec;

        // Warm golden headlamp reflection shimmer ahead of the fording tank!
        float ahead = smoothstep(1.2, 3.2, tLocal.y) * exp(-max(0.0, tLocal.y - 2.4) * 0.24);
        float beamW = exp(-pow((abs(tLocal.x) - 0.85) / (0.62 + max(0.0, tLocal.y - 2.0) * 0.26), 2.0));
        col += vec3(1.15, 0.88, 0.48) * ahead * beamW * (0.35 + 0.65 * pow(max(0.0, abs(N.x) * 2.2 + abs(N.z)), 1.3)) * 0.42;

        // Silky aerated white foam wakes (boulders, shorelines, and tank bow/treads — zero harsh pixel grit!)
        float bankFoam = smoothstep(0.14, 0.02, depth) * smoothstep(0.0, 0.025, depth) * 0.42;
        float foamNoise1 = bump(xz * 1.65 - vec2(0.0, uTime * 1.9) + ripple * 0.6);
        float foamNoise2 = bump(xz * 3.4 - vec2(0.2, uTime * 3.1));
        float frothPattern = smoothstep(0.22, 0.84, foamNoise1 * 0.65 + foamNoise2 * 0.35);
        float totalFoam = clamp((wakeEnergy * 0.84 + bankFoam) * (0.28 + 0.82 * frothPattern), 0.0, 0.90);
        vec3 foamColor = vec3(0.84, 0.91, 0.92) * (0.64 + 0.36 * gobo);
        col = mix(col, foamColor, totalFoam);

        // Mild aerial canyon valley mist matching scene FogExp2
        float dist = length(cameraPosition - vWorldPos);
        float fogF = 1.0 - exp(-pow(dist * 0.021, 2.0));
        col = mix(col, vec3(0.46, 0.54, 0.48), clamp(fogF, 0.0, 0.78));

        gl_FragColor = vec4(col, shallowEdge);
      }
    `,
  });

  const mesh = new THREE.Mesh(geo, mat);
  mesh.position.y = 0.0;
  mesh.renderOrder = 2;
  return { mesh, uniforms };
}

function buildRiggedMBTTank(assets) {
  // Full 3D Rigged & Animated Next-Gen MBT Tank Fording the River
  const root = new THREE.Group();
  root.name = 'RiggedMBTTank';

  const hullGroup = new THREE.Group();
  hullGroup.name = 'TankHull';
  root.add(hullGroup);

  const armorMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x889674),
    map: cloneTex(assets.textures.concrete_diff, 3, 3),
    normalMap: cloneTex(assets.textures.metal_nor, 3, 3),
    normalScale: new THREE.Vector2(0.58, 0.58),
    roughnessMap: cloneTex(assets.textures.metal_rough, 3, 3),
    metalness: 0.28,
    roughness: 0.56,
    clearcoat: 0.24,
    clearcoatRoughness: 0.34,
    envMapIntensity: 1.25,
  });

  const wetLowerArmorMat = new THREE.MeshPhysicalMaterial({
    color: new THREE.Color(0x525d46),
    map: cloneTex(assets.textures.concrete_diff, 3, 2),
    normalMap: cloneTex(assets.textures.metal_nor, 3, 2),
    normalScale: new THREE.Vector2(0.75, 0.75),
    roughness: 0.16,
    metalness: 0.32,
    clearcoat: 0.86,
    clearcoatRoughness: 0.09,
    envMapIntensity: 1.5,
  });

  const darkSteelMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0x3a4046),
    normalMap: cloneTex(assets.textures.metal_nor, 2, 2),
    roughnessMap: cloneTex(assets.textures.metal_rough, 2, 2),
    metalness: 0.76,
    roughness: 0.38,
  });

  const rubberMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0x1b1c1e),
    roughness: 0.72,
    metalness: 0.08,
  });

  // Main sloped composite lower & upper hull
  const lowerHull = new THREE.Mesh(new RoundedBoxGeometry(2.35, 0.62, 5.1, 8, 0.08), wetLowerArmorMat);
  lowerHull.position.set(0, 0.52, 0);
  lowerHull.castShadow = true;
  lowerHull.receiveShadow = true;
  hullGroup.add(lowerHull);

  const upperDeck = new THREE.Mesh(new RoundedBoxGeometry(2.74, 0.42, 5.35, 8, 0.09), armorMat);
  upperDeck.position.set(0, 0.96, -0.05);
  upperDeck.castShadow = true;
  upperDeck.receiveShadow = true;
  hullGroup.add(upperDeck);

  // Sloped front glacis armor plate integrated cleanly into bow hull
  const glacis = new THREE.Mesh(new RoundedBoxGeometry(2.58, 0.30, 1.08, 6, 0.06), armorMat);
  glacis.position.set(0, 0.84, 2.38);
  glacis.rotation.x = 0.36;
  glacis.castShadow = true;
  glacis.receiveShadow = true;
  hullGroup.add(glacis);

  // Lower front mud-splashed bow plow plate
  const bowPlow = new THREE.Mesh(new RoundedBoxGeometry(2.42, 0.34, 0.58, 4, 0.04), wetLowerArmorMat);
  bowPlow.position.set(0, 0.54, 2.66);
  bowPlow.rotation.x = -0.45;
  hullGroup.add(bowPlow);

  // Armored ballistic side skirts (left & right)
  for (const s of [-1, 1]) {
    const skirt = new THREE.Mesh(new RoundedBoxGeometry(0.14, 0.56, 5.15, 6, 0.03), wetLowerArmorMat);
    skirt.position.set(s * 1.44, 0.72, -0.04);
    skirt.castShadow = true;
    skirt.receiveShadow = true;
    hullGroup.add(skirt);

    // ERA reactive armor tiles along forward skirts
    for (let k = 0; k < 5; k++) {
      const era = new THREE.Mesh(new RoundedBoxGeometry(0.08, 0.34, 0.58, 4, 0.02), armorMat);
      era.position.set(s * 1.52, 0.80, 1.72 - k * 0.66);
      era.castShadow = true;
      hullGroup.add(era);
    }
  }

  // Rear engine louvre grille & twin armored exhaust shrouds
  const grille = new THREE.Mesh(new RoundedBoxGeometry(1.96, 0.14, 1.45, 4, 0.03), darkSteelMat);
  grille.position.set(0, 1.18, -1.78);
  hullGroup.add(grille);

  // Twin warm LED convoy headlamps + additive volumetric mist beams
  const lampLensMat = new THREE.MeshStandardMaterial({
    color: new THREE.Color(0xfff1cc),
    emissive: new THREE.Color(0xffc966),
    emissiveIntensity: 5.5,
    roughness: 0.12,
    metalness: 0.1,
  });
  const coneGeo = new THREE.ConeGeometry(0.95, 5.2, 28, 1, true);
  coneGeo.translate(0, -2.6, 0);
  coneGeo.rotateX(-Math.PI / 2);
  const coneMat = new THREE.MeshBasicMaterial({
    color: new THREE.Color(0xffdca0),
    transparent: true,
    opacity: 0.13,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
  });

  for (const s of [-1, 1]) {
    const housing = new THREE.Mesh(new RoundedBoxGeometry(0.28, 0.20, 0.26, 4, 0.04), darkSteelMat);
    housing.position.set(s * 1.06, 1.04, 2.58);
    hullGroup.add(housing);

    const lens = new THREE.Mesh(new THREE.CylinderGeometry(0.075, 0.075, 0.05, 24), lampLensMat);
    lens.rotation.x = Math.PI / 2;
    lens.position.set(s * 1.06, 1.04, 2.71);
    hullGroup.add(lens);

    const beam = new THREE.Mesh(coneGeo, coneMat);
    beam.position.set(s * 1.06, 1.02, 2.74);
    beam.rotation.x = 0.11;
    hullGroup.add(beam);
  }

  const headLight = new THREE.PointLight(0xffd288, 7.5, 13.5, 1.5);
  headLight.position.set(0, 1.25, 3.6);
  hullGroup.add(headLight);

  // 14 articulated bogie road wheels + drive sprockets + front idlers
  const wheelGeo = new THREE.CylinderGeometry(0.32, 0.32, 0.36, 28);
  wheelGeo.rotateZ(Math.PI / 2);
  const hubGeo = new THREE.CylinderGeometry(0.18, 0.18, 0.40, 24);
  hubGeo.rotateZ(Math.PI / 2);

  const roadWheels = [];
  for (const s of [-1, 1]) {
    for (let i = 0; i < 7; i++) {
      const zPos = -2.04 + i * 0.68;
      const wg = new THREE.Group();
      wg.position.set(s * 1.18, 0.32, zPos);
      const tire = new THREE.Mesh(wheelGeo, rubberMat);
      const hub = new THREE.Mesh(hubGeo, armorMat);
      tire.castShadow = true;
      wg.add(tire, hub);
      root.add(wg);
      roadWheels.push({ group: wg, baseY: 0.32, side: s, localZ: zPos });
    }
    // Front idler + rear sprocket
    for (const zEnd of [-2.48, 2.48]) {
      const spr = new THREE.Mesh(new THREE.CylinderGeometry(0.28, 0.28, 0.38, 24), darkSteelMat);
      spr.rotation.z = Math.PI / 2;
      spr.position.set(s * 1.18, 0.56, zEnd);
      hullGroup.add(spr);
    }
  }

  // Animated scrolling rubber-pad track belt loops (left & right)
  const trackTexL = cloneTex(assets.procedural.track.diff, 1, 9);
  const trackNorL = cloneTex(assets.procedural.track.nor, 1, 9);
  const trackRoughL = cloneTex(assets.procedural.track.rough, 1, 9);
  const trackMat = new THREE.MeshStandardMaterial({
    map: trackTexL,
    normalMap: trackNorL,
    normalScale: new THREE.Vector2(1.4, 1.4),
    roughnessMap: trackRoughL,
    metalness: 0.36,
    roughness: 0.55,
  });

  // Smooth stadium-shaped continuous track belt
  const trackShape = new THREE.Shape();
  trackShape.moveTo(-2.35, 0.02);
  trackShape.lineTo(2.35, 0.02);
  trackShape.quadraticCurveTo(2.74, 0.05, 2.74, 0.56);
  trackShape.quadraticCurveTo(2.72, 0.86, 2.28, 0.88);
  trackShape.lineTo(-2.28, 0.88);
  trackShape.quadraticCurveTo(-2.72, 0.86, -2.74, 0.56);
  trackShape.quadraticCurveTo(-2.74, 0.05, -2.35, 0.02);

  const trackHole = new THREE.Path();
  trackHole.moveTo(-2.26, 0.11);
  trackHole.lineTo(2.26, 0.11);
  trackHole.quadraticCurveTo(2.60, 0.14, 2.60, 0.55);
  trackHole.quadraticCurveTo(2.58, 0.78, 2.22, 0.79);
  trackHole.lineTo(-2.22, 0.79);
  trackHole.quadraticCurveTo(-2.58, 0.78, -2.60, 0.55);
  trackHole.quadraticCurveTo(-2.60, 0.14, -2.26, 0.11);
  trackShape.holes.push(trackHole);

  const trackGeo = new THREE.ExtrudeGeometry(trackShape, {
    depth: 0.46,
    bevelEnabled: true,
    bevelThickness: 0.015,
    bevelSize: 0.015,
    bevelSegments: 3,
    curveSegments: 24,
  });
  trackGeo.rotateY(Math.PI / 2);
  trackGeo.translate(-0.23, 0, 0);

  for (const s of [-1, 1]) {
    const tr = new THREE.Mesh(trackGeo, trackMat);
    tr.position.set(s * 1.18, 0.0, 0.0);
    tr.castShadow = true;
    tr.receiveShadow = true;
    hullGroup.add(tr);
  }

  // Independent scanning turret group
  const turretGroup = new THREE.Group();
  turretGroup.name = 'TankTurret';
  turretGroup.position.set(0, 1.24, 0.08);
  hullGroup.add(turretGroup);

  const turretCore = new THREE.Mesh(new RoundedBoxGeometry(2.08, 0.56, 2.48, 8, 0.09), armorMat);
  turretCore.position.set(0, 0.28, -0.14);
  turretCore.castShadow = true;
  turretCore.receiveShadow = true;
  turretGroup.add(turretCore);

  // Angled composite arrowhead cheek armor (Leopard 2A7 / Abrams-X inspired silhouette)
  for (const s of [-1, 1]) {
    const cheek = new THREE.Mesh(new RoundedBoxGeometry(0.92, 0.52, 1.25, 6, 0.06), armorMat);
    cheek.position.set(s * 0.62, 0.28, 1.05);
    cheek.rotation.y = s * -0.44;
    cheek.castShadow = true;
    turretGroup.add(cheek);

    // 4-tube smoke grenade launcher cluster
    for (let g = 0; g < 4; g++) {
      const tube = new THREE.Mesh(new THREE.CylinderGeometry(0.036, 0.036, 0.24, 18), darkSteelMat);
      tube.rotation.x = 0.72;
      tube.rotation.z = s * -0.35;
      tube.position.set(s * 1.06, 0.42, 0.52 - g * 0.11);
      turretGroup.add(tube);
    }
  }

  // Rear bustle ammunition rack + whip radio antennas
  const bustle = new THREE.Mesh(new RoundedBoxGeometry(1.88, 0.42, 0.92, 6, 0.06), darkSteelMat);
  bustle.position.set(0, 0.34, -1.64);
  bustle.castShadow = true;
  turretGroup.add(bustle);

  for (const sx of [-0.76, 0.76]) {
    const ant = new THREE.Mesh(new THREE.CylinderGeometry(0.008, 0.015, 1.85, 16), darkSteelMat);
    ant.position.set(sx, 1.38, -1.78);
    ant.rotation.x = -0.14;
    turretGroup.add(ant);
  }

  // Commander panoramic CITV optic with coated emerald thermal glass
  const citvBase = new THREE.Mesh(new THREE.CylinderGeometry(0.22, 0.25, 0.34, 24), armorMat);
  citvBase.position.set(-0.52, 0.72, -0.18);
  turretGroup.add(citvBase);
  const citvGlass = new THREE.Mesh(
    new THREE.BoxGeometry(0.24, 0.14, 0.08),
    new THREE.MeshPhysicalMaterial({ color: 0x0b3a2e, metalness: 0.3, roughness: 0.06, clearcoat: 1.0, emissive: 0x0d5c42, emissiveIntensity: 0.45 })
  );
  citvGlass.position.set(-0.52, 0.76, 0.02);
  turretGroup.add(citvGlass);

  // Remote Weapon Station (RWS)
  const rwsBase = new THREE.Mesh(new THREE.CylinderGeometry(0.18, 0.22, 0.24, 20), darkSteelMat);
  rwsBase.position.set(0.56, 0.68, -0.34);
  turretGroup.add(rwsBase);
  const rwsGun = new THREE.Mesh(new THREE.CylinderGeometry(0.022, 0.026, 0.95, 16), darkSteelMat);
  rwsGun.rotation.x = Math.PI / 2;
  rwsGun.position.set(0.56, 0.80, 0.14);
  turretGroup.add(rwsGun);

  // Pitch-stabilized Mantlet + 120mm L/55 Smoothbore Main Barrel
  const mantletGroup = new THREE.Group();
  mantletGroup.name = 'TankMantletBarrel';
  mantletGroup.position.set(0, 0.32, 1.48);
  turretGroup.add(mantletGroup);

  const mantlet = new THREE.Mesh(new RoundedBoxGeometry(0.76, 0.44, 0.56, 6, 0.06), darkSteelMat);
  mantlet.castShadow = true;
  mantletGroup.add(mantlet);

  const barrelMain = new THREE.Mesh(new THREE.CylinderGeometry(0.072, 0.095, 4.45, 28), armorMat);
  barrelMain.rotation.x = Math.PI / 2;
  barrelMain.position.set(0, 0.02, 2.32);
  barrelMain.castShadow = true;
  mantletGroup.add(barrelMain);

  const boreEvac = new THREE.Mesh(new THREE.CylinderGeometry(0.125, 0.125, 0.68, 28), darkSteelMat);
  boreEvac.rotation.x = Math.PI / 2;
  boreEvac.position.set(0, 0.02, 1.95);
  boreEvac.castShadow = true;
  mantletGroup.add(boreEvac);

  const muzzleTip = new THREE.Mesh(new THREE.CylinderGeometry(0.088, 0.082, 0.22, 28), darkSteelMat);
  muzzleTip.rotation.x = Math.PI / 2;
  muzzleTip.position.set(0, 0.02, 4.52);
  mantletGroup.add(muzzleTip);

  return {
    root,
    hullGroup,
    turretGroup,
    mantletGroup,
    roadWheels,
    trackTextures: [trackTexL, trackNorL, trackRoughL],
  };
}

function buildTankSplashParticles(assets) {
  const count = 340;
  const positions = new Float32Array(count * 3);
  const sizes = new Float32Array(count);
  const alphas = new Float32Array(count);

  const particles = [];
  let seed = 8821;
  const rnd = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);

  for (let i = 0; i < count; i++) {
    particles.push({
      x: 0, y: -10, z: 0,
      vx: 0, vy: 0, vz: 0,
      life: rnd(),
      maxLife: 0.55 + rnd() * 0.75,
      size: 0.24 + rnd() * 0.55,
      isBow: i < 160,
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
        gl_PointSize = clamp(aSize * 78.0 * uPixelRatio / max(0.6, -mv.z), 1.5, 11.0);
        gl_Position = projectionMatrix * mv;
      }
    `,
    fragmentShader: `
      uniform sampler2D uTex;
      varying float vAlpha;
      void main() {
        vec4 s = texture2D(uTex, gl_PointCoord);
        gl_FragColor = vec4(vec3(0.90, 0.96, 0.98), s.a * vAlpha * 0.44);
      }
    `,
  });

  const points = new THREE.Points(geo, mat);
  points.frustumCulled = false;
  points.renderOrder = 4;

  function respawn(p, tankPos, tankFwd, tankRight) {
    const side = rnd() > 0.5 ? 1 : -1;
    if (p.isBow) {
      const fOff = 2.05 + (rnd() - 0.5) * 0.6;
      const rOff = side * (0.9 + rnd() * 0.65);
      p.x = tankPos.x + tankFwd.x * fOff + tankRight.x * rOff;
      p.z = tankPos.z + tankFwd.z * fOff + tankRight.z * rOff;
      p.y = 0.04 + rnd() * 0.14;
      p.vx = tankRight.x * side * (1.2 + rnd() * 1.45) + tankFwd.x * (0.6 + rnd() * 0.8);
      p.vz = tankRight.z * side * (1.2 + rnd() * 1.45) + tankFwd.z * (0.6 + rnd() * 0.8);
      p.vy = 1.25 + rnd() * 1.35;
    } else {
      const fOff = (rnd() - 0.55) * 4.4;
      const rOff = side * (1.25 + rnd() * 0.25);
      p.x = tankPos.x + tankFwd.x * fOff + tankRight.x * rOff;
      p.z = tankPos.z + tankFwd.z * fOff + tankRight.z * rOff;
      p.y = 0.02 + rnd() * 0.18;
      p.vx = tankRight.x * side * (0.65 + rnd() * 0.9) - tankFwd.x * (0.8 + rnd() * 0.8);
      p.vz = tankRight.z * side * (0.65 + rnd() * 0.9) - tankFwd.z * (0.8 + rnd() * 0.8);
      p.vy = 0.85 + rnd() * 1.1;
    }
    p.life = 0;
    p.maxLife = 0.52 + rnd() * 0.65;
  }

  function update(dt, tankPos, tankFwd) {
    const tankRight = new THREE.Vector3(tankFwd.z, 0, -tankFwd.x);
    for (let i = 0; i < count; i++) {
      const p = particles[i];
      p.life += dt;
      if (p.life >= p.maxLife || p.y < -0.25) {
        respawn(p, tankPos, tankFwd, tankRight);
      }
      p.vy -= 4.8 * dt;
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      p.z += p.vz * dt;

      const u = p.life / p.maxLife;
      const fade = Math.sin(u * Math.PI);
      positions[i * 3] = p.x;
      positions[i * 3 + 1] = Math.max(0.01, p.y);
      positions[i * 3 + 2] = p.z;
      sizes[i] = p.size * (0.6 + u * 1.15);
      alphas[i] = fade;
    }
    geo.attributes.position.needsUpdate = true;
    geo.attributes.aSize.needsUpdate = true;
    geo.attributes.aAlpha.needsUpdate = true;
  }

  return { points, update };
}

function buildArticulatedRedFox(assets) {
  // Smooth high-segment articulated MANN-Lite Red Fox with fibrous russet fur PBR maps
  const root = new THREE.Group();
  root.name = 'ArticulatedRedFox';

  const furOrange = new THREE.MeshStandardMaterial({
    color: 0xd9a87a,
    map: cloneTex(assets.procedural.fur.diff, 2, 2),
    normalMap: cloneTex(assets.procedural.fur.nor, 2, 2),
    normalScale: new THREE.Vector2(1.25, 1.25),
    roughnessMap: cloneTex(assets.procedural.fur.rough, 2, 2),
    roughness: 0.88,
    metalness: 0.02,
  });
  const furCream = new THREE.MeshStandardMaterial({
    color: 0xddd0bc,
    normalMap: cloneTex(assets.procedural.fur.nor, 2, 2),
    normalScale: new THREE.Vector2(0.65, 0.65),
    roughness: 0.88,
    metalness: 0.01,
  });
  const furDark = new THREE.MeshStandardMaterial({
    color: 0x26211e,
    normalMap: cloneTex(assets.procedural.fur.nor, 2, 2),
    roughness: 0.78,
    metalness: 0.03,
  });
  const eyeMat = new THREE.MeshPhysicalMaterial({
    color: 0x120c08,
    roughness: 0.04,
    clearcoat: 1.0,
    envMapIntensity: 1.8,
  });

  const bodyGroup = new THREE.Group();
  bodyGroup.position.y = 0.44;
  root.add(bodyGroup);

  // Smooth sculpted torso (chest + waist + pelvis using high-segment spheres/capsules)
  const chest = new THREE.Mesh(new THREE.SphereGeometry(0.175, 28, 20), furOrange);
  chest.scale.set(0.86, 0.96, 1.38);
  chest.position.set(0, 0.01, 0.16);
  chest.castShadow = true;
  bodyGroup.add(chest);

  const bib = new THREE.Mesh(new THREE.SphereGeometry(0.135, 24, 18), furCream);
  bib.scale.set(0.76, 0.86, 1.12);
  bib.position.set(0, -0.04, 0.24);
  bodyGroup.add(bib);

  const spineMid = new THREE.Mesh(new THREE.CylinderGeometry(0.132, 0.145, 0.42, 24), furOrange);
  spineMid.rotation.x = Math.PI / 2;
  spineMid.position.set(0, 0.01, -0.02);
  spineMid.castShadow = true;
  bodyGroup.add(spineMid);

  const pelvis = new THREE.Mesh(new THREE.SphereGeometry(0.155, 24, 18), furOrange);
  pelvis.scale.set(0.84, 0.92, 1.24);
  pelvis.position.set(0, 0.0, -0.22);
  pelvis.castShadow = true;
  bodyGroup.add(pelvis);

  // Articulated Neck & Alert Fox Head
  const headPivot = new THREE.Group();
  headPivot.position.set(0, 0.10, 0.34);
  bodyGroup.add(headPivot);

  const neck = new THREE.Mesh(new THREE.CylinderGeometry(0.085, 0.115, 0.22, 20), furOrange);
  neck.rotation.x = 0.52;
  neck.position.set(0, 0.06, 0.06);
  headPivot.add(neck);

  const cranium = new THREE.Mesh(new THREE.SphereGeometry(0.115, 24, 20), furOrange);
  cranium.scale.set(0.95, 0.88, 1.14);
  cranium.position.set(0, 0.14, 0.15);
  cranium.castShadow = true;
  headPivot.add(cranium);

  const muzzle = new THREE.Mesh(new THREE.ConeGeometry(0.062, 0.21, 20), furOrange);
  muzzle.rotation.x = Math.PI / 2 + 0.14;
  muzzle.position.set(0, 0.11, 0.29);
  headPivot.add(muzzle);

  const cheekL = new THREE.Mesh(new THREE.SphereGeometry(0.068, 20, 16), furCream);
  cheekL.scale.set(0.9, 0.65, 1.2);
  cheekL.position.set(0, 0.09, 0.22);
  headPivot.add(cheekL);

  const nose = new THREE.Mesh(new THREE.SphereGeometry(0.019, 16, 12), furDark);
  nose.position.set(0, 0.095, 0.39);
  headPivot.add(nose);

  for (const s of [-1, 1]) {
    const ear = new THREE.Mesh(new THREE.ConeGeometry(0.042, 0.14, 18), furOrange);
    ear.position.set(s * 0.068, 0.26, 0.12);
    ear.rotation.z = s * -0.18;
    ear.rotation.x = 0.15;
    headPivot.add(ear);

    const earTip = new THREE.Mesh(new THREE.ConeGeometry(0.025, 0.065, 16), furDark);
    earTip.position.set(s * 0.075, 0.305, 0.125);
    earTip.rotation.z = s * -0.18;
    headPivot.add(earTip);

    const eye = new THREE.Mesh(new THREE.SphereGeometry(0.016, 16, 12), eyeMat);
    eye.position.set(s * 0.056, 0.165, 0.22);
    headPivot.add(eye);
  }

  // Multi-segment lush bushy tail with iconic white tip
  const tailBase = new THREE.Group();
  tailBase.position.set(0, 0.02, -0.35);
  bodyGroup.add(tailBase);

  const tailSeg1 = new THREE.Mesh(new THREE.SphereGeometry(0.095, 22, 16), furOrange);
  tailSeg1.scale.set(0.88, 0.92, 2.35);
  tailSeg1.position.set(0, -0.04, -0.18);
  tailSeg1.rotation.x = -0.22;
  tailSeg1.castShadow = true;
  tailBase.add(tailSeg1);

  const tailTip = new THREE.Mesh(new THREE.ConeGeometry(0.078, 0.24, 20), furCream);
  tailTip.rotation.x = -Math.PI / 2 - 0.16;
  tailTip.position.set(0, -0.09, -0.44);
  tailTip.castShadow = true;
  tailBase.add(tailTip);

  // 4 Articulated Legs (upper + knee/lower + dark sock paw)
  const legs = [];
  const legSpecs = [
    { x: -0.095, z: 0.20, phase: 0.0, isFront: true },
    { x: 0.095, z: 0.20, phase: Math.PI, isFront: true },
    { x: -0.095, z: -0.22, phase: Math.PI, isFront: false },
    { x: 0.095, z: -0.22, phase: 0.0, isFront: false },
  ];
  for (const spec of legSpecs) {
    const hip = new THREE.Group();
    hip.position.set(spec.x, -0.04, spec.z);
    bodyGroup.add(hip);

    const upper = new THREE.Mesh(new THREE.CylinderGeometry(0.044, 0.034, 0.22, 18), furOrange);
    upper.position.y = -0.10;
    upper.castShadow = true;
    hip.add(upper);

    const knee = new THREE.Group();
    knee.position.y = -0.20;
    hip.add(knee);

    const lower = new THREE.Mesh(new THREE.CylinderGeometry(0.030, 0.024, 0.22, 18), furDark);
    lower.position.y = -0.10;
    lower.castShadow = true;
    knee.add(lower);

    const paw = new THREE.Mesh(new THREE.SphereGeometry(0.032, 16, 12), furDark);
    paw.scale.set(0.95, 0.65, 1.35);
    paw.position.set(0, -0.21, 0.02);
    knee.add(paw);

    legs.push({ hip, knee, phase: spec.phase, isFront: spec.isFront });
  }

  root.scale.setScalar(1.25);

  function update(t, tankPos) {
    // Trot smoothly back and forth along the sunlit opposite mossy boulder bank
    const patrol = Math.sin(t * 0.28);
    const velSign = Math.cos(t * 0.28);
    const speedMag = Math.abs(velSign);
    const z = -1.2 + patrol * 4.4;
    const x = riverCenterX(z) + riverHalfWidth(z) + 1.05 + Math.sin(z * 0.4) * 0.32;
    const y = terrainHeight(x, z);

    root.position.set(x, y, z);
    const targetHeading = velSign >= 0 ? 0.08 : Math.PI - 0.08;
    root.rotation.y = targetHeading;

    // Phase-locked diagonal trot stride (MANN-Lite style locomotion)
    const stride = t * 6.8;
    const activeAmp = 0.14 + 0.34 * speedMag;
    for (const leg of legs) {
      const ph = stride + leg.phase;
      leg.hip.rotation.x = Math.sin(ph) * activeAmp;
      leg.knee.rotation.x = Math.max(0, -Math.cos(ph)) * activeAmp * 1.15 * (leg.isFront ? 1 : -0.8);
    }

    bodyGroup.position.y = 0.44 + Math.abs(Math.sin(stride)) * 0.028 * speedMag;
    tailBase.rotation.y = Math.sin(t * 3.2) * 0.26;
    tailBase.rotation.x = -0.12 + Math.cos(t * 2.4) * 0.08;

    // Turn head curiously toward the fording tank across the water!
    const toTank = new THREE.Vector3().subVectors(tankPos, root.position);
    const worldAngle = Math.atan2(toTank.x, toTank.z);
    let relHead = worldAngle - root.rotation.y;
    while (relHead > Math.PI) relHead -= Math.PI * 2;
    while (relHead < -Math.PI) relHead += Math.PI * 2;
    headPivot.rotation.y = THREE.MathUtils.clamp(relHead, -0.88, 0.88);
  }

  return { root, update };
}

function buildForestConifers(assets) {
  // Organic multi-tiered pine/spruce conifers using high-frequency alpha-masked pine needle boughs
  // (ZERO primitive solid cones!) + real scanned CC0 Poly Haven bark_willow trunks.
  const group = new THREE.Group();
  const trunkMat = new THREE.MeshStandardMaterial({
    map: cloneTex(assets.textures.bark_diff, 1, 5),
    normalMap: cloneTex(assets.textures.bark_nor, 1, 5),
    normalScale: new THREE.Vector2(1.35, 1.35),
    roughness: 0.90,
    metalness: 0.02,
  });
  const boughMat = new THREE.MeshStandardMaterial({
    map: assets.procedural.pineBranch.diff,
    alphaMap: assets.procedural.pineBranch.alpha,
    alphaTest: 0.44,
    alphaToCoverage: true,
    side: THREE.DoubleSide,
    roughness: 0.80,
    metalness: 0.02,
    envMapIntensity: 0.85,
  });

  const trunkGeo = new THREE.CylinderGeometry(0.11, 0.26, 9.2, 20);
  trunkGeo.translate(0, 4.6, 0);

  // Curved organic bough card geometry (gently arched downward like real spruce branches)
  const boughGeo = new THREE.PlaneGeometry(2.8, 2.8, 4, 4);
  const bp = boughGeo.attributes.position;
  for (let i = 0; i < bp.count; i++) {
    const x = bp.getX(i);
    const y = bp.getY(i);
    const droop = -0.28 * ((x * x + (y + 1.4) * (y + 1.4)) / 4.2);
    bp.setZ(i, droop);
  }
  boughGeo.computeVertexNormals();

  let seed = 3191;
  const rnd = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);

  // Place conifers strictly along elevated left & right mossy canyon banks (never blocking the upstream river channel!)
  const treeCount = 46;
  const tiersPerTree = 5;
  const frondsPerTier = 6;
  const totalBoughs = treeCount * tiersPerTree * frondsPerTier;

  const trunkInst = new THREE.InstancedMesh(trunkGeo, trunkMat, treeCount);
  trunkInst.castShadow = true;
  trunkInst.receiveShadow = true;
  const boughInst = new THREE.InstancedMesh(boughGeo, boughMat, totalBoughs);
  boughInst.castShadow = true;
  boughInst.receiveShadow = true;

  const dummy = new THREE.Object3D();
  let bIdx = 0;

  for (let i = 0; i < treeCount; i++) {
    const side = i % 2 === 0 ? -1 : 1;
    const z = -23 + (i / treeCount) * 45 + (rnd() - 0.5) * 1.8;
    const offset = riverHalfWidth(z) + 2.8 + rnd() * 9.5;
    const x = riverCenterX(z) + side * offset;
    const sc = 0.90 + rnd() * 0.65;
    const y = terrainHeight(x, z) - 0.35;
    const baseYaw = rnd() * Math.PI * 2;

    dummy.position.set(x, y, z);
    dummy.rotation.set((rnd() - 0.5) * 0.06, baseYaw, (rnd() - 0.5) * 0.06);
    dummy.scale.set(sc, sc * (0.95 + rnd() * 0.25), sc);
    dummy.updateMatrix();
    trunkInst.setMatrixAt(i, dummy.matrix);

    for (let t = 0; t < tiersPerTree; t++) {
      const tf = t / (tiersPerTree - 1); // 0 = lower canopy -> 1 = crown
      const tierY = y + (2.4 + tf * 5.8) * sc;
      const tierScale = (1.42 - tf * 0.68) * sc;
      for (let f = 0; f < frondsPerTier; f++) {
        const ang = baseYaw + (f / frondsPerTier) * Math.PI * 2 + t * 0.58 + (rnd() - 0.5) * 0.25;
        const rad = 0.55 * tierScale;
        dummy.position.set(x + Math.cos(ang) * rad, tierY, z + Math.sin(ang) * rad);
        dummy.rotation.set(0.72 + tf * 0.28 + (rnd() - 0.5) * 0.14, -ang + Math.PI / 2, (rnd() - 0.5) * 0.18);
        dummy.scale.setScalar(tierScale);
        dummy.updateMatrix();
        boughInst.setMatrixAt(bIdx++, dummy.matrix);
      }
    }
  }
  trunkInst.instanceMatrix.needsUpdate = true;
  boughInst.instanceMatrix.needsUpdate = true;
  group.add(trunkInst, boughInst);
  return group;
}

function buildVolumetricSunbeams() {
  const group = new THREE.Group();
  const beamGeo = new THREE.PlaneGeometry(3.4, 18.0);
  const beamMat = new THREE.ShaderMaterial({
    transparent: true,
    depthWrite: false,
    blending: THREE.AdditiveBlending,
    side: THREE.DoubleSide,
    uniforms: { uTime: { value: 0 } },
    vertexShader: `
      varying vec2 vUv;
      void main() {
        vUv = uv;
        gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0);
      }
    `,
    fragmentShader: `
      uniform float uTime;
      varying vec2 vUv;
      void main() {
        float edge = sin(vUv.x * 3.14159);
        float vertical = smoothstep(0.0, 0.35, vUv.y) * smoothstep(1.0, 0.15, vUv.y);
        float shimmer = 0.82 + 0.18 * sin(uTime * 0.55 + vUv.x * 9.0);
        float a = pow(edge, 2.2) * vertical * shimmer * 0.095;
        gl_FragColor = vec4(vec3(1.0, 0.89, 0.68) * a, a);
      }
    `,
  });

  const placements = [
    [-4.5, 6.4, -7.2, -0.44, 0.32],
    [-2.0, 6.8, -2.5, -0.42, 0.18],
    [-3.2, 6.2, 3.6, -0.46, 0.28],
    [1.6, 6.6, -10.5, -0.40, 0.12],
  ];
  for (const [x, y, z, rz, ry] of placements) {
    const m = new THREE.Mesh(beamGeo, beamMat);
    m.position.set(x, y, z);
    m.rotation.set(0.12, ry, rz);
    m.renderOrder = 5;
    group.add(m);
  }
  return { group, uniforms: beamMat.uniforms };
}

export function createWorld2Fernwater(renderer, assets) {
  const scene = new THREE.Scene();
  scene.name = 'World2_FernwaterCanyon';

  const hdr = assets.hdris.riverbank;
  scene.environment = hdr.envMap;
  scene.environmentIntensity = 0.98;
  scene.background = hdr.equirect;
  scene.backgroundBlurriness = 0.0;
  scene.backgroundIntensity = 0.86;
  scene.fog = new THREE.FogExp2(0x6e8474, 0.019);

  const camera = new THREE.PerspectiveCamera(42, window.innerWidth / window.innerHeight, 0.12, 180);
  camera.position.set(-5.6, 3.15, 9.8);

  const controls = new OrbitControls(camera, renderer.domElement);
  controls.enableDamping = true;
  controls.dampingFactor = 0.06;
  controls.target.set(0.65, 0.95, 0.2);
  controls.minDistance = 3.2;
  controls.maxDistance = 26.0;
  controls.maxPolarAngle = Math.PI * 0.485;
  controls.update();

  // Golden morning canyon sun raking cleanly across river rapids, mossy rock banks & tank armor
  const sun = new THREE.DirectionalLight(0xffebc8, 3.65);
  sun.position.set(-7.5, 19.5, 11.5);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  sun.shadow.camera.near = 2;
  sun.shadow.camera.far = 52;
  const sc = 17;
  sun.shadow.camera.left = -sc;
  sun.shadow.camera.right = sc;
  sun.shadow.camera.top = sc;
  sun.shadow.camera.bottom = -sc;
  sun.shadow.bias = -0.0004;
  sun.shadow.normalBias = 0.035;
  scene.add(sun);

  const hemi = new THREE.HemisphereLight(0xc8e8f8, 0x45523b, 0.92);
  scene.add(hemi);

  const sharedUniforms = { uTime: { value: 0 } };

  // 1. Canyon Terrain (real scanned Poly Haven pebbles + forest ground + mossy rock)
  const terrain = buildCanyonTerrain(assets, sharedUniforms);
  scene.add(terrain);

  // 2. Real Photogrammetry Scanned Mossy Boulders (rock_moss_set_01) framed cleanly around rapids
  const boulderUniforms = [];
  const boulderCoords = [
    [-2.45, -5.8, 0.88],
    [2.65, -2.4, 0.92],
    [-3.15, 5.2, 0.85],
    [2.95, 5.8, 0.96],
    [-1.45, -10.2, 1.05],
    [1.85, -8.4, 0.84],
    [-3.45, -2.2, 0.95],
    [3.65, 1.8, 0.92],
  ];

  const scanRockMeshes = [];
  if (assets.models.rock_moss_set_01) {
    assets.models.rock_moss_set_01.scene.traverse((o) => {
      if (o.isMesh) scanRockMeshes.push(o);
    });
  }

  for (let i = 0; i < 8; i++) {
    const [ox, oz, rad] = boulderCoords[i];
    const wx = riverCenterX(oz) + ox;
    const wy = terrainHeight(wx, oz);
    boulderUniforms.push(new THREE.Vector4(wx, oz, wy, rad));

    if (scanRockMeshes.length > 0) {
      const srcMesh = scanRockMeshes[i % scanRockMeshes.length];
      const b = new THREE.Mesh(srcMesh.geometry, srcMesh.material.clone());
      b.material.envMapIntensity = 1.15;
      b.position.set(wx, wy + rad * 0.10, oz);
      b.scale.setScalar(rad * 0.88);
      b.rotation.set(0.05 * i, i * 1.25, 0.04 * (i % 3));
      b.castShadow = true;
      b.receiveShadow = true;
      scene.add(b);
    }
  }

  // Extra shore & hillside mossy boulders (real scanned rock_moss_set_01 breaking up the far bank richly!)
  for (let i = 0; i < 30 && scanRockMeshes.length > 0; i++) {
    const side = i < 20 ? (i % 2 === 0 ? -1 : 1) : 1;
    const oz = i < 20 ? (-16 + i * 1.8) : (-10 + (i - 20) * 2.1);
    if (side === -1 && oz > -1.0 && oz < 8.5) continue;
    const bankOff = i < 20 ? (0.55 + (i % 3) * 0.55) : (3.4 + (i % 4) * 1.55);
    const wx = riverCenterX(oz) + side * (riverHalfWidth(oz) + bankOff);
    const wy = terrainHeight(wx, oz);
    const srcMesh = scanRockMeshes[i % scanRockMeshes.length];
    const b = new THREE.Mesh(srcMesh.geometry, srcMesh.material.clone());
    b.position.set(wx, wy + 0.08, oz);
    b.scale.setScalar(i < 20 ? (0.68 + (i % 4) * 0.24) : (0.95 + (i % 3) * 0.42));
    b.rotation.set(0.08 * (i % 3), i * 1.7, 0);
    b.castShadow = true;
    b.receiveShadow = true;
    scene.add(b);
  }

  // 3. Real Photogrammetry Scanned Wind-Swaying Bank Ferns (fern_02 instanced + Fernwater v2 wind shader!)
  if (assets.models.fern_02) {
    const fernMeshes = [];
    assets.models.fern_02.scene.traverse((o) => {
      if (o.isMesh) fernMeshes.push(o);
    });
    const perVariant = 68;
    let seed = 7103;
    const rnd = () => ((seed = (Math.imul(1664525, seed) + 1013904223) >>> 0) / 4294967296);
    const dummy = new THREE.Object3D();

    fernMeshes.forEach((fm, idx) => {
      const fMat = fm.material.clone();
      fMat.alphaMap = assets.textures.fern_alpha;
      fMat.alphaTest = 0.44;
      fMat.alphaToCoverage = true;
      fMat.side = THREE.DoubleSide;
      fMat.roughness = 0.68;
      fMat.onBeforeCompile = (shader) => {
        shader.uniforms.uTime = sharedUniforms.uTime;
        shader.vertexShader =
          `uniform float uTime;\n` +
          shader.vertexShader.replace(
            '#include <begin_vertex>',
            `#include <begin_vertex>
            {
              vec4 instOrigin = vec4(0.0, 0.0, 0.0, 1.0);
              #ifdef USE_INSTANCING
                instOrigin = instanceMatrix * instOrigin;
              #endif
              vec3 wOrigin = (modelMatrix * instOrigin).xyz;
              float flex = clamp(max(0.0, position.y) * 1.9 + length(position.xz) * 0.45, 0.0, 1.8);
              float phase = dot(wOrigin.xz, vec2(0.58, 0.41));
              float gust = sin(uTime * 1.75 - phase) * 0.58 + sin(uTime * 0.72 - phase * 0.48 + 1.3) * 0.42;
              float flutter = sin(uTime * 6.2 + position.x * 13.0 + position.z * 11.0) * 0.08;
              float amp = 0.085 * flex * flex;
              transformed.x += gust * amp + flutter * 0.028 * flex;
              transformed.z += cos(uTime * 2.1 + wOrigin.z * 0.7) * amp * 0.45;
            }`
          );
      };
      fMat.customProgramCacheKey = () => `fern_v2_wind_${idx}`;

      const inst = new THREE.InstancedMesh(fm.geometry, fMat, perVariant);
      inst.castShadow = true;
      inst.receiveShadow = true;
      for (let k = 0; k < perVariant; k++) {
        const side = k % 3 === 0 ? -1 : 1; // Rich botanical ground cover on BOTH banks + hillside behind tank
        const z = -16 + rnd() * 31;
        const spread = k % 4 === 0 ? (3.2 + rnd() * 5.2) : (-0.1 + rnd() * 3.8);
        const x = riverCenterX(z) + side * (riverHalfWidth(z) + spread);
        const y = terrainHeight(x, z) - 0.04;
        dummy.position.set(x, y, z);
        dummy.rotation.set((rnd() - 0.5) * 0.16, rnd() * Math.PI * 2, (rnd() - 0.5) * 0.16);
        dummy.scale.setScalar(1.35 + rnd() * 1.25);
        dummy.updateMatrix();
        inst.setMatrixAt(k, dummy.matrix);
      }
      inst.instanceMatrix.needsUpdate = true;
      scene.add(inst);
    });
  }

  // 4. Canyon Conifers & Dawn Volumetric Sunbeams
  scene.add(buildForestConifers(assets));
  const sunbeams = buildVolumetricSunbeams();
  scene.add(sunbeams.group);

  // 5. Rigged Animated MBT Tank Fording the River + Dynamic Splash Particles
  const tank = buildRiggedMBTTank(assets);
  scene.add(tank.root);

  const splash = buildTankSplashParticles(assets);
  scene.add(splash.points);

  // 6. Articulated Red Fox on the Opposite Mossy Boulder Bank
  const fox = buildArticulatedRedFox(assets);
  scene.add(fox.root);

  // 7. Planar Reflection RenderTarget + Fernwater v2 Flowing River Shader
  const reflW = Math.max(320, Math.round(window.innerWidth * 0.5));
  const reflH = Math.max(180, Math.round(window.innerHeight * 0.5));
  const reflectionRT = new THREE.WebGLRenderTarget(reflW, reflH, {
    type: THREE.HalfFloatType,
    depthBuffer: true,
  });
  const mirrorCam = new THREE.PerspectiveCamera();
  const waterClipPlane = new THREE.Plane(new THREE.Vector3(0, 1, 0), 0.01);

  const river = buildFernwaterRiver(assets, sharedUniforms, reflectionRT.texture, boulderUniforms);
  scene.add(river.mesh);

  let elapsed = 0;
  let tankProgress = 0.0;
  let tankSpeed = 1.65;
  let turretScan = true;
  let camFollow = false;

  const tankPos = new THREE.Vector3();
  const tankFwd = new THREE.Vector3(0, 0, 1);

  function updateTankRig(t, dt) {
    // Seamless continuous river ford travel wrapping gracefully behind distant upstream mist
    tankProgress = ((tankProgress + dt * tankSpeed) % 24.0 + 24.0) % 24.0;
    const z = -11.0 + tankProgress;
    const zAhead = z + 0.65;
    const x = riverCenterX(z) - 0.18;
    const xAhead = riverCenterX(zAhead) - 0.18;
    const yBed = terrainHeight(x, z);
    const yAhead = terrainHeight(xAhead, zAhead);

    tankPos.set(x, yBed + 0.19, z);
    tankFwd.set(xAhead - x, 0, zAhead - z).normalize();

    tank.root.position.copy(tankPos);
    tank.root.rotation.y = Math.atan2(tankFwd.x, tankFwd.z);

    // Hull pitch/roll from riverbed cobbles + low-frequency engine heave
    const pitchSlope = Math.atan2(yAhead - yBed, 0.65);
    tank.hullGroup.rotation.x = -pitchSlope * 0.55 + Math.sin(t * 4.2) * 0.014;
    tank.hullGroup.rotation.z = Math.cos(t * 3.1) * 0.018;
    tank.hullGroup.position.y = Math.sin(t * 6.5) * 0.012;

    // Independent stabilized scanning turret + pitch-stabilized 120mm barrel
    if (turretScan) {
      tank.turretGroup.rotation.y = Math.sin(t * 0.42) * 0.52 + 0.18;
    }
    tank.mantletGroup.rotation.x = -tank.hullGroup.rotation.x * 0.85 - 0.04 + Math.sin(t * 0.7) * 0.025;

    // 14 rotating bogie road wheels with individual cobble-height bounce
    const wheelDelta = (dt * tankSpeed) / 0.32;
    for (let i = 0; i < tank.roadWheels.length; i++) {
      const rw = tank.roadWheels[i];
      rw.group.rotation.x += wheelDelta;
      const bounce = Math.sin(t * 9.5 + i * 1.15) * 0.028;
      rw.group.position.y = rw.baseY + bounce;
    }

    // Live scrolling rubber-pad track tread UV synchronized to tank forward motion
    for (const tex of tank.trackTextures) {
      tex.offset.y -= dt * tankSpeed * 0.46;
    }

    // Feed live tank coordinates to river wake shader & dynamic spray emitter
    river.uniforms.uTankPos.value.copy(tankPos);
    river.uniforms.uTankFwd.value.set(tankFwd.x, tankFwd.z);
    splash.update(dt, tankPos, tankFwd);
  }

  function update(dt) {
    elapsed += dt;
    sharedUniforms.uTime.value = elapsed;
    sunbeams.uniforms.uTime.value = elapsed;

    updateTankRig(elapsed, dt);
    fox.update(elapsed, tankPos);

    if (camFollow) {
      const desiredTarget = tankPos.clone().add(new THREE.Vector3(0.5, 1.0, 0.6));
      controls.target.lerp(desiredTarget, Math.min(1, dt * 3.0));
      const desiredCam = tankPos.clone().add(new THREE.Vector3(-6.2, 3.05, 8.2));
      camera.position.lerp(desiredCam, Math.min(1, dt * 2.2));
    }
    controls.update();
  }

  function render() {
    // Pass 1: Planar reflection mirror camera above y = 0 (excluding water surface)
    mirrorCam.copy(camera);
    mirrorCam.position.y = -camera.position.y;
    const forward = new THREE.Vector3();
    camera.getWorldDirection(forward);
    forward.y = -forward.y;
    mirrorCam.up.set(0, 1, 0).applyQuaternion(camera.quaternion);
    mirrorCam.up.x = -mirrorCam.up.x;
    mirrorCam.up.z = -mirrorCam.up.z;
    mirrorCam.lookAt(mirrorCam.position.clone().add(forward));
    mirrorCam.updateMatrixWorld();

    river.mesh.visible = false;
    renderer.clippingPlanes = [waterClipPlane];
    renderer.toneMappingExposure = 1.08;
    renderer.setRenderTarget(reflectionRT);
    renderer.render(scene, mirrorCam);
    renderer.setRenderTarget(null);
    renderer.clippingPlanes = [];
    river.mesh.visible = true;

    // Pass 2: Final main canyon render
    renderer.render(scene, camera);
  }

  function resize(w, h) {
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
    reflectionRT.setSize(Math.max(320, Math.round(w * 0.5)), Math.max(180, Math.round(h * 0.5)));
  }

  return {
    name: 'World 2 — Fernwater Flowing-River Canyon',
    scene,
    camera,
    controls,
    update,
    render,
    resize,
    toggleTurretScan: (force) => {
      turretScan = force !== undefined ? !!force : !turretScan;
      return turretScan;
    },
    toggleCamFollow: (force) => {
      camFollow = force !== undefined ? !!force : !camFollow;
      return camFollow;
    },
    setHeroPoseForQA: () => {
      // Unobstructed riverside hero shot framing the full MBT tank mid-ford on a sweeping diagonal,
      // barrel angled heroically downriver, sunlit Voronoi water caustics, silky foam wakes,
      // wind-swaying real 3D ferns, mossy boulders, golden forest valley & Red Fox on the far bank!
      elapsed = 0.4;
      tankProgress = 10.6;
      camFollow = false;
      updateTankRig(elapsed, 0.016);
      tank.turretGroup.rotation.y = 0.12;
      fox.update(3.2, tankPos);
      for (let k = 0; k < 28; k++) splash.update(0.035, tankPos, tankFwd);
      camera.position.set(-4.35, 3.28, 8.75);
      controls.target.set(0.95, 0.62, -0.45);
      controls.update();
    },
    getTelemetry: () => ({
      subtitle: 'Fernwater v2 GLSL Rapids • Rigged MBT Ford • MANN-Lite Fox',
      metrics: [
        ['FORD', `${(tankSpeed * 3.6).toFixed(1)} KM/H`],
        ['TURRET', `${Math.round(THREE.MathUtils.radToDeg(tank.turretGroup.rotation.y))}°`],
        ['WATER', 'CAUSTICS • IBL'],
      ],
    }),
  };
}
