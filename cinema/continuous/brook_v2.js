// Fernwater V2 — Brook Production Module
// Combines glen_v2.js (wind-bending ferns/foliage, bioluminescent bank flora & spores,
// spline-swimming refracted creek fish, 24-hour day-night cycle) with D2Q9 water shader
// and dynamic per-frame reflection/refraction updates. Original brook.js is untouched.
import {particles} from './foam.js'
import * as T from 'three'
import {glenV2, binary, moss} from './glen_v2.js'
import {lens} from './lens.js'

const u = value => ({value})
const V = (...a) => new T.Vector3(...a)
const N = 112 * 224 * 4

// Curated camera angles framing bending bank ferns, submerged trout channel & sky reflection
const shots = [
  [[0.18, 0.96, 2.52], [-0.14, 0.02, -0.58], 35, 5.6],
  [[-0.78, 0.66, 1.32], [0.16, 0.02, -0.22], 52, 4.4],
  [[1.04, 1.48, 2.02], [-0.08, -0.03, 0.35], 50, 4.8],
  [[0.33, 0.56, 0.12], [-0.22, 0.04, -1.65], 46, 4.6],
  [[-0.43, 1.24, 3.35], [-0.10, 0.01, 1.85], 52, 5.2],
  [[-0.44, 0.56, 2.06], [0.22, 0.04, -0.05], 58, 4.8],
  [[0.43, 1.65, 2.17], [-0.19, 0.0, -0.66], 32, 6.0],
  [[0.35, 1.22, 0.18], [0.06, -0.08, -1.85], 46, 5.6],
]

function readTexture() {
  const tex = new T.DataTexture(new Uint8Array(N), 112, 224, T.RGBAFormat, T.UnsignedByteType)
  tex.minFilter = tex.magFilter = T.LinearFilter
  return tex
}

const shared = `
  uniform sampler2D fieldA,fieldB,ripple;
  uniform float alpha,clock,amplitude;
  vec4 euler(vec2 world){
     vec2 uv=clamp(world/vec2(5.6,11.2)+.5,.001,.999);
     vec4 sample1=mix(texture2D(fieldA,uv),texture2D(fieldB,uv),alpha);
     return vec4((sample1.xy*255.-128.)*(1.2/127.),(sample1.z*255.-128.)/127.,sample1.w);
  }
  float bump(vec2 p){return texture2D(ripple,p/256.).x;}
  vec2 grains(vec2 p){return texture2D(ripple,p/256.).yz-.5;}
  mat2 rot=mat2(.871,.49,-.49,.871);
  float elevation(vec2 p,vec4 s){
    float v=length(s.xy),pulse=clock;
    float front=sin(17.*p.x+26.*p.y-pulse*14.+s.z)*.00172;
    float crossWave=sin(24.*p.x-32.*p.y+pulse*15.+s.x*4.)*.0011;
    float wrinkle=.011*(bump(p*8.+vec2(0.,-pulse*3.9))-.5);
    float r=front+crossWave+wrinkle;
    return amplitude*(.036*s.z+.039*s.w*(.82-bump(rot*p*17.-pulse*4.)) + r*(.21+v*1.52)+.003*(bump(p*3.-pulse*.8)-.5));
  }
`

