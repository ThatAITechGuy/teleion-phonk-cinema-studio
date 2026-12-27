import * as T from 'three'
import {town,route} from './town.js'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
import {environment} from './world.js'
const {min,max,cos,sin,PI,floor}=Math
const V=(...p)=>new T.Vector3(...p), mix=(a,b,u)=>a+(b-a)*u
function smooth(u){u=min(1,max(0,u));return u*u*(3-2*u)}
const rad=x=>x*PI/180
function group(parent,x=0,y=0,z=0){
 const g=new T.Group();g.position.set(x,y,z);parent.add(g);return g
}
const metal=(color,m=.21,r=.35)=>new T.MeshStandardMaterial({color,roughness:r,metalness:m,side:T.DoubleSide})
const glow=color=>new T.MeshBasicMaterial({color})
function put(parent,mesh,mat,x=0,y=0,z=0){
 const o=new T.Mesh(mesh,mat);o.position.set(x,y,z);parent.add(o);return o
}
function box(parent,x,y,z,w,d,h,m,bevel=.035){
 return put(parent,new RoundedBoxGeometry(w,d,h,2,bevel),m,x,y,z)
}
function light(scene,color,x,y,z,power){
 const l=new T.DirectionalLight(color,power);scene.add(l);l.position.set(x,y,z);return l
}
const sceneName=['City at dusk','The closed bridge','A different route','Through quiet streets','Over the river','The east bank','A box of light','The full journey','Back home']
const domeName=['Above the valley','Opening the dome','The refractor','Inside the tube','Tracing the light','Finding focus','Reassembly','Tracking a star','The night sky']
export function archiveTram(renderer,clip=false){
 const scene=new T.Scene(),cam=new T.OrthographicCamera(-20,20,11.25,-11.25,.04,190)
 scene.background=new T.Color(0x101d2d);cam.up.set(0,0,1)
 const sun=light(scene,0xffc490,-8,-11,15,2.55)
 light(scene,0xadcaff,5,6,9,1.4)
 const amb=new T.AmbientLight(0xc8ddff,1.1);scene.add(amb)
 const materials={static:metal(0xffffff,.02,.88),windows:glow(0xffffff),lamps:glow(0xffffff)}
 for(const [name,m] of Object.entries(materials)){
   const list=town.filter(o=>o.group===name)
   const batch=new T.InstancedMesh(new T.BoxGeometry(),m,list.length)
   list.forEach(({pos,size,heading,color},i)=>{
     batch.setMatrixAt(i,new T.Matrix4().makeRotationZ(rad(heading)).scale(V(...size)).setPosition(...pos))
     batch.setColorAt(i,new T.Color(color))
   });scene.add(batch)
 }
 const rail=metal(0x30394b),yellow=metal(0xf59941),lit=glow(0xffdb8f),glass=glow(0xcde6e9)
 const car=group(scene)
 box(car,0,0,.75,1.72,.84,.85,yellow,.09)
 box(car,0,0,1.24,1.84,.94,.13,rail)
 box(car,0,0,.35,1.68,.72,.2,rail)
 for(const s of [-1,1]){
   for(const x of [-.54,0,.54])box(car,x,.427*s,.94,.36,.034,.35,glass)
   for(const x of [-.57,.57])box(car,x,s*.43,.32,.28,.18,.29,rail)
   box(car,.87,s*.27,.65,.025,.16,.16,lit)
 }
 box(car,.87,0,.94,.04,.61,.34,glass)
 box(car,0,0,1.46,.03,.03,.4,rail)
 box(car,0,0,1.66,.7,.03,.03,rail)
 const parcel=group(scene);box(parcel,0,0,0,.44,.44,.44,lit)
 const spill=new T.PointLight(0xffac41,4,3.5);parcel.add(spill)
 const beacon=box(scene,-2,5,1.5,.19,.19,.21,glow(0xff392b))
 const boats=[-1,1].map(s=>{
   const boat=group(scene,s*.65,0,0)
   box(boat,0,0,.09,.57,1.34,.18,metal(0xeee2bb))
   box(boat,0,.05,.26,.4,.5,.22,rail)
   box(boat,0,.05,.46,.48,.6,.08,yellow);return boat
 })
 const people=[[-7.1,-1.3],[-3.4,3.5],[7,3.2],[4.2,-2.1]].map(([x,y],i)=>{
   const g=group(scene);box(g,0,0,.4,.18,.14,.36,metal([0xb98b74,0x779ea2,0xc5a96a,0xac8fa6][i]))
   box(g,0,0,.65,.17,.16,.17,metal(0xdcbd99))
   return t=>g.position.set(x+.5*sin(t*.17+i),y+.4*cos(t*.17+i),0)
 })
 const ripples=Array.from({length:38},(_,i)=>box(scene,-1.25+i%5*.57,-9+i*.48,.075,.2+.17*(i%4),.026,.006,glow(0x76bdc1)))
 const path=route.map(p=>V(...p))
 const edges=path.slice(1).map((b,i)=>{
   const a=path[i],v=b.clone().sub(a),line=group(scene,a.x,a.y,.39)
   line.rotation.z=Math.atan2(v.y,v.x)
   box(line,v.length()/2,0,0,v.length(),.13,.056,glow(0xffcc46))
   return {a,b,line,length:v.length()}
 })
 return (t,f)=>{
   t=min(89.999,t*1.5)
   const shot=floor(t/10),u=t/10-shot,dusk=smooth((t-4)/65)
   let travel=t<30?0:t<40?t-30:t<50?10+1.2*(t-40):min(32,22+t-50)
   let highlight=shot===2?32*smooth(u*10/7):shot===7?32:0
   for(const {a,b,length,line} of edges){
     line.scale.x=min(1,max(.000001,highlight/length));line.visible=highlight>0;highlight-=length
     if(travel>=0){
       car.position.copy(a).lerp(b,min(1,travel/length))
       car.rotation.z=line.rotation.z
     }
     travel-=length
   }
   parcel.position.copy(car.position);parcel.position.z=1.64
   if(t>62)parcel.position.lerp(V(6,6.1,1.06+.06*sin(t*3)),smooth((t-62)/2))
   boats.forEach((boat,i)=>{boat.position.y=sin(t*.07+i*2)*2.6;boat.rotation.z=.19*sin(t*.05+i)})
   ripples.forEach((q,i)=>q.position.y=-9+(i*.48+t*.12)%18)
   people.forEach(go=>go(t))
   beacon.material.color.setRGB(1,.09+.27*(1+sin(4*t)),.03)
   materials.windows.color.setScalar(.08+1.33*smooth((t-51)/15))
   materials.lamps.color.setScalar(.44+.73*dusk)
   sun.intensity=2.32-1.74*dusk+.4*f.kick_energy;amb.intensity=1.16-.75*dusk
   let width=38
   const p=car.position,tgt=V(0,0,.6)
   switch(shot){
    case 0:cam.position.set(29-4*u,-35+3*u,28-u);break
    case 1:cam.position.set(10,-6,11);tgt.set(-1,5,.6);width=17;break
    case 2:cam.position.set(0,-.2,38);tgt.set(0,0,0);width=42;break
    case 3:case 4:case 5:
      cam.position.copy(p).add(shot===4?V(4,-10,14):V(10,-12,13));tgt.copy(p);tgt.z=.76
      width=shot===4?21:shot===5?17:16;break
    case 6:cam.position.set(15-2*u,-4+u,14-u);tgt.set(6,5,1);width=16;break
    case 7:cam.position.set(13,-3,13).lerp(V(29,-31,27),smooth(u));tgt.set(6,5,1).lerp(V(0,0,.6),smooth(u));width=16+23*smooth(u);break
    case 8:cam.position.set(36*cos(rad(-50+17*u)),36*sin(rad(-50+17*u)),28);width=39
   }
   const aspect=renderer.domElement.width/renderer.domElement.height
   if(clip){
     const phi=sin(u*PI)
     if(shot===0){cam.position.set(34*cos(-1.61+u*1.07),34*sin(-1.61+u*1.07),18+9*u);width=41-7*u}
     if(shot===1||shot===6){cam.position.x+=4*phi;cam.position.z-=3*u;width-=4.1*u}
     if(shot===2){cam.position.x=-4+u*8;width=43-8*phi}
     if(shot===3||shot===4||shot===5){
       const ang=-1.51+u*1.56+shot*.1
       cam.position.copy(p).add(V(13*cos(ang),13*sin(ang),12+7*phi))
       width=10.2+5*phi
     }
     if(shot===8){cam.position.set(32*cos(1.48*u),32*sin(1.48*u),20+8*u);width=37+5*u}
     materials.windows.color.multiplyScalar(1+.48*f.bass_energy)
     spill.intensity=5+6*f.kick_energy
   }
   width*=1-.012*f.kick_energy
   cam.left=-width/2;cam.right=width/2;cam.top=width/(2*aspect);cam.bottom=-cam.top
   cam.lookAt(tgt);cam.updateProjectionMatrix();renderer.render(scene,cam)
 }
}

