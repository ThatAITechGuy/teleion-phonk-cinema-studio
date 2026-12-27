import {signal} from './signal.js'
import * as T from 'three'
import {longCut,newCamera} from './afterlight.js'
import {extendedWorld} from './afterlight_world.js'
import {overlay,lightning} from './aura.js'
import {createCar} from './car.js'
import {environment,highway} from './world.js'
import {pavement,lens} from './optics.js'

const {sin,cos,PI,abs,min,max}=Math
const mix=(a,b,t)=>a+(b-a)*t
const clamp=x=>max(0,min(1,x))
const smooth=x=>clamp(x)**2*(3-2*clamp(x))
// Beat in, location, lens rig. At 144 BPM each 4-beat measure spans 50 frames.
const story=[
 [0,'harbor','pursuit'],[6,'harbor','rim'],[8,'harbor','tail'],[12,'tunnel','slide'],
 [18,'tunnel','lead'],[22,'tunnel','side'],[24,'bridge','rise'],[28,'bridge','fly'],
 [36,'harbor','nose'],[40,'harbor','slide'],[46,'harbor','rim'],[48,'bridge','lead'],
 [54,'bridge','tail'],[56,'tunnel','fly'],[64,'tunnel','nose'],[68,'tunnel','rise'],
 [72,'bridge','reveal'],[76,'bridge','pair'],[80,'harbor','fly'],[88,'harbor','duel'],
 [94,'harbor','tail'],[96,'bridge','slide'],[102,'bridge','away']
]
const short=[
 [0,'harbor','pursuit'],[5,'harbor','nose'],[8,'harbor','rim'],[10,'harbor','tail'],
 [12,'tunnel','slide'],[18,'tunnel','lead'],[22,'tunnel','side'],[24,'bridge','rise'],
 [28,'bridge','fly'],[34,'bridge','away']
]

function mist(scene){
  const tex=document.createElement('canvas');tex.width=tex.height=128
  const c=tex.getContext('2d'),gradient=c.createRadialGradient(64,64,0,64,64,64)
  gradient.addColorStop(0,'white');gradient.addColorStop(.34,'#ffffff77');gradient.addColorStop(1,'#ffffff00')
  c.fillStyle=gradient;c.fillRect(0,0,128,128)
  const map=new T.CanvasTexture(tex)
  const puffs=[]
  for(let i=0;i<64;i++){
    const s=new T.Sprite(new T.SpriteMaterial({map,transparent:true,depthWrite:false,blending:T.AdditiveBlending}))
    scene.add(s);puffs.push(s)
  }
  let seed=146
  const rnd=()=>(seed=Math.imul(48271,seed)>>>0)/4294967296
  const a=[]
  for(let i=0;i<1700;i++){
    const x=12*(rnd()-.5),y=7*rnd(),z=21*(rnd()-.5)
    a.push(x,y,z,x+.005,y-.053,z+.16)
  }
  const geo=new T.BufferGeometry()
  geo.setAttribute('position',new T.Float32BufferAttribute(a,3))
  const rain=new T.LineSegments(geo,new T.LineBasicMaterial({color:0x97b8d7,transparent:true,opacity:.083,depthWrite:false,blending:T.AdditiveBlending}))
  scene.add(rain)
  return (t,car,slide,tunnel,speed,storm)=>{
    rain.material.opacity=storm?.168:.083
    rain.visible=!tunnel;rain.position.set(0,1-t*6%2,t*speed%3-1.5)
    for(let i=0;i<puffs.length;i++){
      const sp=puffs[i],s=i%2===0?1:-1,k=(t*3.4+(i*.618)%1)%1
      const r=.23+k*(1.3+slide+(storm?.5:0))
      sp.scale.set(1.28*r,r,1)
      const offset=car.rotation.y
      sp.position.set(car.position.x+s*(.82+.3*k)+1.4*sin(offset)+.46*k*sin(i*15),
        .09+k*(.2+.6*slide)+.16*k*cos(i*36),1.45-s*.86*sin(offset)+k*speed*.29)
      sp.material.color.setRGB(1.1,.06,.045).lerp(new T.Color(.31,.44,.6),smooth((k-.12)*3))
      sp.material.opacity=((storm?.044:.024)+.085*slide)*(1-k)*(tunnel?.64:1)
    }
  }
}

