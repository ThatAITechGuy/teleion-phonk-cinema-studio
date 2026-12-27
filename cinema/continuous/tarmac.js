import * as T from 'three'
import {sample,length} from './route.js'
import {noiseGLSL} from './civil.js'

// Half-resolution planar reflection, filtered in screen space with roughness
// measured from the asphalt scan. A separate mirror camera preserves parallax.
export function pavement(scene,renderer,uni,maps,w,h,quality){
 const probe=new T.PerspectiveCamera()
 const target=new T.WebGLRenderTarget(Math.round(w*quality),Math.round(h*quality),{type:T.HalfFloatType,depthBuffer:true})
 const uniforms={...uni,mirror:{value:target.texture},size:{value:new T.Vector2(w,h)},asphalt:{value:maps.tarmac[0]},ridges:{value:maps.tarmac[1]},micro:{value:maps.tarmac[2]},garage:{value:maps.bay[0]},patina:{value:maps.bay[2]},cement:{value:maps.bay[1]}}
 const m=new T.ShaderMaterial({uniforms,vertexShader:`
    varying vec2 st;varying vec3 P;
    void main(){st=uv;P=position;gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);}
 `,fragmentShader:`
    varying vec2 st;varying vec3 P;
    uniform sampler2D asphalt,ridges,micro,garage,patina,cement,mirror;
    uniform vec2 size;
    uniform vec3 carPos,carDir,fogCol;
    uniform float station,brake,lights,moisture;
    ${noiseGLSL}
    float band(float p,float center,float size){
      float derivative=max(.001,fwidth(p)*.7);
      return 1.-smoothstep(size-derivative,size+derivative,abs(p-center));
    }
    float softbox(vec2 p,vec2 r,float s){
      vec2 q=abs(p)-r;
      return 1.-smoothstep(0.,s,length(max(q,0.)));
    }
    float oval(vec2 p,vec2 scale){
      vec2 z=p/scale;return exp(-dot(z,z));
    }
    void main(){
       float d=st.y,x=st.x,ax=abs(x);
       vec3 ray=cameraPosition-P;
       float dist=length(ray);
       float cosTheta=normalize(ray).y;
       float park=1.-region(d,96.,5504.);
       float tunnel=region(d,640.,1552.);
       float hot=region(d,4096.,4944.);
       float span=region(d,2656.,3328.);
       float open=1.-park-tunnel-hot;
       vec2 coords=st*.309;
       vec2 coarse=st*vec2(.42,.18);
       float variation=val(coarse);
       vec3 tex=mix(texture2D(asphalt,coords).rgb,texture2D(garage,coords*1.31).rgb,park);
       vec2 cracks=mix(texture2D(ridges,coords).xy,texture2D(cement,coords*1.31).xy,park)-.5;
       float mat=mix(texture2D(micro,coords).r,texture2D(patina,coords*1.31).r,park);
       float grain=val(st*vec2(115.,18.));
       vec2 p=P.xz-carPos.xz;
       vec2 local=vec2(-p.x*carDir.z+p.y*carDir.x,dot(p,carDir.xz));
       float tire=abs(abs(local.x)-.81);
       float wheel=min(abs(local.y-1.535),abs(local.y+1.326));
       float wet=smoothstep(.41,.86,variation*.6+val(st*vec2(1.55,.67))*.32+.1*(1.-mat));
       wet=clamp(wet*(.8*open+.22*(tunnel+hot)+.44*park)*moisture,0.,1.);
       float textureL=mix(.45,.7,grain)+.35*variation;
       float med=length(cracks);
       float grit=(.32+textureL)*(2.+med*.91);
       float roughness=clamp(mat+.05*grain-.45*wet,.12,.94);
       vec2 pix=gl_FragCoord.xy/size;
       pix.y=1.-pix.y;
       float flick=.6*(grain-.5)+.65*cracks.y+.3*(variation-.5);
       vec2 shift=vec2((cracks.x*.055+(grain-.5)*.014),flick*.188)*roughness*min(1.,12./dist);
       vec3 refl=vec3(0.);
       float g=hash21(floor(gl_FragCoord.xy))-.5;
       for(int i=-3;i<=3;i++){
          vec2 offset=vec2(g*.004,(float(i)+g)*.016)*roughness;
          vec2 img=clamp(pix+shift+offset,vec2(.001),vec2(.999));
          refl+=texture2D(mirror,img).rgb*(4.-abs(float(i)))*.0625;
       }
       float fresnel=.025+.69*pow(1.-clamp(cosTheta,0.,1.),4.);
       float frac=(.096+.53*wet+.045*(1.-mat)+park*.077)*fresnel;
       float pos=abs(x);
       float dash=1.-smoothstep(2.97,3.06,abs(mod(d+6.,12.)-6.));
       float yellow=band(ax,5.16,.066);
       float line=band(x,0.,.08)*dash;
       float paved=band(pos,4.8,.077);
       float edge=band(ax,5.88,.19);
       float seam=band(mod(d+16.,32.),16.,.027);
       float tracks=band(abs(ax-1.91),.86,.31);
       vec3 base=tex*vec3(.46,.485,.51)*(.68+.32*variation)*mix(1.,.68,tracks);
       float wear=smoothstep(.29,.69,grain+.28*(1.-mat)+.55*variation);
       vec3 paint=vec3(.61,.61,.58)*max(paved,line)+vec3(.65,.43,.104)*yellow;
       if(park>.5){
          paint=vec3(.51,.52,.49)*max(band(ax,5.4,.058),step(5.4,ax)*band(mod(d+1.33,2.66667),1.33,.056));
          float q=mod(d+16.,32.)-16.;
          float shaft=band(x,0.,.152)*band(q,-.69,1.21);
          float triangle=step(abs(x),max(0.,.86-.48*q))*step(.17,q);
          paint+=vec3(.57,.55,.49)*max(shaft,triangle);
          seam=max(seam,band(mod(d+4.,8.),4.,.012));
          base*=.6;
       }
       base+=paint*wear;
       base*=1.-.7*seam;
       if(park<.5&&edge>.1)base=mix(base,vec3(.07,.075,.076)*(.28+step(.12,mod(d,.28))),edge);
       vec3 pool=vec3(.046,.071,.104);
       float alt=pulse(d,32.);
       float corridor=pulse(d,8.);
       float scatter=.23+.65*corridor;
       vec3 amber=mix(vec3(1.,.63,.36),vec3(.58,.72,.91),span);
       pool+=open*amber*alt*(.22+.5*smoothstep(0.,4.4,ax));
       pool+=scatter*(.42+.32*exp(-sq((ax-2.8)*.35)))*(hot*vec3(1.,.47,.15)+tunnel*vec3(.71,.97,.92)+park*vec3(.49,.72,.84));
       float fwd=local.y;
       float spread=max(.24,.487+.129*(fwd-1.8));
       float mainBeam=exp(-sq((abs(local.x)-.675)/spread))*smoothstep(2.07,3.38,fwd)*(1.-smoothstep(5.,25.,fwd));
       float beam=exp(-sq(local.x/(1.+spread)))*.61*smoothstep(2.2,8.,fwd)*(1.-smoothstep(9.,42.,fwd));
       float red=oval(vec2(abs(local.x)-.64,fwd+2.33),vec2(.53,1.13));
       pool+=vec3(.82,1.13,1.38)*(mainBeam*2.66+beam)*lights;
       pool+=vec3(.78,.012,.004)*red*(.61*lights+brake*1.27);
       vec3 color=base*pool;
       color+=refl*frac*grit*.67;
       color+=vec3(.074,.0013,.001)*red*(lights*.4+brake)*(1.-roughness);
       float under=softbox(local-vec2(0.,-.05),vec2(.76,1.89),.81);
       float inner=softbox(local,vec2(.795,1.86),.418);
       float contact=oval(vec2(tire,wheel),vec2(.195,.205));
       color*=max(.014,(1.-.67*under)*(1.-.82*inner)*(1.-.97*contact));
       color=mix(color,fogCol,1.-exp(-dist*.0062));
       gl_FragColor=vec4(color,1.);
    }`})
 const road=new T.Group()
 for(let d=-256;d<length+384;d+=128){
    const B=[],uv=[],ids=[]
    for(let i=0;i<=128;i++){
      const s=d+i
      for(const x of [-17.2,17.2]){
        const p=sample(s,x)
        B.push(p.x,0,p.z);uv.push(x,s)
      }
      if(i>0){let j=2*i;ids.push(j-2,j-1,j,j-1,j+1,j)}
    }
    const g=new T.BufferGeometry()
    g.setAttribute('position',new T.Float32BufferAttribute(B,3))
    g.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
    g.setIndex(ids)
    const mesh=new T.Mesh(g,m)
    mesh.userData.start=d;road.add(mesh)
 }
 scene.add(road)
 const forward=new T.Vector3()
 function reflect(camera){
   probe.copy(camera)
   probe.position.y*=-1
   camera.getWorldDirection(forward);forward.y*=-1
   probe.up.set(0,1,0).applyQuaternion(camera.quaternion)
   probe.up.x*=-1;probe.up.z*=-1
   probe.lookAt(forward.add(probe.position))
   road.visible=false
   renderer.setRenderTarget(target);renderer.render(scene,probe)
   road.visible=true
 }
 return {road,reflect,update(s){
   for(let r of road.children)r.visible= Math.abs(r.userData.start+64-s)<342
 }}
}