function fluidV2(U) {
  const geometry = new T.PlaneGeometry(6.1, 13.6, 255, 512)
  geometry.rotateX(-Math.PI * 0.5)
  const mesh = new T.Mesh(geometry, new T.ShaderMaterial({
    uniforms: U,
    side: T.DoubleSide,
    vertexShader: shared + `
      varying vec3 world;
      varying vec4 clip;
      varying vec4 flow;
      void main(){
        flow = euler(position.xz);
        world = position + vec3(0., elevation(position.xz, flow), 0.);
        clip = projectionMatrix * viewMatrix * vec4(world, 1.);
        gl_Position = clip;
      }`,
    fragmentShader: shared + moss + `
      varying vec3 world; varying vec4 clip; varying vec4 flow;
      uniform sampler2D bounced, bedImage, bedZ, skyMap;
      uniform vec2 planes, viewport;
      uniform float clarity, reflection, foam, glisten, glowIntensity, envGain;
      uniform vec3 sunDir, sparkleCol, waterTint, skyTint;
      float linearize(float depth){ return planes.x * planes.y / (planes.y - depth * (planes.y - planes.x)); }
      vec2 domain(vec2 p, vec2 v, float phase){
        vec2 a = rot * p;
        float small = bump(a * 31.);
        vec2 waves = grains(a * 19.) * .49 + grains(rot * a * 39.) * .19 + grains(p * 89.) * .081;
        float k = p.x * 39. + p.y * 14. + bump(p * 6.) * 6. + small;
        return waves + .054 * vec2(sin(k + phase), cos(k * 1.63));
      }
      vec2 rippleField(vec2 p, vec2 velocity){
        float time = clock * 1.53 + 2.1 * bump(p * .54);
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
        float rough = clamp(.12 + length(s.xy) * .66 + s.w * .96 + abs(s.z) * .35, .1, 1.32);
        vec2 delta = vec2(.021, 0.);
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
        vec2 st = uv - distort * .115 * min(1., mdepth * 3.) / max(.41, clip.w * .6);
        st.y += .010 * mdepth * (1. - ndv);
        st = clamp(st, .001, .999);
        float z = linearize(texture2D(bedZ, st).r);
        if (z < clip.w) st = uv;
        vec3 br = texture2D(bedImage, st).rgb;
        float under = max(0., min(z - clip.w, .88));
        float caustic = cells(coord * 15. + micro * 2.66 + clock * vec2(.56, -1.79));
        // Sun caustics by day, delicate aqua bioluminescent underwater caustic shimmer at night
        br *= .88 + gobo(world) * (.28 + 1.25 * caustic) * glisten * (1.0 - 0.55 * glowIntensity);
        br += vec3(0.03, 0.24, 0.22) * caustic * glowIntensity * smoothstep(0.02, 0.25, under);
        vec3 trans = exp(-vec3(1.85, .82, .64) * under * clarity);
        br = mix(waterTint, br, trans);
        vec2 ruv = vec2(uv.x, 1. - uv.y) + vec2(distort.x, -distort.y) * (.17 + .13 * rough);
        float safe = smoothstep(0., .1, min(min(ruv.x, ruv.y), min(1. - ruv.x, 1. - ruv.y)));
        vec3 mirror = texture2D(bounced, clamp(ruv, .002, .998)).rgb;
        vec2 sphere = vec2(atan(R.z, R.x) * .159154943 + .5, asin(clamp(R.y, -1., 1.)) * .318309886 + .5);
        vec3 hdr = texture2D(skyMap, sphere).rgb * skyTint * envGain;
        vec3 reflectance = mix(hdr * .72, mirror, safe * .78);
        vec3 col = mix(br, reflectance * reflection, min(.99, fres + .017));
        vec3 L = normalize(sunDir);
        float sparkle = pow(max(0., dot(R, L)), 220.) * (0.35 + 0.65 * gobo(world));
        col += sparkleCol * sparkle * glisten;
        // Aerated foam in shearing wakes (tinted gently by day-night sky + faint nocturnal bio-glint)
        float zone = smoothstep(.22, .86, s.w + .53 * abs(s.z) + .49 * length(s.xy));
        float clock2 = clock * 1.83;
        vec2 drift = s.xy * .49;
        float phase = fract(clock2);
        vec2 a = coord - drift * (phase - .5), b = coord - drift * (fract(phase + .5) - .5) + .62;
        float white = mix(bump(a * 63.), bump(b * 63.), abs(phase * 2. - 1.));
        float froth = zone * (.24 + .76 * smoothstep(.28, .76, bump(coord * 23. + micro * .96 - vec2(.3, clock * 11.))));
        froth *= .6 + 1.1 * smoothstep(.22, .93, white);
        froth *= smoothstep(.001, .062, under);
        vec3 foamCol = mix(vec3(.54, .67, .715) * (.33 + gobo(world) * .76) * skyTint, vec3(0.24, 0.72, 0.76), glowIntensity * 0.55);
        col = mix(col, foamCol, min(.96, foam * (froth * froth + .015 * zone)));
        gl_FragColor = vec4(col, 1.);
      }`
  }))
  mesh.frustumCulled = false
  return mesh
}