export function director(canvas,width,height){
  let playSignal
  const renderer=new T.WebGLRenderer({canvas,antialias:true,powerPreference:'high-performance',preserveDrawingBuffer:true})
  renderer.setSize(width,height,false)
  const scene=new T.Scene(),aspect=width/height
  const camera=new T.PerspectiveCamera(38,aspect,.045,360)
  scene.background=new T.Color()
  scene.fog=new T.FogExp2(0x263851,.013)
  scene.environment=environment(renderer)
  const road=highway(scene), mirror=pavement(scene,width,height),finish=lens(renderer,width,height)
  const {root,update}=createCar()
  const rival=createCar(true)
  scene.add(root,rival.root)
  const spray=mist(scene), extra=extendedWorld(scene)
  let fxLayer
  const light=(color,x,y,z)=>{
    const lamp=new T.DirectionalLight(color,1)
    lamp.position.set(x,y,z);scene.add(lamp);return lamp
  }
  const key=light(0xa3eaff,-4,6,3), rim=light(0xff7544,5,3,-4)
  const dome=new T.HemisphereLight(0x85baff,0x481c23,.55)
  scene.add(dome)
  const top=new T.PointLight(0xffca9d,50,16,2)
  scene.add(top)
  const focus=new T.Vector3()
  return (t,grid,{look='story',fx=1}={})=>{
    if(grid.preset==='signal'){
      if(!playSignal)playSignal=signal(renderer,width,height)
      return playSignal(t,grid,{fx})
    }
    const f=grid.frames[Math.min(Math.round(t*grid.fps),grid.frames.length-1)]
    const feature=grid.preset==='afterlight'
    const beat=t*grid.bpm/60, plan=feature?longCut:grid.duration_s>30?story:short
    const chapter=Math.min(5,Math.floor(beat/120))
    const index=plan.findLastIndex(c=>c[0]<=beat)
    let [start,place,rig]=plan[index]
    if(look!=='story')place=look
    const end=plan[index+1]?.[0]??grid.duration_s*grid.bpm/60
    const phase=clamp((beat-start)/max(.05,end-start))
    const k=mix(phase,smooth(phase),.5)
    const tunnel=place==='tunnel'||place==='arcade',bridge=place==='bridge',coast=place==='coast'
    const storm=feature&&!tunnel&&!coast,flash=storm?lightning(beat)*fx:0
    const speed=12*grid.bpm/60,distance=speed*t+4
    const pass=cos(PI*distance/12)**4
    const kick=f.kick_energy,hit=f.drop_impact,bass=f.bass_energy
    const pump=fx*(kick*.64+.42*hit)
    const racing=feature?((beat>=240&&beat<360)||beat>=528):plan===story&&beat>=72
    const side=(racing&&feature)?1:index%3===1?-1:1
    const drift=rig==='slide'?sin(k*PI):.041*sin(beat*.75)
    const yaw=side*(.44*drift+.033*sin(beat*.56))
    root.position.set(.64*sin(beat*.34)+side*drift*.81,.002*sin(t*37),0)
    root.rotation.set(.003*kick,yaw,-.026*drift*side,'YXZ')
    const brake=clamp(.92*drift+.47*f.snare_energy+.5*hit)
    update(t,speed,-yaw*.83,brake)
    // In the last movement a second car catches up on the outer lane.
    rival.root.visible=racing
    if(racing){
      const rz=feature?1.38*sin(beat*.16)+.86*cos(beat*.31):beat<=80?mix(-8,-1.45,smooth((beat-72)/8)):
        beat<=94?mix(-1.45,1.38,smooth((beat-80)/14)):
        mix(1.38,-4,smooth((beat-94)/14))
      rival.root.position.set(-3.67+.18*sin(t*2),0,rz)
      rival.root.rotation.y=.019*sin(beat)
      rival.update((distance-rz)/speed,speed,0,.19*kick)
    }
    road(distance,place)
    extra(distance,place,t,beat,fx*(.55*kick+.26*bass+.23*hit))
    spray(t,root,abs(drift),tunnel||coast,speed,storm)
    scene.background.set(tunnel?0x493533:bridge?0x293a59:0x233756)
    scene.fog.color.copy(scene.background);scene.fog.density=tunnel?.023:.012
    scene.environmentRotation.y=.37*sin(beat*1.56)+.26*cos(beat*.8)
    scene.environmentIntensity=(tunnel?.58:.84)+.46*pass+.18*pump
    top.position.set(2.45*cos(beat*PI*.5),5.1,(distance+6)%12-6)
    top.intensity=(tunnel?51:25)*(1+.34*pump)
    key.intensity=(tunnel?.64:.87)+.37*pass
    rim.intensity=tunnel?1.23:.94
    rim.color.set(bridge?0xff3b20:0xff9254)
    key.color.set(0xa3eaff)
    key.position.set(-4,6,3)
    dome.intensity=.55
    if(feature){
      if(place==='arcade'){
        scene.background.set(0x272d42); scene.fog.density=.022
        key.color.set(0x75ecff);rim.color.set(0xff398f);top.intensity*=.57
      }else if(place==='refinery'){
        scene.background.set(0x583025);scene.fog.density=.012
        key.color.set(0xffab6a);rim.color.set(0x41e4ff)
      }else if(coast){
        scene.background.set(0xdb8a75);scene.fog.density=.0045
        key.position.set(2,2,-9);key.color.set(0xffdfac);key.intensity=3.15
        rim.color.set(0xffbb77);dome.intensity=1.68;top.intensity=0
        scene.environmentIntensity=1.28+.18*pump
      }
      if(chapter===3)scene.fog.density*=1.5
      scene.background.lerp(new T.Color(.53,.68,.95),.56*flash)
      scene.fog.color.copy(scene.background)
      key.intensity+=flash*3.3+.36*bass*fx
      rim.intensity+=.52*kick*fx
      scene.environmentIntensity+=flash*.82
      if(!fxLayer)fxLayer=overlay(width,height)
    }
    const anchor=root.position.x
    function aim(x,y,z,tx,ty,tz,fov,roll=0){
      // Portrait is a dedicated camera fit, preserving the car silhouette.
      const fit=aspect<1?(rig==='rim'||rig==='tail'?1.54:1.79):1
      camera.position.set(anchor+tx+(x-tx)*fit,y,tz+(z-tz)*fit)
      if(aspect<1||feature) camera.position.x=Math.min(5.91,Math.max(-5.91,camera.position.x))
      if(bridge&&rig==='high')camera.position.y=Math.min(8.17,camera.position.y)
      if(tunnel)camera.position.y=Math.min(5.62,camera.position.y)
      camera.position.y+=.012*sin(t*8)+.019*pump*sin(t*94)
      camera.position.x+=.018*pump*cos(t*76)
      focus.set(anchor+tx,ty,tz)
      camera.lookAt(focus)
      camera.rotateZ(roll+.003*pump*sin(t*67))
      const tall=rig==='side'||rig==='fly'?Math.max(fov*1.5,86-abs(z)*4):fov*1.48
      camera.fov=(aspect<1?tall:fov)*(1-.032*pump-.024*hit*fx)
      camera.updateProjectionMatrix()
    }
    if(feature)newCamera(rig,k,aim,side,racing)
    switch(rig){
      case 'reveal':aim(mix(2.63,1.31,k),mix(1.06,2.36,k),mix(5.42,7.95,k),-1.3,.77,-.33,39);break
      case 'pair':aim(-1.67,3.98+1.1*k,6.35,-1.73,.3,-.34,43,-.035);break
      case 'duel':aim(mix(1.42,-3.04,k),mix(.58,1.23,k),-7.67,-1.73,.82,0,35,.022);break
      case 'pursuit':aim(side*mix(3.75,1.55,k),mix(1.33,.55,k),mix(5.33,5.05,k),0,.83,.37,32,.015);break
      case 'rim':aim(side*mix(2.49,1.84,k),.35,mix(2.48,.88,k),side*.84,.39,1.4,36,-.076);break
      case 'tail':aim(mix(-1.55,.6,k),.83,mix(3.35,4.4,k),-.22,.78,2.2,32,.014);break
      case 'nose':aim(side*mix(2.25,.72,k),.63,-3.98,side*.23,.66,-1.74,34,.025);break
      case 'slide':aim(side*mix(.38,4.31,k),.61+.52*sin(PI*k),mix(6.47,4.27,k),0,.79,.16,36,-side*.055*drift);break
      case 'lead':aim(side*mix(-2.75,3.12,k),mix(.61,1.24,k),-5.84,0,.87,-.48,31,side*.021);break
      case 'side':aim(-5.68,1.11,mix(-2.52,2.82,k),0,.88,0,33,-.031);break
      case 'rise':aim(1.42+sin(PI*k)*1.75,mix(1.46,6.64,k),4.98,0,.58,.27,42,-.075*k);break
      case 'fly':aim(side*4.87,.67+1.19*k,mix(6.36,-5.48,k),0,.78,.21-.4*k,40,.046*sin(PI*k));break
      case 'away':aim(-1.1,mix(1.23,.49,k),5.26+k*k*23,0,1,0,34);break
    }
    mirror(renderer,camera,distance,root,brake,tunnel,rival.root)
    const grade=feature?[0,1,0,2,0,0][chapter]:plan===story?Math.floor(beat/36):0
    const fade=feature?smooth((300-t)/2.48):smooth((grid.duration_s-t)*2.2)
    finish(scene,camera,t,hit+.21*kick,f.snare_energy,fx,fade,root,grade,rival.root,
      feature?fxLayer(t,beat,f,chapter,storm,flash,fx):null)
  }
}
