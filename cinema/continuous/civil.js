import * as T from 'three'
import {sample,length,lerp,PI,sin,cos,smooth,ease,mod,floor,abs,min,max} from './route.js'

// Station limits in metres. The same boundaries drive acoustic and optical changes.
export const boundaries=[96,640,1552,2656,3328,4096,4944,5504]
export function sector(s){let i=0;while(s>=boundaries[i])i++;return i}
export const depot=z=>z===0||z===8
export const tube=z=>z===2||z===6
export const enclosed=z=>depot(z)||tube(z)
export const zone=(s,a,b,w=12)=>ease(a-w,a+w,s)*(1-ease(b-w,b+w,s))
export const cold=(s)=>zone(s,640,1552)
export const warm=(s)=>zone(s,4096,4944)
export const indoor=s=>1-zone(s,96,5504)
export const spacing=z=>depot(z)||tube(z)?8:z===4?16:32
export const lampY=z=>depot(z)?3.45:tube(z)?4.7:8.42
export const lampX=z=>depot(z)?2.48:tube(z)?3.22:4.55
export const lampTint=z=>depot(z)?new T.Color(.74,.93,1):z===2?new T.Color(.71,.97,.89):z===6?new T.Color(1,.57,.234):z===4?new T.Color(.66,.77,.97):new T.Color(1,.72,.41)
const V=(...v)=>new T.Vector3(...v)
const C=(...v)=>new T.Color(...v)
const dark=0x353937,al=0x818687,iron=0x4b5253,stone=0xabaaa2,smoke=0x797871,ink=0x202329,rust=0x604635,white=0xeaece9
const amber=C(3.21,.82,.135),ruby=C(4.42,.073,.011),green=C(.025,1.48,.68),pale=C(2.2,2.25,2.1)

export async function materials(){
 const loader=new T.TextureLoader()
 async function read(f,srgb=false,tile=false){
   const tex=await loader.loadAsync('./assets/'+f)
   if(tile){tex.wrapS=tex.wrapT=T.RepeatWrapping;tex.anisotropy=8}
   if(srgb)tex.colorSpace=T.SRGBColorSpace
   return tex
 }
 const keys=['asphalt_02','garage_floor','concrete_wall_009','concrete_slab_wall_02']
 const textures=await Promise.all(keys.flatMap((k,i)=>['diff','nor_gl','rough'].map(kind=>read(k+'_'+kind+'_'+(i?'1':'2')+'k.jpg',kind==='diff',true))))
 // Only the far skyline band is visible in this projection. Keeping the
 // entire panorama on the GPU would waste 145 MB on a small display.
 const blob=await (await fetch('./assets/shanghai_bund.jpg')).blob()
 const section=await createImageBitmap(blob,2560,1024,3328,1104,{imageOrientation:'flipY'})
 const sky=new T.Texture(section);sky.needsUpdate=true;sky.colorSpace=T.SRGBColorSpace
 sky.wrapT=T.ClampToEdgeWrapping
 return {sky,tarmac:textures.slice(0,3),bay:textures.slice(3,6),wall:textures.slice(6,9),castTex:textures.slice(9)}
}

