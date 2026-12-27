// Continuous road in world coordinates. Stations are measured along -Z.
// Ribbons, barrier posts, trees, chassis and cameras use the same local frame.
import * as T from 'three'
import {createCar} from './car.js'
import {environment} from './world.js'
const {cos,sin,PI,abs,atan2,min,max,sqrt}=Math
const V=(...args)=>new T.Vector3(...args)
function x(d){return 36*sin(d*.012)+13*sin(d*.026)+23*sin(d*.007)}
function y(d){return 2.4*sin(d*.018)+1.5*sin(.038*d)}
function dir(d){return -Math.atan((x(d+.25)-x(d-.25))*2)}
function point(d,side=0,up=0){
 const a=dir(d)
 return V(x(d)+side*cos(a),y(d)+up,-d-side*sin(a))
}
const noise=`
 float hash(vec2 v) {vec3 p=fract(v.xyx*.1031);p+=dot(p,p.yzx+33.33);return fract((p.x+p.y)*p.z);}
 float noise(vec2 v){vec2 f=fract(v);f=f*f*(3.-2.*f);vec2 b=floor(v);return mix(mix(hash(b),hash(b+vec2(1,0)),f.x),mix(hash(b+vec2(0,1)),hash(b+1.),f.x),f.y);}
`
function landscape(scene,city,uniforms){
 const sky=new T.Mesh(new T.SphereGeometry(900,40,24),new T.ShaderMaterial({
   side:T.BackSide,depthWrite:false,uniforms,vertexShader:`
   varying vec3 dir;
   void main(){dir=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);}`,
   fragmentShader:`
   varying vec3 dir;
   uniform vec3 sun;
   uniform float hour;
   uniform bool city;
   ${noise}
   void main(){
     vec3 d=normalize(dir);float h=max(.0,d.y);
     float r=length(d-sun);
     vec3 top=mix(vec3(.012,.11,.29),vec3(.009,.004,.047),hour);
     vec3 edge=mix(vec3(1.,.53,.31),vec3(.32,.073,.21),hour);
     vec3 c=mix(edge,top,1.-exp(-h*4.7));
     if(city)c=mix(vec3(.19,.028,.23),vec3(.003,.004,.03),smoothstep(.0,.51,h));
     vec2 uv=d.xz/(.08+h)*vec2(1.3,4.);
     float clouds=noise(uv)*.53+noise(uv*2.1)*.27+noise(uv*4.3)*.14+noise(uv*9.)*.06;
     c=mix(c,c*.41+(city?vec3(.056,.022,.062):vec3(.81,.34,.24))*(1.-hour*.72),smoothstep(.48,.83,clouds)*smoothstep(.0,.24,h));
     vec3 light=city?vec3(.51,.7,1.):vec3(1.,.6,.32);
     c+=light*(.24*exp(-6.*r)+.37*exp(-16.*r)+vec3(2.)*(1.-smoothstep(.056,.058,r)));
     c+=smoothstep(.14,.53,h)*step(.997,hash(floor(d.xy*1200.)))*hour*.34;
     gl_FragColor=vec4(c,1.);
     #include <colorspace_fragment>
   }`}))
 sky.frustumCulled=false;sky.renderOrder=-5;scene.add(sky)
 if(city)return
 const sea=new T.Mesh(new T.PlaneGeometry(2400,3700),new T.ShaderMaterial({uniforms,
  vertexShader:`varying vec3 pos;void main(){pos=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);}`,
  fragmentShader:`varying vec3 pos;uniform vec3 sun;uniform float hour,time;
   ${noise}
   void main(){
     vec2 q=pos.xz*vec2(.24,1.4);
     float w=noise(q+time*.8)*.3+noise(q*2.8-time)*.36+noise(q*8.)*.34;
     vec3 v=normalize(pos-cameraPosition);
     float s=length(v.xz-sun.xz);
     vec3 c=mix(vec3(.017,.16,.23),vec3(.039,.05,.14),hour)*(.35+w);
     c+=vec3(1.,.45,.19)*(exp(-s*8.)*.41+step(.59,w)*exp(-s*14.)*3.8);
     gl_FragColor=vec4(mix(c,vec3(.76,.41,.3)*(1.-.73*hour),smoothstep(90.,650.,length(pos-cameraPosition))),1.);
     #include <colorspace_fragment>
   }`}))
 sea.rotation.x=-PI/2;sea.position.set(0,-9,-850);scene.add(sea)
}
function highway(scene,city,U){
 function ribbon(a,b,h1,h2,material){
   const p=[],uv=[],ix=[]
   for(let i=0;i<=1250;i++){
     const d=i*2-350
     p.push(...point(d,a,h1).toArray(),...point(d,b,h2).toArray());uv.push(a,d,b,d)
     if(i){const j=2*i;ix.push(j-2,j-1,j,j,j-1,j+1)}
   }
   const g=new T.BufferGeometry()
   g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
   g.setIndex(ix);g.computeVertexNormals()
   scene.add(new T.Mesh(g,material))
 }
 for(const s of [-1,1]){
   const guard=new T.MeshStandardMaterial({color:city?0x292742:0x646377,roughness:.61,side:T.DoubleSide})
   const strip=new T.MeshBasicMaterial({color:city?(s<0?0xff205a:0x32d9ff):0xffc88d,side:T.DoubleSide})
   ribbon(s*6.48,s*6.48,-1,.52,guard);ribbon(s*6.48,s*6.71,.52,.52,guard)
   ribbon(s*6.45,s*6.45,.34,city?.42:.36,strip)
   ribbon(s*6.48,s*6.48,-1,-1.45,guard)
   for(const h of [.79,1.04])ribbon(s*6.52,s*6.52,h,h+.062,guard)
 }
 const road=new T.ShaderMaterial({uniforms:U,side:T.DoubleSide,
  vertexShader:`varying vec2 st;varying vec3 pos;void main(){st=uv;pos=position;gl_Position=projectionMatrix*viewMatrix*vec4(position,1.);}`,
  fragmentShader:`
    varying vec2 st;varying vec3 pos;uniform float time,hour,pump;uniform vec2 car,rival;uniform vec3 sun,haze;uniform bool city;
    ${noise}
    vec3 lamps(vec2 q){
       float dx=abs(q.x)-.66;
       float front=exp(-dx*dx*.96-pow(abs((q.y-5.)*.31),2.));
       float back=exp(-dx*dx*4.-pow(abs((q.y+2.28)*.79),2.));
       return vec3(.16,.32,.54)*front+vec3(.59,.007,.009)*back;
    }
    float ao(vec2 q){return smoothstep(.51,1.32,length(pow(abs(q)*vec2(.92,.42),vec2(3.))));}
    void main(){
      float x=abs(st.x),z=st.y;
      vec3 d=normalize(pos-cameraPosition);
      float dist=length(pos-cameraPosition);
      float g=noise(st*vec2(71.,4.))*.38+noise(st*vec2(9.,1.3))*.32+.29;
      vec3 c=city?vec3(.012,.012,.036):mix(vec3(.129,.12,.145),vec3(.034,.024,.071),hour);
      float fw=max(.015,fwidth(st.x));
      float lines=1.-smoothstep(.044,.067+fw,abs(x-1.96));
      c+=vec3(.8,.83,.91)*lines*step(mod(z,10.),3.46);
      c+=vec3(.94,.56,.15)*(1.-smoothstep(.061,.08+fw,abs(x-5.91)));
      c+=lamps(st-car)+lamps(st-rival);
      if(city){
        c+=(st.x>0.?vec3(.021,.39,.68):vec3(.7,.014,.1))*(.32+.5*pump)*exp(-abs(6.4-x)*.58);
        c+=vec3(.12,.24,.4)*pow(abs(cos(z*.15708)),9.)*smoothstep(1.,6.,x);
      }else c+=vec3(1.,.52,.23)*pow(max(0.,dot(sun.xz,d.xz)),23.)*.39;
      c*=g*mix(.06,1.,ao(st-car)*ao(st-rival));
      c=mix(c,haze,smoothstep(62.,city?193.:310.,dist));
      gl_FragColor=vec4(c,1.);
      #include <colorspace_fragment>
    }`})
 ribbon(-6.5,6.5,0,0,road)
}
function populate(scene,city){
 let seed=4123
 function r(){return (seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296}
 const std=new T.MeshStandardMaterial({roughness:.72,metalness:.15,flatShading:true}),lit=new T.MeshBasicMaterial()
 const cube=new T.BoxGeometry(),rock=new T.DodecahedronGeometry(1,0),pine=new T.ConeGeometry(1,1,7)
 const batches=new Map()
 let cell=0
 function add(g,m,p,w,h,d,color,angle=0,rz=0){
   let id=cell+'-'+g.id+'-'+m.id
   if(!batches.has(id))batches.set(id,{g,m,arr:[]})
   const mat=new T.Matrix4().makeRotationFromEuler(new T.Euler(0,angle,rz)).scale(V(w,h,d)).setPosition(p)
   batches.get(id).arr.push([mat,new T.Color(color)])
 }
 const panels=[]
 if(city)for(let j=0;j<4;j++){
   const tex=document.createElement('canvas');tex.width=256;tex.height=512
   const c=tex.getContext('2d')
   c.fillStyle='#080919';c.fillRect(0,0,256,512)
   for(let i=0;i<512;i+=9){
     const active=r()*.68
     for(let a=2;a<255;a+=9){
       c.fillStyle=r()<active?(r()>.81?'#ffce95':['#84d6ff','#ff9fce','#d3abff','#7eafff'][j]):'#262849'
       c.globalAlpha=.24+r()*.76;c.fillRect(a,i,6,5)
     }
   }
   const m=new T.CanvasTexture(tex);m.colorSpace=T.SRGBColorSpace;m.anisotropy=4
   panels.push(new T.MeshBasicMaterial({map:m}))
 }
 for(let d=-300;d<2100;d+=4){
   cell=Math.floor(d/128)
   const a=dir(d)
   for(const s of [-1,1]){
     const box=(offset,h,w,H,D,col,m=std)=>add(cube,m,point(d,s*offset,h),w,H,D,col,a)
     box(6.55,.8,.089,.62,.086,0x292638)
     if(d%12===0)box(6.4,.62,.18,.15,.28,s===1?0xff854d:0x88f6ff,lit)
     if(d%20===0){
       box(6.74,3.61,.13,7.3,.13,0x242236)
       box(5.54,7.22,2.52,.14,.12,0x404159)
       box(4.56,7.13,1.24,.09,.41,city?(s<0?0xff5782:0x6eeeff):0xffe9d2,lit)
       box(5.89,-6,.86,11.8,1.57,0x373342)
     }
     if(city){
       if(d%16===0){
         // A buffer between the expressway and buildings keeps hairpins clear.
         for(let row=0;row<3;row++){
           const xx=x(d)+s*(24+row*26+r()*6)
           const h=18+r()**2*88,w=9+r()*11,z=-d+r()*4
           const face=panels[Math.floor(r()*panels.length)]
           add(cube,face,V(xx,h/2-8,z),w,h,14,0xffffff)
           add(cube,std,V(xx,h-6.85,z),w*.65,2.4,9,0x2c2940)
           if(r()>.3){
             const hue=[0x74cfff,0xf52e7b,0x7a67ff,0xff964a][Math.floor(4*r())]
             add(cube,lit,V(xx,h-8,z),w+.3,.25,14.2,hue)
             add(cube,lit,V(xx-w*s*.502,h*.42-4,z+6),.17,h*.76,.23,hue)
           }
         }
       }
       if(d%80===0){
         box(6.97,5,.4,11,.64,0x343344)
         box(6.73,5,.13,10,.66,0x56eaff,lit)
         box(3.5,10,7,.68,.51,0x393746)
         box(3.5,9.62,7,.105,.46,0xff749a,lit)
       }
     }else{
       if(d%12===0&&s<0){
         const p=V(x(d)-32,-7,-d)
         add(rock,std,p,18,15+3*r(),12,0x3b4448,r()*2)
         for(let n=0;n<5;n++){
           const h=5+r()*7
           const loc=V(p.x+4+r()*3,h*.46+2.2,p.z+r()*6)
           add(pine,std,loc,h*.2,h,h*.2,0x113435,r())
         }
       }
       if(d%40===0){
         const h=10+r()**2*60
         add(rock,std,V(x(d)+s*(116+r()*110),-14,-d),46,h+9,38,0x515165,r())
       }
       if(d%96===0&&s>0){
         const x0=x(d)+29
         add(rock,std,V(x0,-10,-d),12,7,11,0x373f44)
         add(pine,std,V(x0,-2,-d),3,13,3,0x1b3a35)
       }
     }
   }
 }
 for(const {g,m,arr} of batches.values()){
   const mesh=new T.InstancedMesh(g,m,arr.length)
   arr.forEach(([mat,c],i)=>{mesh.setMatrixAt(i,mat);mesh.setColorAt(i,c)})
   mesh.computeBoundingSphere();scene.add(mesh)
 }
}
export function roadFilm(renderer,city,env){
 const scene=new T.Scene(),camera=new T.PerspectiveCamera(38,16/9,.045,1300)
 scene.environment=env||environment(renderer)
 scene.fog=new T.FogExp2(city?0x362151:0xe1a184,city?.011:.005)
 const hero=createCar(),other=createCar(true)
 const U={sun:{value:V(0,0,-1)},hour:{value:0},time:{value:0},city:{value:city},pump:{value:0},
          car:{value:new T.Vector2()},rival:{value:new T.Vector2()},haze:{value:scene.fog.color}}
 const rim=new T.DirectionalLight(0xff9f6b,2),fill=new T.DirectionalLight(0x65c6ff,1)
 const sky=new T.HemisphereLight(0xabc9ff,0xaf4955,1.35)
 fill.position.set(-5,3,4);scene.add(hero.root,other.root,sky,rim,fill)
 landscape(scene,city,U);highway(scene,city,U);populate(scene,city)
 const gold=new T.Color(0xeca78b),plum=new T.Color(0x694576)
 const shots=city?[8,16,24,28,32,40,44,48,56,64,68,72,80,84,92,96,104,112,116,120,128,136,144]:
                 [12,20,28,32,40,46,52,60,68,76,84,92,96,104,112,124,136,144]
 return (t,f)=>{
   const beat=t*2.4,d=t*27.5+(city?81:0),k=f.kick_energy,hit=f.drop_impact
   const hour=city?1:t/60
   U.hour.value=hour;U.time.value=t;U.pump.value=k
   U.sun.value.set(city?-.32:.51-.15*hour,city?.31:.21-.168*hour,-1).normalize()
   if(!city)scene.fog.color.copy(gold).lerp(plum,hour)
   rim.position.copy(U.sun.value)
   rim.intensity=city?1.24:2.5-.9*hour
   sky.intensity=city?.64:1.69-.63*hour;fill.intensity=.92+.26*k
   scene.environmentRotation.y=.45*sin(t*1.4)+dir(d)
   scene.environmentIntensity=(city?.85:1.22)+k*.22
   const side=.82*sin(t*.93)+.41*cos(t*.41)
   const gap=2.07*sin(t*.78)+1.37*cos(t*.39)
   const racing=city||beat>=76
   const drift=sin(beat*PI/8)**2*(.69+.31*sin(beat*.14))
   function drive(car,station,lateral,rot){
     const a=dir(station),slope=atan2(y(station+.5)-y(station-.5),1)
     car.root.position.copy(point(station,lateral,.01))
     car.root.rotation.set(slope,a+rot,-rot*.13,'YXZ')
     car.update(station/27.5,27.5,-rot*.89,.6*abs(rot)+.41*f.snare_energy)
   }
   drive(hero,d,side,(city?.23:.15)*drift*sin(t*1.47))
   other.root.visible=racing
   if(racing)drive(other,d+gap,-3.72,.049*cos(t*.76))
   U.car.value.set(side,d);U.rival.value.set(-3.72,racing?d+gap:-900)
   const i=shots.findIndex(b=>b>beat),start=shots[i-1]||0
   const u=(beat-start)/((shots[i]||144)-start),v=u*u*(3-2*u),s=sin(v*PI)
   const center=racing?-1.63:side
   function aim(l,h,behind,tx,ty,forward,lens,roll=0){
     camera.position.copy(point(d-behind,l,h+.007*k*sin(beat*53)))
     camera.lookAt(point(d+forward,tx,ty))
     camera.rotateZ(roll)
     camera.fov=lens*(1-.032*k-.028*hit);camera.aspect=renderer.domElement.width/renderer.domElement.height
     camera.updateProjectionMatrix()
   }
   const shot=(city?[1,4,5,2,6,3,7,0,9,10,11,4,8,7,12,13,3,1,6,5,14,10,15]:
     [0,1,4,2,3,6,7,5,8,9,10,11,2,3,12,13,14,15])[i]
   switch(shot){
    case 0:aim(4.2,10-8*v,16-10*v,center,.83,2,42,-.021*s);break
    case 1:aim(side+3.3-1.87*v,1.37-.69*u,5.4,side,.79,-.48,32);break
    case 2:aim(.07+side,1.21,-1.34,side,1.78,18,59+6*s,.015*sin(t));break
    case 3:aim(side+4.95,.71+1.44*v,6-10.5*v,side,.81,0,42,.064*s);break
    case 4:aim(side+2.08,.4,2.49-1.21*v,side+.74,.48,-1.41,39,-.06);break
    case 5:aim(side+2.1,.81- .3*v,-4.5,side+.26,.68,1.78,34,.024);break
    case 6:aim(side+1.13-1.67*v,.84,3.54+.47*v,side+.23,.77,-2.2,32);break
    case 7:aim(side+3.1-4.7*v,1.21-.47*s,-6.36,side,.81,.5,33,.03);break
    case 8:aim(2,1.1+5.5*v,5+1.7*v,center,1,1.12,43,-.083*v);break
    case 9:aim(1.6,3.4+1.7*s,9-3.55*v,center,.79,0,40,.044);break
    case 10:aim(-1.6-2.5*sin(v*PI*2),1.2+.29*v,-8.36,center,.8,0,36,.022);break
    case 11:aim(-1.51,6.4+1.1*s,4-6*v,center,0,0,54,.33*s);break
    case 12:aim(5.43,1.19,1.61-4.39*v,side,.64,0,38,-.043);break
    case 13:aim(1.64-v*3,.57+1.1*v,6.42,center,.86,0,43);break
    case 14:aim(-1.85,2.35-.85*v,8.53,center,.98,0,34,.012);break
    default:aim(-2.1,1.31+2*v,6+25*v,center,.83,0,34)
   }
   renderer.render(scene,camera)
 }
}
