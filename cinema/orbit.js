// A fictitious gas giant, its ring plane and a tidally heated moon.
import * as T from 'three'
const {sin,cos,PI,exp}=Math
const V=(...a)=>new T.Vector3(...a)
const fields=`
 uniform sampler2D field;
 uniform float t,beat;
 float n(vec2 p){return texture2D(field,p/256.).x;}
 float f(vec2 p){
   mat2 spin=mat2(.82,-.57,.57,.82);
   float total=0.;float weight=.53;
   for(int i=0;i<6;i++){total+=weight*n(p);weight*=.51;p=2.1*spin*p+3.27;}
   return total;
 }
`
export function orbit(renderer){
 const scene=new T.Scene(),cam=new T.PerspectiveCamera(49,16/9,.035,1900)
 let seed=1041
 const random=()=>(seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296
 const field=new T.DataTexture(Uint8Array.from({length:65536},()=>random()*256),256,256,T.RedFormat)
 field.magFilter=field.minFilter=T.LinearFilter;field.wrapS=field.wrapT=T.RepeatWrapping;field.needsUpdate=true
 const U={field:{value:field},t:{value:0},beat:{value:0}}
 const sky=new T.Mesh(new T.SphereGeometry(900,64,32),new T.ShaderMaterial({uniforms:U,side:T.BackSide,depthWrite:false,
 vertexShader:`varying vec3 dir;void main(){dir=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);}`,
 fragmentShader:fields+`
 varying vec3 dir;
 void main(){
   vec3 d=normalize(dir);
   vec2 p=d.xy*4.1+d.z*vec2(.42,1.3)+vec2(5.+t*.005,3.);
   float a=f(p*1.8);
   float b=.72*f(p*3.7+a*3.)+.28*f(d.yz*13.+a*3.);
   float c=.65*f(p*6.1+vec2(a,b)*2.)+.35*f(d.zx*23.+a*2.);
   float strip=exp(-2.6*abs(d.y-.26*d.x+.74*(a-.55)));
   vec3 col=vec3(.002,.002,.014);
   vec3 tint=mix(vec3(.03,.19,.51),vec3(.76,.082,.135),smoothstep(.38,.65,a));
   col+=strip*tint*(.03+pow(b,3.)*2.51)*smoothstep(.21,.67,c);
   col+=vec3(.45,.35,.46)*pow(strip*b*1.28,5.)*(.45+beat*.55);
   float sun=length(d-normalize(vec3(-.87,.34,-.61)));
   col+=vec3(1.,.65,.36)*(.0016/(.00015+sun*sun)+.1*exp(-3.*sun));
   gl_FragColor=vec4(col,1.);
   #include <colorspace_fragment>
 }`}))
 sky.frustumCulled=false;sky.renderOrder=-9;scene.add(sky)
 const vertices=[],lum=[]
 for(let i=0;i<12800;i++){
  const p=V(random()-.5,random()-.5,random()-.5).normalize().multiplyScalar(140+random()*620)
  vertices.push(...p.toArray());lum.push(.13+random()**8*1.9)
 }
 const stars=new T.BufferGeometry()
 stars.setAttribute('position',new T.Float32BufferAttribute(vertices,3));stars.setAttribute('lux',new T.Float32BufferAttribute(lum,1))
 scene.add(new T.Points(stars,new T.ShaderMaterial({uniforms:U,blending:T.AdditiveBlending,transparent:true,depthWrite:false,
  vertexShader:`attribute float lux; varying float b;uniform float t;void main(){
   b=lux*(.8+.2*sin(position.z+t));gl_PointSize=1.1+lux*2.3;
   gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
  }`,
  fragmentShader:`varying float b;void main(){float r=length(gl_PointCoord-.5);
    gl_FragColor=vec4(.78,.89,1.,b*exp(-18.*r*r));}`})))
 const pole=new T.Group();pole.rotation.z=-.28;scene.add(pole)
 const sphereVertex=`varying vec3 N,P,Q;void main(){
   Q=position;N=mat3(modelMatrix)*normal;P=(modelMatrix*vec4(position,1.)).xyz;
   gl_Position=projectionMatrix*viewMatrix*vec4(P,1.);
 }`
 const planet=new T.Mesh(new T.SphereGeometry(8,160,96),new T.ShaderMaterial({uniforms:U,vertexShader:sphereVertex,
 fragmentShader:fields+`
 varying vec3 N,P,Q;
 void main(){
   vec3 normal=normalize(N),eye=normalize(cameraPosition-P),star=normalize(vec3(-.87,.34,-.61));
   vec3 local=normalize(Q);
   float lat=local.y;
   vec2 p=vec2((local.x+.64*local.z)*7.,lat*29.);
   float cloud=.59*f(p*.7+vec2(t*.02,0.))+.41*f(vec2(local.z*6.,lat*15.))-.5;
   float y=lat+.018*cloud+.035*sin(p.x*.6+lat*11.)*cloud;
   float flow=f(vec2(p.x*.41,y*98.))+.12*sin(y*102.+cloud*6.)+.15*sin(y*26.);
   vec3 gas=mix(vec3(.045,.10,.22),vec3(.52,.19,.09),smoothstep(.17,.64,flow));
   gas=mix(gas,vec3(1.,.74,.47),smoothstep(.47,.85,flow+.32*cloud));
   float light=dot(normal,star);
   float edge=pow(1.-max(0.,dot(normal,eye)),3.3);
   float rings=1.-.41*smoothstep(.28,.32,-lat)*(1.-smoothstep(.35,.44,-lat));
   vec3 col=gas*(.015+1.19*pow(max(0.,light),.75)*rings);
   col+=vec3(.052,.19,.43)*edge*(1.+beat*.46)+vec3(.43,.28,.16)*edge*smoothstep(-.27,.45,light);
   gl_FragColor=vec4(col,1.);
   #include <colorspace_fragment>
 }`}))
 pole.add(planet)
 const rings=new T.Mesh(new T.RingGeometry(9.7,17.8,256,1),new T.ShaderMaterial({uniforms:U,transparent:true,side:T.DoubleSide,depthWrite:false,
  vertexShader:sphereVertex,fragmentShader:fields+`
   varying vec3 N,P,Q;
   void main(){
    float r=length(Q);float k=(r-9.7)/8.1;
    vec3 star=normalize(vec3(-.87,.34,-.61));
    float shadow=dot(P,star)>0.?1.:.073+.927*smoothstep(7.4,8.5,length(cross(P,star)));
    float fine=n(vec2(1.,r*33.))*.52+.3*n(vec2(.2,r*9.));
    float band=smoothstep(0.,.15,k)*(1.-smoothstep(.82,1.,k))*(1.-smoothstep(.0,.028,.034-abs(k-.608)));
    vec3 c=mix(vec3(.23,.18,.26),vec3(1.,.74,.48),.4+.46*sin(r*3.14));
    gl_FragColor=vec4(c*shadow*(.56+.74*fine),band*(.35+fine));
    #include <colorspace_fragment>
  }`}))
 rings.rotation.x=PI/2;pole.add(rings)
 const moon=new T.Mesh(new T.IcosahedronGeometry(2.35,34),new T.ShaderMaterial({uniforms:U,vertexShader:sphereVertex,fragmentShader:fields+`
 varying vec3 N,P,Q;
 void main(){
   vec2 p=Q.xy*2.+Q.z*vec2(.4,.3);
   float a=f(p*3.1),b=f(p*8.2+a*2.);
   float hot=exp(-110.*abs(a+.12*b-.55));
   vec3 normal=normalize(N);
   float light=max(0.,dot(normal,normalize(vec3(-.87,.34,-.61))));
   vec3 c=vec3(.38,.35,.41)*(.058+light)*pow(b,2.)+vec3(1.,.19,.024)*hot*(.45+beat);
   c+=vec3(.25,.34,.6)*pow(1.-max(dot(normal,normalize(cameraPosition-P)),0.),5.);
   gl_FragColor=vec4(c,1.);
   #include <colorspace_fragment>
 }`}))
 moon.position.set(13,4,17);scene.add(moon)
 const stones=new T.InstancedMesh(new T.DodecahedronGeometry(1),new T.MeshStandardMaterial({flatShading:true,roughness:.81}),1650)
 for(let i=0;i<1650;i++){
   const rad=10+random()*8,theta=random()*2*PI,r=.013+random()**6*.18
   const m=new T.Matrix4().makeRotationFromEuler(new T.Euler(theta,random()*6,random()*6)).scale(V(r,r*.64,r*1.24))
   m.setPosition(rad*sin(theta),random()*.7-.35,rad*cos(theta));stones.setMatrixAt(i,m);stones.setColorAt(i,new T.Color(.34,.26,.23).multiplyScalar(.35+random()))
 }
 pole.add(stones)
 const key=new T.DirectionalLight(0xffd1ac,3.7)
 key.position.set(-.87,.34,-.61);scene.add(key,new T.HemisphereLight(0xbad6ff,0x6f5396,.79))
 const dustGeo=new T.BufferGeometry(),stream=[],tails=[]
 for(let i=0;i<950;i++){
   const theta=random()*2*PI,r=1.8+random()**2*29,z=-random()*90
   for(let j=0;j<2;j++){stream.push(r*sin(theta),r*cos(theta),z);tails.push(j*(.1+random()*1.4))}
 }
 dustGeo.setAttribute('position',new T.Float32BufferAttribute(stream,3))
 dustGeo.setAttribute('tail',new T.Float32BufferAttribute(tails,1))
 const dust=new T.LineSegments(dustGeo,new T.ShaderMaterial({uniforms:U,blending:T.AdditiveBlending,depthWrite:false,transparent:true,
   vertexShader:`attribute float tail;uniform float t;varying float z;void main(){
    vec3 p=position;p.z=-mod(-p.z-t*32.,90.);z=-p.z;p.z-=tail;
    gl_Position=projectionMatrix*vec4(p,1.);
   }`,fragmentShader:`varying float z;uniform float t,beat;void main(){
      float flux=max(1.-smoothstep(10.,14.,t),smoothstep(48.,57.,t));
      gl_FragColor=vec4(.52,.84,1.,flux*(.21+.48*beat)*smoothstep(.5,3.,z)*(1.-smoothstep(9.,36.,z)));
   }`}))
 dust.frustumCulled=false;scene.add(dust)
 return (t,f)=>{
   U.t.value=t;U.beat.value=f.kick_energy*.68+.32*f.bass_energy
   stones.rotation.y=.019*t;planet.rotation.y=t*.034;moon.rotation.y=t*.08
   let pos,look,roll=0,lens=46
   function shot(a,b,p,q,l,m,r=0,field=46){
    const u=(t-a)/(b-a)
    pos=V(...p).lerp(V(...q),u);look=V(...l).lerp(V(...m),u);roll=r*(u-.5);lens=field
   }
   const B=60/144
   if(t<16*B)shot(0,16*B,[3,22,117],[2,12,75],[19,10,0],[-3,4,0],.2,47)
   else if(t<32*B)shot(16*B,32*B,[2,12,75],[-8,4,32],[-3,4,0],[1,1,0],-.16,44)
   else if(t<48*B)shot(32*B,48*B,[-16,9,19],[-7,5,11],[1,1,0],[3,0,0],-.26,52)
   else if(t<64*B)shot(48*B,64*B,[-20,7,-5],[-10,4,-17],[-8,2,1],[1,0,-1],.39,59)
   else if(t<80*B)shot(64*B,80*B,[7,6,21],[16,4.9,23],[13,4,17],[12.5,4,17],.24,49)
   else if(t<96*B)shot(80*B,96*B,[17,6,25],[10,10,21],[5,2,3],[1,1,0],-.3,47)
   else if(t<112*B)shot(96*B,112*B,[19,-10,3],[16,-5,-9],[3,1,0],[0,1,0],.58,54)
   else if(t<128*B)shot(112*B,128*B,[7,-4,-18],[-10,2,-26],[0,1,0],[0,1,0],-.37,57)
   else shot(128*B,60,[-10,2,-26],[-47,23,-146],[0,1,0],[2,1,0],.52,52)
   cam.position.copy(pos);cam.lookAt(look);cam.rotateZ(roll+.05*sin(t*.62))
   cam.fov=lens-1.26*f.kick_energy-2*f.drop_impact;cam.aspect=renderer.domElement.width/renderer.domElement.height;cam.updateProjectionMatrix()
   renderer.render(scene,cam)
 }
}