// One physical sign atlas. Type is drawn at manufacture size; the camera sees
// it through the same shutter, lenses and haze as the surrounding road.
function signs(){
 const c=document.createElement('canvas');c.width=2048;c.height=2048
 const g=c.getContext('2d')
 function tile(i,bg,paint){
  g.save();g.translate((i%4)*512,floor(i/4)*512);g.beginPath();g.rect(0,0,512,512);g.clip()
  g.fillStyle=bg;g.fillRect(0,0,512,512)
  g.fillStyle=g.strokeStyle='#f1f1e8';g.textAlign='center';g.textBaseline='middle'
  paint();g.restore()
 }
 function stroke(coords,w=12){
  g.lineWidth=w;g.beginPath()
  coords.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.stroke()
 }
 function label(txt,size,x,y,maxW=479,font='Helvetica Neue, Arial, sans-serif'){
  g.font='bold '+size+'px '+font;g.fillText(txt,x,y,maxW)
 }
 for(let i=0;i<4;i++)tile(i,'#07543e',()=>{
  g.lineWidth=10;g.strokeRect(10,10,492,492)
  g.scale(1,2.11)
  const areas=[['湾岸線','Bayshore','B'],['臨海副都心','Rinkai','13'],['空港中央','Airport','B'],['都心環状','Inner Loop','C1']]
  label(areas[i][0],53,229,75,284);label(areas[i][1],32,229,129,263)
  g.beginPath();g.arc(428,83,42,0,PI*2);g.lineWidth=4;g.stroke();label(areas[i][2],40,428,85,68)
  stroke([[65,195],[65,54]],8);stroke([[44,89],[65,53],[86,89]],8)
  label(i%2?'出口    500 m':'本線      THROUGH',26,276,196,333)
 })
 tile(4,'#142229',()=>{
   g.fillStyle='#ffaf3c'
   g.scale(1,4);label('この先   カーブ注意',52,256,65,468)
   g.globalCompositeOperation='destination-out'
   for(let x=0;x<512;x+=5)g.fillRect(x,0,2,128)
   for(let y=0;y<128;y+=5)g.fillRect(0,y,512,2)
 })
 tile(5,'#fcf8df',()=>{
   g.fillStyle='#142727';g.beginPath();g.arc(256,256,241,0,2*PI);g.fill()
   g.fillStyle='#f9f4e8';g.beginPath();g.arc(256,256,227,0,2*PI);g.fill()
   g.strokeStyle='#c43c28';g.lineWidth=40;g.beginPath();g.arc(256,256,207,0,2*PI);g.stroke()
   g.fillStyle='#102131';label('60',221,256,282)
 })
 tile(6,'#137658',()=>{g.scale(1,2);label('非常口',78,260,71);label('EXIT   →',71,256,175)})
 tile(7,'#222421',()=>{g.fillStyle='#eeb036';for(let j=-2;j<4;j++){
   g.beginPath();g.moveTo(0,320*j);g.lineTo(512,320*j+305);g.lineTo(512,320*j+465);g.lineTo(0,320*j+160);g.fill()
 }})
 tile(8,'#1e352f',()=>{label('P',260,256,172);label('出口  →',92,256,391)})
 tile(9,'#073e35',()=>{g.scale(1,2);label('EAST   /   東',60,256,65);label('B 2    ↑',110,256,176)})
 for(let i=0;i<4;i++)tile(10+i,'#28484c',()=>{
   label('B'+(i+1),184,256,228);label('0'+(i*2+3),88,256,389)
 })
 tile(14,'#77201d',()=>{label('消火栓',78,256,137);label('119',167,256,327)})
 tile(15,'#202721',()=>{
   g.strokeStyle='#f3c568';stroke([[125,39],[369,256],[125,472]],98)
 })
 const tex=new T.CanvasTexture(c);tex.colorSpace=T.SRGBColorSpace;tex.anisotropy=8
 return tex
}
export const noiseGLSL=`
 float hash21(vec2 p){vec3 v=fract(p.xyx*vec3(.1031,.1030,.0973));v+=dot(v,v.yzx+33.33);return fract((v.x+v.y)*v.z);}
 float val(vec2 p){vec2 f=fract(p),i=floor(p);f=f*f*(3.-2.*f);return mix(mix(hash21(i),hash21(i+vec2(1,0)),f.x),mix(hash21(i+vec2(0,1)),hash21(i+1.),f.x),f.y);}
 float sq(float x){return x*x;}
 float region(float s,float a,float b){return smoothstep(a-8.,a+8.,s)*(1.-smoothstep(b-8.,b+8.,s));}
 float pulse(float s,float p){float d=abs(mod(s+p*.5,p)-p*.5);return exp(-sq(d/(p*.33)));}
`
export function buildWorld(scene,maps,uni){
 const sky=new T.Mesh(new T.SphereGeometry(700,48,24),new T.ShaderMaterial({depthWrite:false,side:T.BackSide,
  uniforms:{panorama:{value:maps.sky},...uni},
  vertexShader:`varying vec3 ray;void main(){
    ray=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
  }`,
  fragmentShader:`
  uniform sampler2D panorama;
  uniform float station;
  varying vec3 ray;
  void main(){
    vec3 d=normalize(ray);
    float beta=atan(d.x,-d.z)/6.2831853;
    float elev=asin(d.y)/3.14159265;
    // Keep only the far side of the river above its skyline. An expressway
    // occludes the promenade at the base of the HDR panorama.
    float shift=sin(station*.00092)*.056;
    vec2 uv=vec2(.514+sin((beta+.061+shift)*4.96)*.191,.506+elev*.76);
    vec2 tp=(vec2(uv.x,clamp(uv.y,.508,.75))*vec2(8192.,4096.)-vec2(2560.,1968.))/vec2(3328.,1104.);
    vec3 im=texture2D(panorama,clamp(tp,0.,1.)).rgb;
    im=mix(im,vec3(.067,.071,.10),smoothstep(.694,.75,uv.y));
    float l=dot(im,vec3(.2126,.7152,.0722));
    vec3 c=mix(vec3(l),im,.61);
    c=c*c*vec3(.6,.69,.77)+pow(max(c,vec3(0)),vec3(10.))*2.7;
    c=mix(vec3(.006,.011,.018),c,smoothstep(-.011,.019,elev));
    gl_FragColor=vec4(c+vec3(.001,.0024,.0042),1.);
  }`}))
 sky.renderOrder=-9;sky.frustumCulled=false;scene.add(sky)
 const base=new T.BoxGeometry()
 const mat=new T.ShaderMaterial({
  uniforms:{...uni,sheet:{value:signs()},wall:{value:maps.wall[0]},castTex:{value:maps.castTex[0]},surface:{value:maps.castTex[1]}},
  vertexShader:`
   attribute vec4 format;
   attribute vec3 dims;
   varying vec3 p,N,tint;
   varying vec2 st,texco;
   varying vec4 flags;
   varying float x,d;
   void main(){
    vec4 w=instanceMatrix*vec4(position,1.);
    p=w.xyz;N=normalize(mat3(instanceMatrix)*normal);
    vec3 local=position*dims;
    vec2 q=abs(normal.z)>.5?local.xy:abs(normal.y)>.5?local.xz:local.zy;
    st=q*.37;texco=uv;flags=format;
    d=format.x-local.z;x=format.y+local.x;
    tint=instanceColor;
    gl_Position=projectionMatrix*viewMatrix*w;
   }`,
  fragmentShader:`
   varying vec3 p,N,tint;
   varying vec2 st,texco;
   varying vec4 flags;
   varying float x,d;
   uniform sampler2D sheet,wall,castTex,surface;
   uniform float station;
   uniform vec3 fogCol,carPos,carDir;
   ${noiseGLSL}
   vec3 building(vec2 uv,float seed){
     vec2 cell=floor(uv),a=fract(uv);
     float tier=hash21(vec2(cell.y,seed));
     float r=hash21(cell+seed);
     float room=hash21(vec2(floor(uv.x*.33)+seed,cell.y));
     float pane=step(.103,a.x)*step(.18,a.y)*step(a.x,.915)*step(a.y,.86);
     float lit=step(.817,mix(r,room,.48)+.19*tier);
     vec3 color=mix(vec3(.29,.49,.66),vec3(1.,.68,.32),smoothstep(.29,.77,room));
     vec3 c=mix(vec3(.001,.002,.004),vec3(.004,.008,.014),.21+.6*tier);
     float blinds=1.-step(.47,r)*step(.91-room*.31,a.y)*.66;
     float strip=.66+.34*smoothstep(.64,.77,a.y);
     float frame=.57+.43*smoothstep(.014,.047,abs(a.x-.5));
     float dim=.8+.2*val(uv*6.);
     c+=lit*color*pane*blinds*pow(.36+r*.61,4.)*tint*strip*dim*frame;
     c+=vec3(.008,.011,.014)*step(.86,a.y)*.14;
     c*=.69+.31*smoothstep(.012,.051,abs(a.x-.038));
     return c;
   }
   void main(){
     float typ=flags.z,ix=flags.w;
     float dist=length(p-cameraPosition);
     float park=1.-region(d,96.,5504.);
     float cold=region(d,640.,1552.),hot=region(d,4096.,4944.);
     float bridge=region(d,2656.,3328.);
     vec3 c=vec3(0.);
     if(typ>3.5){
       c=building(st*vec2(1.93,.89),ix);
     }else if(typ>2.5){
       vec2 offset=vec2(mod(ix,4.),3.-floor(ix/4.));
       vec2 uv=(offset+mix(vec2(.009),vec2(.991),texco))*.25;
       c=texture2D(sheet,uv).rgb*tint;
     }else if(typ>1.5){
       c=tint;
     }else{
       vec2 coord=st+vec2(0,d*.0)+vec2(fract(ix),.37);
       vec3 tex=texture2D(castTex,coord).rgb;
       vec3 tile=texture2D(wall,coord).rgb;
       vec2 rough=texture2D(surface,coord).xy-.5;
       vec3 base=tint;
       if(typ>.5){
         base*=mix(tex,tile,fract(ix))*2.77+.32;
         base*=.71+.4*val(vec2(d*.3+x*.3,p.y*1.2));
       }
       vec3 normal=normalize(N+vec3(rough*.18,.0));
       float top=normal.y;
       vec3 light=mix(vec3(1.,.62,.32),vec3(.51,.67,1.),bridge);
       float periodic=pulse(d,32.);
       float side=.39+.61*max(.0,1.-abs(abs(x)-5.)*.1);
       vec3 amb=vec3(.046,.067,.104)*(.6+.4*top);
       vec3 shade=amb+light*(.085+.66*periodic)*side*max(.08,1.-abs(5.8-p.y)*.085);
       if(park+cold+hot>.0){
         float zone=max(park,cold+hot);
         light=mix(vec3(.46,.74,.86),vec3(.69,.96,.86),cold);
         light=mix(light,vec3(1.,.57,.23),hot);
         float fac=park>.1?3.4:4.75;
         float lamp=pulse(d,8.);
         float scatter=exp(-sq((fac-p.y)*.39));
         float field=(.19+.81*lamp)*(.48+.74*scatter)*(.41+.55*max(.0,1.-abs(x)*.029));
         vec3 indoorLight=light*field*(top<-.6?.18:1.)*(park>.0?.53:.79)+vec3(.019,.023,.03);
         shade=mix(shade,indoorLight,zone);
       }
       float ao=.62+.38*smoothstep(.02,.57,p.y);
       float dir=dot(p-carPos,carDir);
       float h=exp(-sq((p.y-.35)*1.05))*smoothstep(1.7,8.,dir)*(1.-smoothstep(8.,32.,dir));
       c=base*ao*(shade+vec3(.32,.37,.42)*h);
     }
     if(typ<3.5){
       float fog=mix(.0068,.011,hot+cold);
       c=mix(c,fogCol,1.-exp(-dist*fog*.75));
     }else c=mix(c,vec3(.005,.011,.02),smoothstep(48.,295.,dist)*.79);
     gl_FragColor=vec4(c,1.);
   }`
 })
 const sections=[]
 let i=0,matrices=[],tints=[],flags=[],dims=[],seed=722
 const random=()=>((seed=Math.imul(1664525,seed)+1013904223>>>0)/4294967296)
 // Local Z points back towards the camera on a trailing shot.
 function B(s,x,y,w,h,depth,color,typ=0,id=0,angle=0,rX=0,rZ=0){
    const p=sample(s,x,y)
    const M=new T.Matrix4().makeRotationFromEuler(new T.Euler(rX,p.angle+angle,rZ,'YXZ'))
    M.scale(V(w,h,depth));M.setPosition(p.x,p.y,p.z)
    matrices.push(M);tints.push(typeof color==='number'?C(color):color)
    flags.push(s,x,typ,id);dims.push(w,h,depth)
 }
 const concrete=(s,x,y,w,h,d,color=stone,a=0)=>B(s,x,y,w,h,d,color,1,random(),a)
 const L=(s,x,y,w,h,d,c)=>B(s,x,y,w,h,d,c,2)
 const S=(s,x,y,w,h,idx,gain=1,angle=0)=>B(s,x,y,w,h,.032,C(gain,gain,gain),3,idx,angle)
 function longitudinal(s,x,y,w,h,d,material,t=0){
    for(let j=0;j<d;j+=4)B(s+j+2,x,y,w,h,4.17,material,t,random())
 }
 function terminal(s,z){
   concrete(s,0,4.15,30,.58,8.05,smoke)
   concrete(s,0,3.68,30,.42,.57,smoke)
   for(const side of [-1,1]){
     const q=x=>side*x
     concrete(s,q(6.32),1.91,.86,3.82,.87,stone)
     concrete(s,q(13.92),1.91,.9,3.9,.9,stone)
     concrete(s,q(14.32),1.9,.26,3.8,8.2,smoke)
     B(s,q(14.16),1.48,.035,.65,8.1,0x1f504f)
     B(s,q(6.32),1.04,.88,2.08,.91,0x255153)
     for(const step of [-1,1]){
       S(s-.465*step,q(6.32),1.55,.61,.64,10+mod(s/8,4),.46,step===1?0:PI)
       S(s-.473*step,q(6.62),.45,.102,.85,7,.39,step===1?0:PI)
       B(s-.45*step,q(6.32),.36,.9,.52,.08,ink)
     }
     B(s,q(6.31),2.2,.92,.11,.95,0xffd472)
     for(let j=0;j<3;j++){
       B(s,q(3.5+j*.17),3.38,.107,.107,8.18,j===1?0x913331:iron)
       B(s,q(3.5+j*.17),3.38,.138,.134,.13,al)
     }
     B(s,q(5.22),3.34,1.17,.31,8.16,iron)
     B(s,q(5.22),3.23,1.24,.18,.064,al)
     for(let j=0;j<2;j++){
       const lx=q(2.48+8.61*j)
       B(s,lx,3.46,1.91,.1,.39,iron)
       L(s,lx,3.398,1.75,.035,.117,j?C(3.6,4.1,4):C(5.4,7.8,8.4))
       L(s-.12,lx,3.396,1.75,.035,.084,C(5.2,7.1,7.4))
     }
     for(let j=0;j<3;j++)B(s+j*2.67,q(12),.08,.23,.16,1.62,0x545043)
     if(s%24===0){
       B(s,q(6.7),1.18,.46,.87,.95,0x76291f)
       L(s,q(6.36),1.94,.087,.083,.086,ruby)
       B(s,q(6.64),2.8,.27,1.5,.27,0x6f6a5b)
     }
   }
   if(mod(s,32)===0){
     B(s,0,3.02,2.32,.64,.18,ink)
     S(s-.107,0,3,2.25,.57,9,.68)
     S(s+.107,0,3,2.25,.57,6,.68,PI)
   }
   if(s===-24||s===5640){
     concrete(s,0,1.89,29,3.92,.4,smoke)
     for(const side of [-1,1])B(s+.31*side,0,1.44,29,.72,.055,0x315355)
   }
 }
 function tunnel(s,z){
   const lum=lampTint(z)
   for(let side of [-1,1]){
     const q=x=>x*side
     longitudinal(s,q(6.36),2.9,.36,5.8,8,z===2?0x99a2a1:0xafa99f,1)
     longitudinal(s,q(6.12),.42,.34,.84,8,0x414544,1)
     longitudinal(s,q(5.94),.19,.22,.38,8,0x777973,1)
     longitudinal(s,q(6.156),1.65,.034,.24,8,z===2?0x2e5a56:0x944728)
     for(let j=0;j<3;j++) longitudinal(s,q(6.138),3.42+.15*j,.112,.08,8,iron)
     for(let j=0;j<4;j++)B(s+2*j,q(6.144),2.47,.04,4.5,.024,iron)
     for(const h of [1.47,2.23,2.92,4.44])longitudinal(s,q(6.122),h,.024,.021,8,0x595b56)
     for(let j=0;j<2;j++)B(s+2+4*j,q(6.13),2.64,.1,3.7,.042,0x464b4d)
     B(s,q(5.91),.67,.15,.078,.27,side<0?amber:pale,2)
     for(let j=0;j<4;j++)longitudinal(s,q(1.19+j*1.31),5.01,.155,.145,8,iron)
     B(s,q(4.19),4.98,4.4,.105,.11,iron)
     B(s,q(3.22),4.82,.44,.17,5.45,0x4c4c49)
     L(s,q(3.22),4.713,.34,.061,5.31,lum.clone().multiplyScalar(8.8))
     if(z===2){
       B(s,q(5.9),4.15,.41,.26,3.12,dark)
       L(s,q(5.73),4.1,.078,.17,2.95,C(2.25,3.12,3.28))
     }
     if(s%48===0){
       B(s,q(5.96),2.01,.4,2.73,2.31,0x39403d)
       B(s,q(5.72),1.97,.14,2.52,2.16,0x6e706c)
       S(s,q(5.597),3.48,1.93,.43,6,1.62,-side*PI/2)
       S(s,q(5.62),2.11,.53,.53,14,.52,-side*PI/2)
       L(s,q(5.63),2.85,.118,.112,.112,ruby)
     }
   }
   longitudinal(s,0,5.37,13,.39,8,0x454845,1)
   if(s%96===0)for(const side of [-1,1]){
     B(s,side*1.98,4.42,.69,.49,.31,ink)
     L(s-.164,side*1.98,4.4,.21,.22,.031,green)
   }
 }
 function external(s,z){
   for(const side of [-1,1]){
     const q=x=>side*x
     longitudinal(s,q(6.52),.17,.57,1.45,8,stone,1)
     longitudinal(s,q(6.29),.165,.39,.325,8,0x898a82,1)
     longitudinal(s,q(6.53),.91,.6,.064,8,al)
     for(const h of [1.12,1.36])longitudinal(s,q(6.49),h,.115,.083,8,0x777c7a)
     for(let j=0;j<4;j++)B(s+2*j,q(6.5),1.12,.12,.63,.095,iron)
     B(s,q(6.21),.77,.092,.093,.27,side<0?amber:pale,2)
     B(s,q(6.21),.49,.022,.77,.05,0x363c3c)
     if(s%spacing(z)===0){
       B(s,q(6.61),4.3,.135,8.51,.135,al)
       B(s,q(5.67),8.47,2.1,.1,.148,al,0,0,0,0,-side*.155)
       B(s,q(4.55),8.56,1.21,.23,.38,iron)
       L(s,q(4.55),8.425,1.11,.075,.363,lampTint(z).multiplyScalar(14.3))
       B(s,q(6.61),1.21,.36,.64,.36,iron)
       if(s%128===0)S(s-.25,q(6.54),3.45,.89,.89,5,.61)
     }
     if(z===1||z===5){
       if(side===1||s<344){
         longitudinal(s,q(6.93),2.77,.34,4.78,8,0x989891,1)
         for(let j=0;j<4;j++)B(s+j*2,q(6.72),2.77,.115,4.82,.089,iron)
         for(let j=0;j<6;j++)longitudinal(s,q(6.71),1.17+j*.69,.065,.052,8,0x424949)
         if(s%24===0)S(s,q(6.59),2.56,.81,.81,15,.74,-side*PI/2)
       }
     }
     if(z===4){
       // Twin inclined cable fans and the transverse tower girders.
       const tower=mod(s-2656,224)
       if(tower===0){
         B(s,q(8.13),18,2.3,42,3.36,0xb3aba0,1,.83)
         B(s,q(4.1),12,8.4,1.43,3.18,0xa59886,1,.26)
         B(s,q(4.1),36,8.4,1.41,3.12,0xa59886,1,.76)
         L(s,q(8.13),39.26,.26,.42,.27,ruby)
         L(s,q(4.11),11.26,7.6,.16,.18,C(1.12,1.64,2.6))
       }
       const ds=tower>112?tower-224:tower
       if(ds!==0){
         const p=sample(s,q(7.71),1.1),r=sample(s-ds,q(8.11),14+abs(ds)*.195)
         const delta=V(r.x-p.x,r.y-p.y,r.z-p.z)
         const center=V(p.x,p.y,p.z).addScaledVector(delta,.5)
         const h=delta.length()
         const M=new T.Matrix4().makeRotationFromQuaternion(new T.Quaternion().setFromUnitVectors(V(0,1,0),delta.normalize()))
         M.scale(V(.1,h,.105)).setPosition(center)
         matrices.push(M);tints.push(C(0xb1b5b6));flags.push(s,q(8),0,0);dims.push(.1,h,.105)
         L(s,q(7.68),1.55,.18,.18,.2,C(.92,.85,.67))
       }
     }
   }
   if((z===1||z===5)&&s%64===0){
     // Elevated crossings above the road, with expansion joints and bearings.
     const angle=.11*cos(s*.024)
     const cap=9.4+.37*cos(s*.09)
     concrete(s,0,cap+1.28,68,.64,15.74,stone,angle)
     for(const side of [-1,1]){
       concrete(s,side*9.37,2.33,1.75,13.32,3.13,smoke,angle)
       concrete(s,side*9.37,cap-1.12,3.81,1.41,14.22,smoke,angle)
       for(let j=0;j<2;j++)B(s,side*(8.9+j*.61),cap-.24,.51,.46,7,ink)
     }
     for(let j=0;j<6;j++)B(s-6+j*2.4,0,cap+.41,62,1.21,.58,z===5?0x4b625b:0x715546,0,0,angle)
     B(s,0,cap-.2,36,.12,.18,iron,0,0,angle)
     L(s,0,cap-.37,2.88,.11,.42,pale)
   }
   if((s%384===0&&z!==4)||s===608||s===4048){
     const alert=s===608||s===4048
     for(const side of [-1,1]){
       B(s,side*6.94,3.45,.25,6.91,.32,al)
       B(s,side*6.94,1.35,.44,.64,.56,iron)
       B(s,0,6.68+side*.27,14.19,.12,.3,al)
       if(!alert){
         B(s,side*2.61,6.64,4.79,2.03,.26,iron)
         S(s-.164,side*2.61,6.64,4.71,1.95,side===1?mod(s/384,2)*2:mod(s/384,2)*2+1,.56)
         L(s-.4,side*2.61,5.55,2.53,.093,.27,C(.52,.83,.68))
       }
     }
     if(alert){B(s,0,6.06,8.7,1.28,.43,ink);S(s-.25,0,6.07,8.47,1.18,4,1.71)}
   }
   // Dark, layered office blocks are separate from the photographic horizon.
   if(z!==4&&s%24===0){
    for(const side of [-1,1]){
     if((z===3||z===7)&&side===1)continue
     for(let j=0;j<2;j++){
       const x=side*(26+j*32+18*random()),h=13+Math.pow(random(),2)*(j===1?134:68)
       const w=14+random()*14,l=12+random()*15,c=(j?.52:1)*(.16+random()*.68)
       B(s,x,h*.5-8,w,h,l,C(c,c,c),4,random()*38)
       B(s,x,h-7.23,w*.77,1.53,l*.7,0x222530)
       if(random()<.52){
         B(s,x,h-5.6,.12,4,.12,dark)
         L(s,x,h-3.4,.22,.24,.22,ruby)
       }
     }
    }
   }
 }
 for(let start=-224;start<length+332;start+=96){
   for(let s=start;s<start+96;s+=8){
    const z=sector(s)
    if(depot(z))terminal(s,z)
    else if(tube(z))tunnel(s,z)
    else external(s,z)
   }
   const geom=base.clone()
   geom.setAttribute('format',new T.InstancedBufferAttribute(new Float32Array(flags),4))
   geom.setAttribute('dims',new T.InstancedBufferAttribute(new Float32Array(dims),3))
   const batch=new T.InstancedMesh(geom,mat,matrices.length)
   for(let n=0;n<matrices.length;n++){batch.setMatrixAt(n,matrices[n]);batch.setColorAt(n,tints[n])}
   batch.computeBoundingSphere()
   scene.add(batch);sections.push({batch,at:start+48})
   matrices=[];tints=[];flags=[];dims=[]
 }
 return (s,range=278)=>{
   for(const {batch,at} of sections)batch.visible=abs(s-at)<range+48
 }
}
