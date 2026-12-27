import * as T from 'three'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
import {createCar} from '../car.js'
import {lens} from './lens.js'
const {sin,cos,PI,abs,pow,exp}=Math
const V=(...v)=>new T.Vector3(...v)
const TAU=PI*2
const mod=(x,m)=>x-m*Math.floor(x/m)
const glow=(r,g,b)=>new T.MeshBasicMaterial({color:new T.Color(r,g,b)})
const vinyl=(color,roughness=.47,metalness=.07)=>new T.MeshStandardMaterial({color,roughness,metalness})
function box(parent,pos,dims,m,bevel=0){
 const o=new T.Mesh(bevel?new RoundedBoxGeometry(...dims,3,bevel):new T.BoxGeometry(...dims),m)
 o.position.set(...pos);parent.add(o);return o
}
function tube(parent,points,r,m){
 const curve=new T.CatmullRomCurve3(points.map(p=>V(...p)))
 const obj=new T.Mesh(new T.TubeGeometry(curve,36,r,10,false),m)
 parent.add(obj);return obj
}
function labelTexture(speed,rpm){
 const c=document.createElement('canvas')
 c.width=c.height=768
 const p=c.getContext('2d')
 p.translate(384,384)
 const bg=p.createRadialGradient(0,0,188,0,0,376)
 bg.addColorStop(0,'#0c0707');bg.addColorStop(1,'#1c1212')
 p.fillStyle=bg;p.fillRect(-384,-384,768,768)
 const limits=speed?12:rpm?8:4,sub=speed?4:5
 for(let i=0;i<=limits*sub;i++){
    p.save()
    const a=(i/(limits*sub)-.5)*4.41
    const red=rpm&&i>=33
    p.strokeStyle=red?'#ff3403':'#ffb358'
    p.lineWidth=i%sub===0?12:5
    p.rotate(a)
    p.beginPath();p.moveTo(0,-349);p.lineTo(0,i%sub===0?-289:-326);p.stroke()
    if(i%sub===0){
       p.translate(0,-237);p.rotate(-a)
       p.fillStyle=red?'#fa3405':'#ffcf7e'
       p.font='600 56px Helvetica Neue,Arial'
       p.textAlign='center';p.textBaseline='middle'
       p.fillText(String(i/sub*(speed?20:rpm?1:25)),0,0)
    }
    p.restore()
 }
 p.textAlign='center';p.font='bold 36px Helvetica Neue, Arial'
 p.fillStyle='#ffbb73';p.fillText(speed?'km/h':rpm?'×1000 r/min':'TEMP',0,111)
 if(speed){p.fillStyle='#3e180a';p.fillRect(-138,163,276,65);p.fillStyle='#ffca87';p.font='48px Menlo';p.fillText('1 8 6 4 1 3',0,212,255)}
 const map=new T.CanvasTexture(c)
 map.colorSpace=T.SRGBColorSpace;map.anisotropy=8;return map
}
function cabin(scene){
 const dark=vinyl(0x14171b,.69),edge=vinyl(0x262932,.36,.24),rubber=vinyl(0x0f0c0c,.88)
 const steel=vinyl(0x6e716f,.39,.81)
 const dashboard=new T.Group();scene.add(dashboard)
 const warm=glow(1.2,.115,.008)
 function dial(x,y,z,r,which){
   const dial=new T.Group();dashboard.add(dial)
   dial.position.set(x,y,z);dial.rotation.x=-.14
   const ring=new T.Mesh(new T.TorusGeometry(r,.005,14,64),edge)
   dial.add(ring)
   const face=new T.Mesh(new T.CircleGeometry(r,80),new T.MeshBasicMaterial({map:labelTexture(which===0,which===1)}));dial.add(face)
   const needle=new T.Group();dial.add(needle)
   box(needle,[0,r*.335,.004],[.0028,r*.93,.0017],warm)
   const hub=new T.Mesh(new T.CircleGeometry(r*.143,30),edge);hub.position.z=.006;dial.add(hub)
   return (fraction)=>{needle.rotation.z=(.5-fraction)*4.41}
 }
 // Right-hand drive vintage instrument binnacle. All dimensions are metres.
 box(dashboard,[0,.817,-.55],[1.67,.31,.64],dark,.045)
 box(dashboard,[-.291,.889,-.49],[.47,.254,.432],rubber,.067)
 const rpm=dial(-.38,.94,-.259,.067,1),mph=dial(-.23,.94,-.259,.067,0),temp=dial(-.117,.929,-.259,.031,2)
 tube(dashboard,[[-.513,.966,-.241],[-.469,1.022,-.23],[-.32,1.037,-.227],[-.163,1.03,-.23],[-.074,.997,-.24],[-.067,.958,-.24]],.017,dark)
 for(let i=0;i<8;i++)box(dashboard,[.176,.888+i*.009,-.213],[.29,.004,.029],edge,.002)
 for(const x of [.033,.176,.319])box(dashboard,[x,.919,-.213],[.007,.089,.033],steel,.003)
 box(dashboard,[.17,.82,-.197],[.25,.038,.014],edge,.003)
 for(let i=0;i<12;i++)box(dashboard,[.09+i*.014,.827,-.188],[.006,.014,.003],i<8?warm:dark)
 const steering=new T.Group();dashboard.add(steering)
 steering.position.set(-.29,.865,-.092);steering.rotation.x=-.18
 const wheel=new T.Mesh(new T.TorusGeometry(.173,.0189,24,120),rubber)
 steering.add(wheel)
 box(steering,[0,0,0],[.115,.082,.057],dark,.022)
 for(const a of [0,PI,PI*1.5]){
   const o=box(steering,[.123*cos(a),.123*sin(a),0],[.137,.03,.014],edge,.005);o.rotation.z=a
 }
 for(const s of [-1,1]){
   const pillar=box(dashboard,[s*.741,1.225,-.6],[.093,.8,.086],dark,.016)
   pillar.rotation.x=.72;pillar.rotation.z=s*.142
   const bevel=box(dashboard,[s*.738,1.214,-.609],[.108,.8,.075],edge,.022)
   bevel.rotation.copy(pillar.rotation)
 }
 const roof=box(dashboard,[0,1.647,-.406],[2.46,.105,.38],dark,.025)
 box(dashboard,[.016,.824,-.26],[1.77,.29,.28],dark,.03)
 for(const s of [-1,1]){
   box(dashboard,[s*.83,.825,-.31],[.12,.318,1.52],dark,.02)
   box(dashboard,[s*.838,.982,-.3],[.085,.061,1.46],edge,.014)
 }
 tube(dashboard,[[-.67,.971,-.297],[-.53,1.023,-.27],[-.42,1.08,-.227],[-.255,1.095,-.238],[-.12,1.047,-.27],[.025,.985,-.287],[.71,.985,-.29]],.013,edge)
 for(const [x,y] of [[-.17,.894],[-.21,.873],[-.23,.873],[-.25,.873],[-.12,.873],[.26,.87],[.21,.87]]){
   box(dashboard,[x,y,-.209],[.013,.006,.002],warm)
 }
 const dim=glow(.109,.037,.012)
 for(let j=0;j<8;j++)box(dashboard,[.117+j*.023,.816,-.185],[.006,.009,.003],dim)
 const facing=box(dashboard,[.393,.831,-.25],[.49,.141,.091],edge,.02)
 box(dashboard,[.378,.851,-.178],[.482,.004,.003],dim,.0008)
 const mirrorFrame=box(dashboard,[-.829,1.055,-.54],[.17,.095,.21],edge,.039)
 mirrorFrame.rotation.y=.23
 
 const mirror=box(dashboard,[.048,1.389,-.55],[.246,.073,.024],rubber,.014)
 mirror.rotation.y=-.157
 const mirrorTex=new T.WebGLRenderTarget(384,112,{type:T.HalfFloatType})
 const tex=mirrorTex.texture
 tex.repeat.x=-1;tex.offset.x=1
 const reflect=new T.MeshBasicMaterial({map:tex,color:0x9facca})
 box(dashboard,[.046,1.39,-.536],[.232,.059,.016],reflect,.012).rotation.y=-.157
 box(dashboard,[-.828,1.054,-.48],[.151,.073,.019],reflect,.016).rotation.y=.23
 const rear=new T.PerspectiveCamera(24,3.43,.064,900)
 rear.position.set(0,1.22,0)
 rear.lookAt(-.6,1.39,13)
 box(dashboard,[.056,1.447,-.607],[.034,.12,.038],rubber,.008)
 const lamp=new T.PointLight(0xff6224,.14,1.44,2);lamp.position.set(-.23,.97,-.023);dashboard.add(lamp)
 const fill=new T.DirectionalLight(0x5179a5,.99);fill.position.set(1,5,2);scene.add(fill)
 const gleam=new T.PointLight(0xffaa45,.51,2,2);gleam.position.set(-.82,1.51,-.43);scene.add(gleam)
 return (t,renderer)=>{
   dashboard.visible=false
   renderer.setRenderTarget(mirrorTex)
   renderer.render(scene,rear);renderer.setRenderTarget(null)
   dashboard.visible=true
   rpm(.392+.024*sin(t*.31)+.004*sin(t*2.8));mph(.442+.011*sin(t*.31));temp(.435)
   wheel.rotation.z=.018*sin(t*.41)
   gleam.intensity=.098+.52*pow(.5+.5*cos(TAU*(t/2.25+.18)),9)
 }
}
function cosmos(scene,starMap,m31){
 const shader=new T.ShaderMaterial({side:T.BackSide,depthWrite:false,
   uniforms:{stars:{value:starMap},spiral:{value:m31}},
   vertexShader:`varying vec3 dir;void main(){dir=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);}`,
   fragmentShader:`
   varying vec3 dir;
   uniform sampler2D stars,spiral;
   float noise(vec2 p){vec3 a=fract(p.xyx*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);return fract((a.x+a.y)*a.z);}
   float shape(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
     return mix(mix(noise(i),noise(i+vec2(1,0)),f.x),mix(noise(i+vec2(0,1)),noise(i+1.),f.x),f.y);}
   void main(){
     vec3 ray=normalize(dir);
     vec2 uv=vec2(atan(ray.x,-ray.z)*.15915494+.5,asin(ray.y)*.31830989+.5);
     vec2 p=ray.xy/max(.01,-ray.z);
     vec3 base=texture2D(stars,vec2(uv.x,uv.y-.09+ray.x*.091)).rgb;
     float q=.5*(shape(uv*32.)+shape(uv*105.));float height=max(ray.y,0.);
     vec3 c=mix(vec3(.038,.148,.225),vec3(.0006,.003,.021),smoothstep(.0,.38,height))*(.5+.57*q);
     c+=vec3(.198,.022,.016)*exp(-23.*height);
     c+=base*vec3(.097,.159,.365)*(.43+q);
     vec2 loc=mat2(.10,-.995,.995,.10)*(p-vec2(-.095,.206))/.683;
     vec3 andromeda=texture2D(spiral,loc+.5).rgb;
     float cloud=1.-smoothstep(.272,.51,length(loc));
     c+=cloud*(andromeda*andromeda*vec3(1.67,.65,.84)+andromeda*vec3(.31,.087,.17));
     c+=exp(-68.*length(loc))*vec3(1.,.75,.49);
     float ridge=.024+.034*shape(vec2(p.x*7.,1.2))+.017*shape(vec2(p.x*20.,3.))+.005*shape(vec2(p.x*117.,2.))+abs(p.x)*.04;
     c=mix(vec3(.009,.016,.028),c,smoothstep(ridge-.001,ridge+.001,height));
     gl_FragColor=vec4(c,1.);
   }`})
 const sky=new T.Mesh(new T.SphereGeometry(780,36,24),shader)
 sky.renderOrder=-5;sky.frustumCulled=false;scene.add(sky)
}
export async function production(renderer,opts){
 const {w,h}=opts
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(63,w/h,.024,950)
 const loader=new T.TextureLoader()
 const [sky,galaxy,tar]=await Promise.all(['sky.jpg','m31.jpg','asphalt_02_diff_2k.jpg'].map(img=>loader.loadAsync('./assets/'+img)))
 tar.wrapS=tar.wrapT=T.RepeatWrapping;tar.anisotropy=12
 const clock={value:0}
 const road=new T.Mesh(new T.PlaneGeometry(140,1340),new T.ShaderMaterial({uniforms:{clock,tar:{value:tar}},
   vertexShader:`varying vec3 p;void main(){p=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(p,1.);}`,
   fragmentShader:`
   varying vec3 p;uniform float clock;uniform sampler2D tar;
   void main(){
     float x=p.x+.24,z=-p.z,s=z+clock*30.;
     float asphalt=texture2D(tar,vec2(x,s)/4.).r;
     float a=abs(x);
     vec3 c=vec3(.004,.009,.014)*(.49+asphalt);
     float shine=exp(-pow(abs(x*.14),2.));
     c+=vec3(.036,.047,.07)*shine*exp(-pow(abs((z-9.)/14.),2.))*(.34+asphalt);
     float line=1.-smoothstep(.056,.083,abs(a-1.92));
     float side=1.-smoothstep(.071,.102,abs(a-5.99));
     float dashed=1.-smoothstep(3.9,4.2,mod(s,12.));
     c+=vec3(1.,.8,.54)*(dashed*line+side)*(.59+asphalt)*.77;
     c+=vec3(.32,.069,.012)*exp(-pow(abs((mod(s+12.,67.5)-12.)*.104),2.))*smoothstep(.6,5.,a)*(.35+asphalt);
     if(a>6.61)c*=.16;
     gl_FragColor=vec4(mix(c,vec3(.015,.033,.047),smoothstep(37.,342.,z)),1.);
   }`}))
 road.rotation.x=-PI/2;road.position.z=-400;scene.add(road)
 cosmos(scene,sky,galaxy)
 const controls=cabin(scene)
 for(let i=0;i<7;i++){
   const x=i%2===0?3.8:-3.61
   const z=11+19*i
   box(scene,[x,.76,z],[1.85,1.24,3.8],vinyl(0x141518),.22)
   for(let s of [-1,1])box(scene,[x+s*.62,.62,z-1.91],[.44,.14,.08],glow(2.9,3.16,3.31))
 }
 const frost=new T.HemisphereLight(0x63789d,0x131017,.53);scene.add(frost)
 const needle=document.createElement('canvas')
 needle.width=320;needle.height=768
 const ctx=needle.getContext('2d')
 ctx.fillStyle='#ffffff';ctx.strokeStyle='#ffffff'
 let seedP=52691
 const jitter=()=>(seedP=Math.imul(1664525,seedP)+1013904223>>>0)/4294967296
 ctx.fillRect(156,24,9,744)
 for(let i=0;i<114;i++){
   const k=i/114,y=17+666*k
   for(const side of [-1,1]){
    const width=side*(.5+.61*jitter())*(12+122*k)
    ctx.beginPath();ctx.moveTo(159,y);ctx.quadraticCurveTo(160+width*.46,y+11,160+width,y+15+39*k);ctx.lineWidth=2+k*5;ctx.stroke()
    for(let j=0;j<22;j++){
       const h=j/22,x=160+width*h,cy=y+h*(15+39*k)
       ctx.beginPath();ctx.moveTo(x,cy);ctx.lineTo(x+side*(3+10*jitter()+4*k),cy-8-(jitter()*(13+47*k))*(1.-h*.74))
       ctx.stroke()
    }
   }
 }
 const pineTex=new T.CanvasTexture(needle)
 const pines=new T.PlaneGeometry(1,1),mat=new T.MeshBasicMaterial({map:pineTex,color:0x060c17,side:T.DoubleSide,alphaTest:.28})
 
 const pineMesh=new T.InstancedMesh(pines,mat,2*192*2)
 const posts=new T.InstancedMesh(new T.BoxGeometry(),glow(.026,.033,.052),2*222)
 const rails=glow(.038,.044,.052)
 const row=[new T.Group(),new T.Group()]
 const lamp=glow(6.14,1.69,.31)
 for(const side of [-1,1]){
   const g=row[(side+1)/2];scene.add(g)
   for(let i=-1;i<8;i++){
     const z=-i*67.5
     box(g,[side*7.52,4.25,z],[.168,8.5,.168],rails)
     box(g,[side*6.24,8.34,z],[2.79,.14,.161],rails)
     box(g,[side*5.16,8.23,z],[1.3,.108,.55],lamp)
     for(let j=0;j<7;j++)box(g,[side*6.47,.64,z-j*67.5/7],[.084,.115,.258],side===1?lamp:glow(.95,.32,.086))
   }
   for(let h of [.41,.62])box(scene,[side*6.62,h,-240],[.142,.092,540],rails)
 }
 let seed=7221;const r=()=>(seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296
 let k=0
 const M=new T.Matrix4()
 for(let s of [-1,1]){
   for(let i=0;i<192;i++){
     const x=s*(10+r()*8),h=3+pow(r(),1.4)*11,z=-i*2.34375
     for(let l=0;l<2;l++){
       const w=h*(.235-l*.04)
       M.makeRotationY(l*PI*.5+.2+r()*.64).scale(V(h*.49,h,1)).setPosition(x,h*.48,z)
       pineMesh.setMatrixAt(k++,M)
     }
   }
 }
 for(let i=0;i<444;i++)posts.setMatrixAt(i,M.makeScale(.094,.81,.137).setPosition(i%2?6.62:-6.62,.4,-Math.floor(i/2)*2.5))
 pineMesh.frustumCulled=posts.frustumCulled=false
 scene.add(pineMesh,posts)
 const drivers=[createCar(),createCar(),createCar()]
 drivers.forEach(({root},i)=>{
    root.traverse(o=>{
      if(o.isMesh&&o.material.metalness===.74)o.material.color.set([0x53201c,0x262d3a,0x1d2423][i])
    })
    scene.add(root)
 })
 scene.fog=new T.FogExp2(0x22354d,.0056)
 const optics=lens(renderer,w,h,opts)
 return t=>{
  for(let i=0;i<(opts.samples||1);i++){
   const u=t+((i+.5)/(opts.samples||1)-.5)/45
   const b=TAU*u/180,travel=u*30
   clock.value=u;controls(u,renderer)
   const horizontal=.022*sin(b*19)+.011*cos(b*53)
   camera.position.set(-.28+horizontal,1.192+.0018*sin(b*117),.334)
   camera.lookAt(.29+.92*sin(b*7),-.97+.68*sin(b*4),-42)
   camera.rotateZ(.0034*cos(b*11))
   row[0].position.z=mod(travel,67.5)
   row[1].position.z=mod(travel+33.75,67.5)
   posts.position.z=mod(travel,2.5)
   pineMesh.position.z=mod(travel,225.)
   drivers.forEach(({root,update},i)=>{
     const d=i===0?23+8*sin(3*b)+2*cos(14*b):i===1?48+38*sin(5*b):118+71*cos(8*b)
     root.position.set([.31,3.86,-3.98][i]+.19*sin(b*11+i),0,-d)
     update(u,30,0,.014)
     root.rotation.y=.008*sin(11*b+i)
   })
   optics.expose(scene,camera,i,opts.samples||1)
  }
  optics.develop(camera,{focus:6.2,iris:28,ev:opts.ev??1.12,grain:1.35,bloom:1.32,wb:[.96,.978,1.125],clock:t},opts.samples||1)
 }
}
