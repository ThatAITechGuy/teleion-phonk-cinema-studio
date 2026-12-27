import {particles} from './foam.js'
import * as T from 'three'
import {glen,binary,moss} from './glen.js'
import {lens} from './lens.js'
const u=value=>({value})
const V=(...a)=>new T.Vector3(...a)
const N=112*224*4
const shots=[
 [[.12,1.08,2.73],[-.27,.04,-.65],36,6.3],
 [[-.86,.69,1.21],[.19,.025,-.16],59,4.0],
 [[1.14,1.78,1.96],[-.12,-.05,.75],63,4.2],
 [[.33,.52,-.09],[-.26,.04,-1.73],50,4.5],
 [[-.43,1.3,3.49],[-.14,.005,2.32],58,5.6],
 [[-.44,.54,2.06],[.22,.046,.018],64,4.8],
 [[.43,1.74,2.17],[-.19,0,-.66],30,6],
 [[.35,1.28,.12],[.08,-.1,-1.92],47,5.6],
 [[.35,.39,3.77],[-.22,.04,.19],72,4.2],
 [[.35,2.31,1.65],[-.11,0,-.37],40,6.3],
 [[-.53,.66,2.47],[.52,.03,1.46],69,4.3],
 [[.28,.74,2.84],[-.22,0,-.66],42,5.6],
 [[-.11,.64,-2.52],[.56,.052,-3.89],51,4.6],
 [[.21,1.41,2.24],[-.48,.07,1.08],75,4.8],
 [[-.57,.31,.21],[-.3,.09,-1.63],58,4.2],
 [[-.1,.6,1.94],[.22,.02,-.25],31,5.6]
]
function readTexture(){
 const tex=new T.DataTexture(new Uint8Array(N),112,224,T.RGBAFormat,T.UnsignedByteType)
 tex.minFilter=tex.magFilter=T.LinearFilter
 return tex
}
const shared=`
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
function fluid(U){
 const geometry=new T.PlaneGeometry(6.1,13.6,255,512)
 geometry.rotateX(-Math.PI*.5)
 const mesh=new T.Mesh(geometry,new T.ShaderMaterial({uniforms:U,side:T.DoubleSide,
  vertexShader:shared+`
   varying vec3 world;
   varying vec4 clip;
   varying vec4 flow;
   void main(){
     flow=euler(position.xz);
     world=position+vec3(0.,elevation(position.xz,flow),0.);
     clip=projectionMatrix*viewMatrix*vec4(world,1.);
     gl_Position=clip;
   }`,
  fragmentShader:shared+moss+`
    varying vec3 world;varying vec4 clip;varying vec4 flow;
    uniform sampler2D bounced,bedImage,bedZ,skyMap;
    uniform vec2 planes,viewport;
    uniform float clarity,reflection,foam,glisten;
    float linearize(float depth){return planes.x*planes.y/(planes.y-depth*(planes.y-planes.x));}
    float square(float a){return a*a;}
    vec2 domain(vec2 p,vec2 v,float phase){
       vec2 a=rot*p;
       float small=bump(a*31.);
       vec2 waves=grains(a*19.)*.49+grains(rot*a*39.)*.19+grains(p*89.)*.081;
       float k=p.x*39.+p.y*14.+bump(p*6.)*6.+small;
       return waves+.054*vec2(sin(k+phase),cos(k*1.63));
    }
    // Blend staggered advection windows. New ripples enter with zero weight
    // before the old field resets. Flow direction varies on both sides of a stone.
    vec2 rippleField(vec2 p,vec2 velocity){
       float time=clock*1.53+2.1*bump(p*.54);
       float a=fract(time),b=fract(time+.5);
       vec2 vel=(velocity+vec2(.002,.051))*.574;
       return mix(domain(p-vel*(a-.5),vel,clock),domain(p+vec2(1.37,2.91)-vel*(b-.5),vel,clock),abs(a*2.-1.));
    }
    float cells(vec2 v){
       vec2 z=grains(v*.36+clock*.48);
       vec2 a=grains(v+z*1.56);
       vec2 b=grains(rot*v+z*.9+clock*.175);
       return pow(1.-min(length(a+b*.75)*1.3,1.),4.);
    }
    void main(){
       vec2 coord=world.xz;
       vec2 uv=clip.xy/clip.w*.5+.5;
       vec4 s=euler(coord);
       vec3 eye=normalize(cameraPosition-world);
       float depth=linearize(texture2D(bedZ,uv).r)-clip.w;
       if(depth<-.0002)discard;
       float rough=clamp(.12+length(s.xy)*.66+s.w*.96+abs(s.z)*.35,.1,1.32);
       vec2 delta=vec2(.021,0);
       vec4 sx=euler(coord+delta),sz=euler(coord+delta.yx);
       float h=elevation(coord,s);
       vec2 slope=(vec2(elevation(coord+delta,sx),elevation(coord+delta.yx,sz))-h)/.021;
       vec2 micro=rippleField(coord,s.xy);
       vec2 n=slope*.48+micro*rough*amplitude*.75;
       vec3 N=normalize(vec3(-n.x,1.,-n.y));
       vec3 R=reflect(-eye,N);
       vec3 nCam=mat3(viewMatrix)*vec3(N.x,0,N.z);
       vec2 distort=nCam.xy;
       float ndv=max(.0,dot(N,eye));
       float fres=.02037+.97963*pow(1.-ndv,5.);
       float mdepth=clamp(depth,0.,.72);
       vec2 st=uv-distort*.133*min(1.,mdepth*3.)/max(.41,clip.w*.6);
       st.y+=.012*mdepth*(1.-ndv);
       st=clamp(st,.001,.999);
       float z=linearize(texture2D(bedZ,st).r);
       if(z<clip.w)st=uv;
       vec3 br=texture2D(bedImage,st).rgb;
       float under=max(0.,min(z-clip.w,.88));
       float caustic=cells(coord*15.+micro*2.66+clock*vec2(.56,-1.79));
       br*=.85+gobo(world)*(.34+1.35*caustic)*glisten;
       vec3 trans=exp(-vec3(2.25,.96,.74)*under*clarity);
       br=mix(vec3(.027,.058,.041),br,trans);
       vec2 ruv=vec2(uv.x,1.-uv.y)+vec2(distort.x,-distort.y)*(.17+.13*rough);
       float safe=smoothstep(0.,.1,min(min(ruv.x,ruv.y),min(1.-ruv.x,1.-ruv.y)));
       vec3 mirror=texture2D(bounced,clamp(ruv,.002,.998)).rgb;
       vec2 sphere=vec2(atan(R.z,R.x)*.159154943+.5,asin(clamp(R.y,-1.,1.))*.318309886+.5);
       vec3 hdr=texture2D(skyMap,sphere).rgb;
       vec3 reflectance=mix(hdr*.67,mirror,safe*.71);
       vec3 col=mix(br,reflectance*reflection,min(.99,fres+.017));
       vec3 L=normalize(vec3(-.43,.81,-.32));
       float sparkle=pow(max(0.,dot(R,L)),265.)*gobo(world);
       col+=vec3(2.71,2.46,1.92)*sparkle*glisten;
       // Tiny trains of aerated water accumulate in the shearing wakes.
       float zone=smoothstep(.22,.86,s.w+.53*abs(s.z)+.49*length(s.xy));
       float clock2=clock*1.83;
       vec2 drift=s.xy*.49;
       float phase=fract(clock2);
       vec2 a=coord-drift*(phase-.5),b=coord-drift*(fract(phase+.5)-.5)+.62;
       float white=mix(bump(a*63.),bump(b*63.),abs(phase*2.-1.));
       float froth=zone*(.24+.76*smoothstep(.28,.76,bump(coord*23.+micro*.96-vec2(.3,clock*11.))));
       froth*=.6+1.1*smoothstep(.22,.93,white);
       froth*=smoothstep(.001,.062,under);
       col=mix(col,vec3(.54,.67,.715)*(.33+gobo(world)*.76),min(.96,foam*(froth*froth+.015*zone)));
       gl_FragColor=vec4(col,1.);
    }`}))
 mesh.frustumCulled=false
 return mesh
}
export async function production(renderer,opts){
 const {w,h}=opts
 const [{stack,env,sun,sky,depth},sim]=await Promise.all([glen(renderer,opts),binary(opts.continuous?'active-flow':'flow')])
 if(sim.length!==N*(opts.continuous?273:481))throw Error('The flow bake is incomplete')
 const camera=new T.PerspectiveCamera(40,w/h,.034,220)
 const mirror=camera.clone()
 const target=(w,h)=>new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,depthBuffer:true})
 const bed=target(w,h),skyline=target(Math.round(.72*w),Math.round(.72*h))
 bed.depthTexture=new T.DepthTexture(w,h,T.UnsignedIntType)
 const data=new Uint8Array(256*256*4)
 let seed=5557
 for(let i=0;i<data.length;i++)data[i]=((seed=Math.imul(1664525,seed)+1013904223>>>0)>>>24)
 const ripple=new T.DataTexture(data,256,256,T.RGBAFormat,T.UnsignedByteType)
 ripple.wrapS=ripple.wrapT=T.RepeatWrapping
 ripple.minFilter=ripple.magFilter=T.LinearFilter;ripple.needsUpdate=true
 const U={fieldA:u(readTexture()),fieldB:u(readTexture()),ripple:u(ripple),alpha:u(0),clock:u(0),planes:u(new T.Vector2(camera.near,camera.far)),
          viewport:u(new T.Vector2(w,h)),amplitude:u(opts.wave??1),reflection:u(opts.reflection??1.1),clarity:u(opts.clarity??1),
          glisten:u(opts.glisten??1),foam:u(opts.foam??.78),skyMap:u(env),bedImage:u(bed.texture),bedZ:u(bed.depthTexture),bounced:u(skyline.texture)}
 const scene=new T.Scene()
 const land=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({uniforms:U,
   vertexShader:`varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}`,
   fragmentShader:`varying vec2 v;uniform sampler2D bedImage,bedZ;uniform float clock;
   void main(){
      float d=texture2D(bedZ,v).r;
      gl_FragDepth=d;
      vec3 c=texture2D(bedImage,v).rgb;
      gl_FragColor=vec4(c,1.);
   }`}))
 land.frustumCulled=false;land.renderOrder=-3;scene.add(land,fluid(U))
 const foam=opts.continuous?particles(scene,sim,opts.minute,w):null
 const cameraLens=lens(renderer,w,h,opts)
 const clipping=new T.Plane(V(0,1,0),.002)
 let last=-1,prev=-1,settings
 const params=opts
 function prepare(index){
   const [from,to,focal,iris]=shots[index]
   camera.position.set(...from)
   const subject=V(...to)
   camera.lookAt(subject)
   camera.fov=2*Math.atan(18/focal/camera.aspect)*180/Math.PI
   camera.updateProjectionMatrix()
   settings={focus:camera.position.distanceTo(subject),iris:params.iris??iris,ev:params.ev??1.24,wb:params.wb??[1.02,1.025,1.02],bloom:.33,grain:.29}
   if(opts.tile){
      const [columns,rows,column,row]=opts.tile
      camera.setViewOffset(w*columns,h*rows,w*column,h*row,w,h)
   }
   renderer.setRenderTarget(bed);renderer.render(stack,camera)
   mirror.copy(camera);mirror.position.y*=-1
   if(opts.tile){const [columns,rows,column,row]=opts.tile;mirror.setViewOffset(w*columns,h*rows,w*column,h*(rows-row-1),w,h)}
   mirror.lookAt(subject.x,-subject.y,subject.z)
   renderer.clippingPlanes=[clipping]
   renderer.setRenderTarget(skyline);renderer.render(stack,mirror)
   renderer.clippingPlanes=[]
 }
 function sample(t){
   const k=Math.min(opts.continuous?271:479,Math.floor(t*4))
   if(k!==prev){
    for(const [j,tex] of [U.fieldA.value,U.fieldB.value].entries()){
       tex.image.data=sim.subarray((k+j)*N,(k+j+1)*N);tex.needsUpdate=true
    }
    prev=k
   }
   U.clock.value=t;U.alpha.value=t*4-k
 }
 return t=>{
   const cycle=opts.bank?Math.floor(t/24):0,local=t%24
   const montage=[0,12,8,4,6,3]
   const locations=[0,15,12,8,3,7,1,6,4,5,13,0,3,9,15]
   const i=opts.continuous?locations[Math.min(14,Math.floor(t/240))]:opts.bank?montage[cycle]:opts.angles?Math.floor(t)%shots.length:opts.shot??[0,1,2,3,4,5,6,7][Math.min(7,Math.floor(t/15))]
   if(last!==i){prepare(i);last=i}
   const count=opts.samples??1
   if(opts.bank)t=cycle*18+local
   for(let j=0;j<count;j++){
     const dissolve=opts.bank?Math.max(0,(local-23.25)/.75):0
     const clock=t+((j+.5)/count-.5)*.55/(opts.fps??24)
     if(opts.continuous){
       sample(Math.max(0,Math.min(67.9999,clock-opts.minute*60+8)))
       U.clock.value=clock;foam(clock)
       U.foam.value=.28+.057*Math.sin(clock*.029)+.052*Math.sin(.319*clock)
       U.amplitude.value=.755+.091*Math.sin(.039*clock)+.044*Math.cos(.36*clock)
       U.glisten.value=.85+.21*Math.sin(.054*clock)
       U.reflection.value=.76+.18*Math.cos(.019*clock)
       settings.ev=(opts.ev??1.05)*(.98+.058*Math.sin(clock*.031)+.041*Math.cos(clock*.107))
     }else sample(Math.max(0,Math.min(119.999,clock)))
     if(dissolve>0){
       const j0=Math.max(0,Math.floor(4*(clock-24))),next=Math.max(0,4*(clock-24)-j0)
       const f=Math.max(0,Math.floor(4*clock)),sub=4*clock-f,weight=dissolve*dissolve*(3-2*dissolve)
       const temp=U.fieldA.value.image.data=new Uint8Array(N)
       for(let l=0;l<N;l++)temp[l]=Math.round((1-weight)*((1-sub)*sim[f*N+l]+sub*sim[(f+1)*N+l])+weight*((1-next)*sim[j0*N+l]+next*sim[(j0+1)*N+l]))
       U.fieldA.value.needsUpdate=true;prev=-1;U.alpha.value=0
       U.clock.value=clock
     }
     cameraLens.expose(scene,camera,j,count)
   }
   settings.clock=t;settings.fade=opts.continuous?Math.min(1,(3600-t)/3):opts.angles||opts.bank?1:Math.min(1,(120-t)/2)
   cameraLens.develop(camera,settings,count)
 }
}