export async function production(renderer, opts = {}) {
  const {w, h} = opts
  const [{stack, env, update}, sim] = await Promise.all([
    glenV2(renderer, opts),
    binary(opts.continuous ? 'active-flow' : 'flow'),
  ])
  if (sim.length !== N * (opts.continuous ? 273 : 481)) throw Error('The flow bake is incomplete')

  const camera = new T.PerspectiveCamera(40, w / h, 0.034, 220)
  const mirror = camera.clone()
  const target = (tw, th) => new T.WebGLRenderTarget(tw, th, {type: T.HalfFloatType, depthBuffer: true})
  const bed = target(w, h)
  const skyline = target(Math.round(0.68 * w), Math.round(0.68 * h))
  bed.depthTexture = new T.DepthTexture(w, h, T.UnsignedIntType)

  const data = new Uint8Array(256 * 256 * 4)
  let seed = 5557
  for (let i = 0; i < data.length; i++) data[i] = ((seed = Math.imul(1664525, seed) + 1013904223 >>> 0) >>> 24)
  const ripple = new T.DataTexture(data, 256, 256, T.RGBAFormat, T.UnsignedByteType)
  ripple.wrapS = ripple.wrapT = T.RepeatWrapping
  ripple.minFilter = ripple.magFilter = T.LinearFilter
  ripple.needsUpdate = true

  const U = {
    fieldA: u(readTexture()),
    fieldB: u(readTexture()),
    ripple: u(ripple),
    alpha: u(0),
    clock: u(0),
    planes: u(new T.Vector2(camera.near, camera.far)),
    viewport: u(new T.Vector2(w, h)),
    amplitude: u(opts.wave ?? 0.92),
    reflection: u(opts.reflection ?? 1.05),
    clarity: u(opts.clarity ?? 0.72),
    glisten: u(opts.glisten ?? 1.0),
    foam: u(opts.foam ?? 0.62),
    glowIntensity: u(0.0),
    envGain: u(0.70),
    sunDir: u(V(-0.43, 0.81, -0.32)),
    sparkleCol: u(V(2.75, 2.50, 1.95)),
    waterTint: u(V(0.027, 0.058, 0.041)),
    skyTint: u(V(1.0, 1.0, 1.0)),
    skyMap: u(env),
    bedImage: u(bed.texture),
    bedZ: u(bed.depthTexture),
    bounced: u(skyline.texture),
  }

  const scene = new T.Scene()
  const land = new T.Mesh(new T.PlaneGeometry(2, 2), new T.ShaderMaterial({
    uniforms: U,
    vertexShader: `varying vec2 v; void main(){ v = uv; gl_Position = vec4(position.xy, 0., 1.); }`,
    fragmentShader: `varying vec2 v; uniform sampler2D bedImage, bedZ; void main(){ gl_FragDepth = texture2D(bedZ, v).r; gl_FragColor = vec4(texture2D(bedImage, v).rgb, 1.); }`
  }))
  land.frustumCulled = false
  land.renderOrder = -3
  scene.add(land, fluidV2(U))

  const foam = opts.continuous ? particles(scene, sim, opts.minute, w) : null
  const cameraLens = lens(renderer, w, h, opts)
  const clipping = new T.Plane(V(0, 1, 0), 0.002)
  let prev = -1

  function sampleFlow(tFlow) {
    const k = Math.min(opts.continuous ? 271 : 479, Math.floor(tFlow * 4))
    if (k !== prev) {
      for (const [j, tex] of [U.fieldA.value, U.fieldB.value].entries()) {
        tex.image.data = sim.subarray((k + j) * N, (k + j + 1) * N)
        tex.needsUpdate = true
      }
      prev = k
    }
    U.alpha.value = tFlow * 4 - k
  }

  function renderSubpasses(shotIndex, t) {
    const [from, to, focal, iris] = shots[shotIndex % shots.length]
    // Subtle breathing camera drift when animated (disabled if opts.staticCam)
    const driftX = opts.staticCam ? 0 : 0.04 * Math.sin(t * 0.28)
    const driftY = opts.staticCam ? 0 : 0.02 * Math.cos(t * 0.21)
    camera.position.set(from[0] + driftX, from[1] + driftY, from[2])
    const subject = V(...to)
    camera.lookAt(subject)
    camera.fov = 2 * Math.atan(18 / focal / camera.aspect) * 180 / Math.PI
    camera.updateProjectionMatrix()

    renderer.setRenderTarget(bed)
    renderer.render(stack, camera)

    mirror.copy(camera)
    mirror.position.y *= -1
    mirror.lookAt(subject.x, -subject.y, subject.z)
    renderer.clippingPlanes = [clipping]
    renderer.setRenderTarget(skyline)
    renderer.render(stack, mirror)
    renderer.clippingPlanes = []

    return {
      focus: camera.position.distanceTo(subject),
      iris: opts.iris ?? iris,
    }
  }

  const cycleDuration = opts.cycleDuration ?? 16.0
  const phaseOffset = opts.phaseOffset ?? 0.08

  return t => {
    const dayPhase = opts.timeOfDay !== undefined
      ? opts.timeOfDay
      : ((t / cycleDuration) + phaseOffset) % 1.0

    const dc = update(t, dayPhase)
    U.clock.value = t
    U.glowIntensity.value = dc.glow
    U.envGain.value = dc.envInt / 0.67
    U.sunDir.value.set(...dc.sunPos).normalize()
    U.sparkleCol.value.set(...dc.sparkleCol)
    U.waterTint.value.set(...dc.waterTint)
    U.skyTint.value.set(...dc.skyCol).lerp(V(1, 1, 1), 0.45)

    const shotIdx = opts.shot ?? (opts.continuous ? Math.floor(t / 240) % shots.length : 0)
    const camMeta = renderSubpasses(shotIdx, t)

    if (opts.continuous) {
      sampleFlow(Math.max(0, Math.min(67.9999, t - (opts.minute ?? 0) * 60 + 8)))
      if (foam) foam(t)
    } else {
      sampleFlow(Math.max(0, Math.min(119.999, t % 118.0)))
    }

    const count = opts.samples ?? 1
    for (let j = 0; j < count; j++) {
      cameraLens.expose(scene, camera, j, count)
    }
    const settings = {
      focus: camMeta.focus,
      iris: camMeta.iris,
      ev: (opts.ev ?? 1.0) * dc.ev,
      wb: opts.wb ?? dc.wb,
      bloom: 0.34 + 0.46 * dc.glow,
      grain: 0.24,
      clock: t,
      fade: opts.fadeOut ? Math.min(1, (opts.totalDuration - t) / 1.0) : 1.0,
    }
    cameraLens.develop(camera, settings, count)
  }
}
