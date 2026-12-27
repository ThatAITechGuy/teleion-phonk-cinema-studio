import {spray} from './spray.js'
import {rain,conditions} from './rain.js'
import * as T from 'three'
import {RGBELoader} from 'three/addons/loaders/RGBELoader.js'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
import {sample,carState,lerp,PI,sin,cos,exp,abs,floor,min,max,sat,ease,mod} from './route.js'
import {buildWorld,materials,sector,lampY,lampX,lampTint,spacing,indoor,zone,depot,tube,cold,warm} from './civil.js'
import {pavement} from './tarmac.js'
import {lens} from './lens.js'
import {shot} from './shots.js'
import {createPlateAssembly} from './plate_gen.js'
const V=(...p)=>new T.Vector3(...p)
const u=value=>({value})
function plate(shell,opts={}){
 const built=createPlateAssembly({
   style:opts.style||'jp',
   prefecture:opts.prefecture||'品川',
   classCode:opts.classCode||opts.klass||'361',
   hiragana:opts.hiragana||opts.kana||'せ',
   number:opts.number||'27-86',
   rearSeal:opts.rearSeal??true,
   sealKanji:opts.sealKanji||'東',
   header:opts.header||opts.region||'CALIFORNIA',
   widthM:opts.widthM??opts.width??.332,
   heightM:opts.heightM??opts.height??.166,
   emissive:opts.emissive??opts.emissiveColor??0x4e5047,
   emissiveIntensity:opts.emissiveIntensity??.38
 })
 built.frame.position.set(0,.799,2.273)
 built.frame.rotation.x=.265
 shell.add(built.frame)
 return built.surface
}
// A camera at belt height captures the lit architecture, excluding the car.
// Correct the ray for local parallax at the ceiling, railings and walls.
function reflections(scene,renderer,car,uni,size){
 const rt=new T.WebGLCubeRenderTarget(size,{type:T.HalfFloatType,generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter})
 const camera=new T.CubeCamera(.16,440,rt)
 const glow={value:rt.texture},boxY=u(6),intensity=u(.4)
 const body=[car.paint,car.glass,car.mats[17],car.mats[18],car.mats[6],car.mats[26],car.mats[7],car.mats[0]]
 for(const material of new Set(body)){
   if(!material)continue
   const power=material===car.paint?.95:material===car.glass?1.41:material===car.mats[7]?.71:.51
   material.onBeforeCompile=shader=>{
     Object.assign(shader.uniforms,{realSky:glow,roomHeight:boxY,envGain:intensity,carPos:uni.carPos,carDir:uni.carDir})
     shader.fragmentShader=`uniform samplerCube realSky;uniform float roomHeight,envGain;
      uniform vec3 carPos,carDir;\n`+shader.fragmentShader.replace('#include <opaque_fragment>',`
        vec3 unitRay=normalize(vViewPosition);
        vec3 R=normalize(transpose(mat3(viewMatrix))*reflect(-unitRay,normal));
        vec3 eye=cameraPosition-transpose(mat3(viewMatrix))*vViewPosition;
        vec3 mid=carPos+vec3(0,1.13,0);
        vec3 side=vec3(-carDir.z,0.,carDir.x);
        float dx=dot(R,side);
        float hx=(6.34*sign(dx)-dot(eye-mid,side))/(dx+1.e-6);
        float hy=(R.y>0.?roomHeight-eye.y:-eye.y)/(R.y+1.e-6);
        float h=min(min(hx,hy),35.);
        vec3 axis=normalize(R*max(h,.04)+eye-mid);
        vec3 real=textureLod(realSky,axis,clamp(roughnessFactor*9.-.89,0.,5.)).rgb;
        float fres=.175+.71*pow(1.-max(dot(unitRay,normal),0.),3.5);
        outgoingLight+=real*envGain*fres*${power.toFixed(2)};
        #include <opaque_fragment>
      `)
   }
   material.customProgramCacheKey=()=>`coach-${power}`
   material.needsUpdate=true
 }
 return (s,density)=>{
   const z=sector(s.d)
   boxY.value=depot(z)?3.51:tube(z)?4.8:9.11
   intensity.value=density
   camera.position.copy(uni.carPos.value);camera.position.y=1.13
   car.root.visible=false
   camera.update(renderer,scene)
   car.root.visible=true
 }
}
function rig(scene){
 const hemi=new T.HemisphereLight(0xd9eeff,0x3a393b,.48)
 scene.add(hemi)
 const fill=new T.DirectionalLight(0xadcce8,.38)
 fill.position.set(4,6,-4);scene.add(fill)
 const key=new T.DirectionalLight(0xffe1be,.4)
 key.position.set(-5,4,2);scene.add(key)
 const lights=Array.from({length:6},()=>{
   const l=new T.PointLight(0xffebc2,3,17,2);scene.add(l);return l
 })
 return (s,garage,inside,opts)=>{
   const z=sector(s.d),spacingM=spacing(z)
   const base=Math.round(s.d/spacingM)*spacingM
   const inArch=zone(s.d,96,640)+zone(s.d,3328,4096)
   const factor=opts.key??1
   const outdoors=1-Math.max(garage,inside)
   hemi.intensity=(.45*garage+.59*inside+(.3-.15*inArch)*outdoors)*factor
   hemi.color.set(0xbdd6eb)
   key.intensity=(.1+.15*outdoors)*factor;fill.intensity=(.18+.17*outdoors)*factor
   lights.forEach((l,i)=>{
      const side=i%2===0?-1:1
      const d=base+(floor(i/2)-1)*spacingM
      const q=sector(d)
      const p=sample(d,lampX(q)*side,lampY(q)-.08)
      l.position.copy(p)
      const e=abs(d-s.d)/spacingM
      l.intensity=([18,68,29,74,52,61,34,70,18][q])*factor*(1-ease(.73,1.47,e))
      l.color.copy(lampTint(q))
      l.distance=depot(q)?12:tube(q)?14:32
   })
 }
}
export async function production(renderer,car,opts){
 const {w,h}=opts
 const screen=opts.weather?await rain(renderer,w,h,opts):null
 const scene=new T.Scene()
 const air=opts.weather?spray(scene):null
 const cam=new T.PerspectiveCamera(29,w/h,.047,850)
 const [env,maps]=await Promise.all([new RGBELoader().loadAsync('./assets/modern_buildings_night_1k.hdr'),materials()])
 env.mapping=T.EquirectangularReflectionMapping
 scene.environment=env
 scene.background=new T.Color(.003,.005,.008)
 const uni={station:u(0),fogCol:u(new T.Color()),carPos:u(V()),carDir:u(V()),brake:u(0),lights:u(0),moisture:u(opts.wet??1)}
 const world=buildWorld(scene,maps,uni)
 const floorPlane=pavement(scene,renderer,uni,maps,w,h,opts.mirror??.62)
 const glass=lens(renderer,w,h,opts)
 const light=rig(scene)
 const reflect=opts.weather?()=>{}:reflections(scene,renderer,car,uni,opts.cube??160)
 const license=plate(car.shell,opts.plate||{})
 car.glass.opacity=.94
 scene.add(car.root)
 const center=V()
 // In fixed-rig shots the camera is damped relative to the road, not the body.
 function place(t,s,settings){
   const {from,to,focal,roll=0,focusPull=1}=settings
   const eye=sample(s.d-from[2],s.side+from[0],from[1])
   const target=sample(s.d-to[2],s.side+to[0],to[1])
   cam.position.copy(eye);center.copy(target)
   const shake=(settings.rough??1)*sat(s.v*.065)
   cam.position.y+=shake*(.0053*sin(t*9.134)+.0018*sin(t*42.2)+.0028*cos(t*23.98))
   cam.position.x+=shake*.0073*sin(t*11.216)
   cam.lookAt(center)
   cam.rotateZ(roll+shake*(sin(t*2.41)*.0022+sin(t*14.16)*.00075))
   const sensor=w/h<1?36:36/(w/h)
   cam.fov=360/PI*Math.atan(sensor*.5/focal)
   cam.updateProjectionMatrix()
   if(!settings.focus)settings.focus=cam.position.distanceTo(center)*focusPull
 }
 function position(s){
   const pos=sample(s.d,s.side)
   car.root.position.copy(pos)
   car.update(s.d,s.heading,s.turn,s.brake,s.lights,s.roll,s.v*.00011*sin(s.d*2.7))
   car.shell.rotation.x=s.pitch
   license.material.emissiveIntensity=.39*s.lights
   uni.station.value=s.d;uni.carPos.value.copy(pos);uni.carDir.value.set(-sin(s.heading),0,-cos(s.heading))
   uni.brake.value=s.brake;uni.lights.value=s.lights
 }
 return function frame(t){
   const count=opts.samples??1,fps=opts.fps??24
   const central=shot(t,opts)
   const main=central.motion||carState(t)
   position(main)
   const s=main.d,garage=indoor(s),inside=cold(s)+warm(s),amber=warm(s)
   uni.fogCol.value.setRGB(.0039+.012*amber,.0064+.0031*amber,.0096-.0052*amber)
   if(screen){
      const {weight,lightning}=conditions(t)
      uni.fogCol.value.setRGB(.033+.02*weight,.071+.052*weight,.13+.055*weight)
      uni.fogCol.value.multiplyScalar(.68+lightning*2.41)
      uni.moisture.value=1.85
      air(main,t,weight)
   }
   scene.environmentIntensity=(opts.ambient??1)*(.134+.047*garage+.063*inside)
   scene.environmentRotation.y=-.28
   light(main,garage,inside,opts)
   world(s,110)
   floorPlane.road.visible=false
   if(!screen||Math.floor(t*24)%4===0)reflect(main,opts.reflect??.69)
   world(s);floorPlane.update(s)
   place(t,main,central)
   floorPlane.reflect(cam)
   for(let i=0;i<count;i++){
     const offset=((i+.5)/count-.5)*(central.shutter??opts.shutter??.47)/fps
     const now=Math.min(central.until-1e-6,Math.max(central.since,t+offset))
     const take=opts.angle===-1?central:shot(now,opts)
     const at=take.motion||carState(now)
     position(at);place(now,at,take)
     if(count>1){
       cam.projectionMatrix.elements[8]+=2*((i+.5)/count-.5)/w
       cam.projectionMatrix.elements[9]+=2*(mod((i+.5)*.618,1)-.5)/h
       cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert()
     }
     glass.expose(scene,cam,i,count)
   }
   if(opts.debug){
      console.log('cam',JSON.stringify([cam.position,cam.rotation,cam.fov,car.root.position,renderer.info.render]))
      renderer.setRenderTarget(null);renderer.render(scene,cam);return
   }
   glass.develop(cam,{...central,clock:t,ev:(opts.ev??1.34)*(central.gain??1),iris:opts.iris??central.iris??2.6,wb:opts.wb??[.97,1,1.054],bloom:opts.bloom??.87},count,screen?.source??null)
   if(screen)screen.finish(t)
 }
}