export function restored(renderer,grid,w,h){
 const isTram=grid.preset==='last_tram'
 const names=isTram?sceneName:domeName
 const draw=isTram?archiveTram(renderer):archiveDome(renderer)
 const canvas=document.createElement('canvas');canvas.width=1920;canvas.height=1080
 const c=canvas.getContext('2d'),tex=new T.CanvasTexture(canvas)
 tex.colorSpace=T.SRGBColorSpace;tex.minFilter=T.LinearFilter;tex.generateMipmaps=false
 const plane=new T.Mesh(new T.PlaneGeometry(2,2),new T.MeshBasicMaterial({map:tex,transparent:true,depthTest:false,depthWrite:false}))
 const camera=new T.OrthographicCamera(-1,1,1,-1,0,1)
 const f={kick_energy:0,bass_energy:0,snare_energy:0,drop_impact:0}
 let last=''
 return t=>{
   const n=min(8,floor(t/10))
   draw(t/1.5,f)
   const subtitle=grid.subs.find(([a,b])=>a<=t&&t<b)?.[2]??''
   if(last!==n+subtitle){
     last=n+subtitle
     c.clearRect(0,0,1920,1080)
     const grad=c.createLinearGradient(0,0,0,1080)
     for(const [s,col] of [[0,'#040912c0'],[.14,'#04091200'],[.79,'#04091200'],[1,'#040912da']])grad.addColorStop(s,col)
     c.fillStyle=grad;c.fillRect(0,0,1920,1080)
     c.shadowColor='#030b17';c.shadowBlur=6
     c.font='bold 26px Helvetica Neue, Arial';c.letterSpacing='3px'
     c.textAlign='left';c.fillStyle='#ffdb97';c.fillText(grid.name.toUpperCase(),63,65)
     c.font='500 23px Helvetica Neue, Arial';c.letterSpacing='1px';c.textAlign='right';c.fillStyle='#f8f3e4'
     c.fillText((n+1).toString().padStart(2,'0')+'  /  09      '+names[n],1857,65)
     c.font='500 42px Helvetica Neue, Arial';c.textAlign='center';c.letterSpacing='0px'
     c.fillStyle='#fff';c.fillText(subtitle,960,1003,1680)
     tex.needsUpdate=true
   }
   renderer.autoClear=false;renderer.render(plane,camera);renderer.autoClear=true
 }
}
// Original Motion Lab dimensions, Z-up camera and nine ten-second cues.
export function archiveDome(renderer,clip=false){
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(29,16/9,.05,300)
 scene.background=new T.Color(0x2c485f)
 scene.environment=environment(renderer);scene.environmentIntensity=.48
 cam.up.set(0,0,1)
 const cream=metal(0xe0d5b9),brass=metal(0xd99b48,.78,.23),teal=metal(0x166a76,.56,.245)
 const pine=metal(0x285950),rock=metal(0x506776),glass=metal(0x459ebd,.45,.12),dark=metal(0x1a222e)
 const windows=glow(0xffcb7a),rays=glow(0x8dfaff)
 const sun=light(scene,0xffcf92,-6,-7,12,2.61)
 light(scene,0x83c6ff,7,4,8,2.22);light(scene,0xb2ddff,-4,8,10,1.48)
 const ambient=new T.AmbientLight(0xe8e2e5,.47);scene.add(ambient)
 function cylinder(parent,x,y,z,r,h,mat,n=64,open=false){
    const mesh=put(parent,new T.CylinderGeometry(r,r,h,n,1,open),mat,x,y,z)
    mesh.rotation.x=PI/2;return mesh
 }
 function ring(parent,y,z,r,diam,m){return put(parent,new T.TorusGeometry(r,diam,12,72),m,0,y,z)}
 function rod(parent,a,b,r,mat){
   const line=b.clone().sub(a),mesh=cylinder(parent,0,0,0,r,line.length(),mat,12)
   mesh.position.lerpVectors(a,b,.5);mesh.quaternion.setFromUnitVectors(V(0,1,0),line.normalize())
   return mesh
 }
 const land=group(scene)
 cylinder(land,0,0,-.35,7.4,.7,rock);cylinder(land,0,0,.015,7.35,.1,metal(0x537468))
 for(let i=0;i<11;i++)box(land,0,-3-i*.36,.1,1,.28,.12,metal(0x9a856f))
 for(const [x,y,h] of [[-4,2.8,3.7],[-2.5,4.7,4.5],[.4,5.7,3.4],[3.7,4,3.9],[5,1.8,2.3]]){
   const o=put(land,new T.ConeGeometry(1.6,h,5),rock,x,y,h/2);o.rotation.x=PI/2;o.rotation.y=x
 }
 let seed=811
 const random=()=>(seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296
 for(let i=0;i<19;i++){
   const a=2*PI*i/19,r=4.4+random()*1.9,x=cos(a)*r,y=sin(a)*r,h=.7+random()
   if(Math.abs(x)<1.1&&y<0)continue
   cylinder(land,x,y,h*.25,.06,h*.5,dark,10)
   for(let j=0;j<3;j++)put(land,new T.ConeGeometry(h*(.32-j*.065),h*.55,9),pine,x,y,h*(.42+j*.2)).rotation.x=PI/2
 }
 cylinder(land,0,0,1.15,2.55,2.1,cream,96,true)
 ring(land,0,.25,2.52,.09,brass);ring(land,0,2.2,2.56,.12,teal)
 box(land,0,-2.52,1,1,.15,1.7,teal,.09)
 box(land,0,-2.62,1.24,.6,.035,.72,windows)
 for(const angle of [-155,-105,-40,30,90,145]){
   const a=rad(angle)
   box(land,2.56*cos(a),2.56*sin(a),1.2,.05,.22,.66,windows).rotation.z=a
 }
 const domes=[-1,1].map(s=>{
   const d=put(land,new T.SphereGeometry(2.65,64,32,s>0?PI/2:-PI/2,PI,0,PI/2),teal,0,0,2.2)
   d.rotation.x=PI/2;return d
 })
 cylinder(scene,0,0,1.25,.48,2.35,cream);cylinder(scene,0,0,2.52,.75,.25,brass)
 const swivel=group(scene,0,0,2.65),aim=group(swivel,0,0,1.18)
 for(const s of [-1,1]){
   box(swivel,s*.65,0,.65,.23,.45,1.25,teal,.09)
   cylinder(swivel,.66*s,0,1.18,.25,.24,brass).rotation.set(0,0,PI/2)
 }
 const parts=[]
 function part(y,r,len,m,offset,kind){
   const obj=group(aim,0,y,0)
   cylinder(obj,0,0,0,r,len,m,72,true).rotation.x=0
   cylinder(obj,0,0,0,r-.054,len,dark,72,true).rotation.x=0
   for(const s of [-1,1]){
    put(obj,new T.RingGeometry(r-.054,r,72),m,0,s*len/2,0).rotation.x=PI/2
    ring(obj,s*(len/2-.03),0,r,.026,brass).rotation.x=PI/2
   }
   parts.push({obj,y,offset,kind})
   return obj
 }
 const cell=part(-1.5,.63,.3,brass,-2.1,'cell')
 put(cell,new T.SphereGeometry(.5,64,24),glass,0,-.14,0).scale.y=.19
 part(-.92,.55,.85,teal,-.85,'barrel');part(-.03,.55,.85,teal,0,'barrel');part(.86,.55,.85,teal,.85,'barrel')
 const focus=part(1.48,.32,.35,dark,1.8,'focus')
 cylinder(focus,.41,0,0,.18,.18,dark).rotation.set(0,0,PI/2)
 part(1.84,.2,.48,brass,2.4,'focus')
 const beams=group(aim)
 for(const x of [-.36,0,.36]){
   rod(beams,V(x,-4.7,0),V(x,-1.64,0),.014,rays)
   rod(beams,V(x,-1.64,0),V(0,1.55,0),.014,rays)
 }
 put(beams,new T.SphereGeometry(.067,24,16),rays,0,1.55,0)
 const stars=[]
 for(let i=0;i<3600;i++)stars.push(...V(random()-.5,random()-.5,random()-.5).normalize().multiplyScalar(98).toArray())
 const sky=new T.Points(new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(stars,3)),new T.PointsMaterial({size:.19,transparent:true,color:0xd4efff}))
 scene.add(sky)
 const shots=[
  [[14,-18,11],[11,-16,9],[0,0,2.1],46],[[10,-13,9],[8,-12,8.7],[0,0,3],53],[[6,-9,7.4],[7,-8,6.2],[0,0,3.8],58],
  [[8,-10,6.6],[10,-9,7.3],[0,0,3.9],44],[[10,-.2,5.4],[10,.4,5.2],[0,-.6,4],42],[[8,3.8,5.4],[7,2.2,5],[0,.8,3.9],53],
  [[9,-11,7],[8,-10,6.8],[0,0,3.7],45],[[11,-14,10],[13,-16,10.6],[0,0,2.8],49],[[14,-18,11],[20,-25,14],[0,0,2],47]]
 return (time,f)=>{
   const t=min(89.999,time*1.5),shot=floor(t/10),u=t/10-shot
   const night=smooth((t-62)/19),open=smooth((t-10)/5)
   const [a,b,target,lens]=shots[shot]
   cam.position.lerpVectors(V(...a),V(...b),smooth(u))
   if(clip){
     const ang=(shot%2?1:-1)*(.54-.98*u)*(shot===4?.24:1)
     cam.position.applyAxisAngle(V(0,0,1),ang)
     if(shot===8){cam.position.z+=9*u;target[2]=2+6*u*u}
   }
   cam.lookAt(V(...target));cam.aspect=renderer.domElement.width/renderer.domElement.height
   cam.fov=2*Math.atan(18/lens/cam.aspect)*180/PI*(clip?1.06-.024*f.kick_energy:1);cam.updateProjectionMatrix()
   sun.intensity=2.61-night*1.76;ambient.intensity=.47-.28*night
   scene.background.set(0x283f55).lerp(new T.Color(0x061125),night)
   sky.material.opacity=clip?.31+.69*night:night
   land.visible=t<30||t>=60
   domes.forEach((d,i)=>d.position.set((i*2-1)*3.06*open,0,2.2-.12*open))
   swivel.position.z=2+.65*open
   swivel.rotation.z=rad(t<60?-25+12*sin(t*.035):-25-13*smooth((t-65)/12))
   aim.rotation.x=rad(-18-31*smooth((t-65)/12))
   const spread=shot===3?smooth(u*2.5):shot===6?1-smooth(u*2.5):0
   beams.visible=shot===4||shot===5
   for(const {obj,y,offset,kind} of parts){
     obj.position.y=y+offset*spread+(kind==='focus'&&shot===5?.25*sin(12*u)*(1-smooth((u-.5)/.3)):0)
     obj.visible=!(beams.visible&&kind==='barrel'||shot===4&&kind==='focus')
   }
   renderer.render(scene,cam)
 }
}
