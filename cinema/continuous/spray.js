import * as T from 'three'
import {sample,ease,sin,cos,abs,PI,mod,sat} from './route.js'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
// Distant traffic, softly luminous tail clusters and road spray. Traffic
// never intersects the near lane of the tracking vehicle.
const clr=(c,b=1)=>new T.Color(c).multiplyScalar(b)
function box(parent,x,y,z,w,h,d,m,round=0){
 const mesh=new T.Mesh(round?new RoundedBoxGeometry(w,h,d,2,round):new T.BoxGeometry(w,h,d),m)
 mesh.position.set(x,y,z);parent.add(mesh);return mesh
}
const standard=c=>new T.MeshStandardMaterial({color:c,metalness:.53,roughness:.32})
const lit=(r,g,b)=>new T.MeshBasicMaterial({color:new T.Color(r,g,b)})
function sedan(index){
 const group=new T.Group()
 const body=standard([0x151a22,0x49535b,0x2c2027,0x77766b][index%4])
 const glass=standard(0x0b161d),trim=standard(0x111112)
 const led=lit(4,.01,.005)
 const extra=index%2?.22:0
 box(group,0,.63,0,1.82,.92,4.35,body,.21)
 box(group,0,1.08,.1,1.64,.82+extra,2.92,glass,.29)
 box(group,0,1.29+extra,.12,1.56,.41,2.4,body,.2)
 box(group,0,.675,2.176,.37,.171,.023,lit(.21,.27,.24))
 box(group,0,.33,2.144,1.77,.21,.082,trim,.027)
 for(const s of [-1,1]){
   box(group,s*.626,.835,2.16,.44,.089,.077,led,.028)
   box(group,s*.794,.759,2.16,.083,.17,.081,led,.024)
   box(group,s*.94,1.03,-.94,.16,.15,.24,body,.056)
   for(const r of [-1,1])box(group,s*.766,.321,r*1.36,.27,.64,.64,trim,.107)
 }
 return {group,led}
}
export function spray(scene){
 const cars=[0,1,2,3].map(sedan)
 cars.forEach(({group})=>scene.add(group))
 const droplets=[]
 const puff=new T.PlaneGeometry(1,1)
 const mat=new T.ShaderMaterial({transparent:true,depthWrite:false,blending:T.NormalBlending,
 uniforms:{clock:{value:0},amount:{value:0}},vertexShader:`
   varying vec2 coord;
   varying float age;
   void main(){
     vec4 pos=instanceMatrix[3];
     age=instanceMatrix[0].y;
     vec4 center=modelViewMatrix*pos;
     center.xy+=position.xy*vec2(instanceMatrix[0].x,instanceMatrix[1].y);
     gl_Position=projectionMatrix*center;
     coord=position.xy*2.;
   }`,fragmentShader:`
   varying vec2 coord;
   varying float age;
   uniform float clock,amount;
   void main(){
      float shape=max(0.,1.-dot(coord,coord));
      float grain=.65+.28*sin(11.*coord.x+clock*4.)*sin(8.*coord.y-clock*7.);
      float a=.106*amount*shape*shape*(1.-age)*grain;
      gl_FragColor=vec4(mix(vec3(.35,.13,.11),vec3(.18,.23,.28),smoothstep(.0,.29,age)),a);
   }`})
 const mist=new T.InstancedMesh(puff,mat,128)
 mist.frustumCulled=false
 scene.add(mist)
 const M=new T.Matrix4()
 return (s,t,level)=>{
   mat.uniforms.clock.value=t
   mat.uniforms.amount.value=level
   for(let i=0;i<mist.count;i++){
      const side=i%2?-.83:.83
      const age=mod(i*.61803+t*2.39,1)
      const w=.42+age*1.9
      const p=sample(s.d-1.46-age*7,s.side+side*(1+.56*age)+.36*age*cos(i*2.4),.06+(.27+.13*sin(i*77.4))*age)
      M.makeScale(w,w*.45,1).setPosition(p.x,p.y,p.z);M.elements[1]=age
      mist.setMatrixAt(i,M)
   }
   mist.instanceMatrix.needsUpdate=true
   cars.forEach(({group,led},i)=>{
      const d=s.d+[41,67,121,164][i]+[17,23,27,39][i]*sin(.081*t+i*3.7)
      const p=sample(d,i%2?-1.75:1.75)
      group.position.copy(p);group.rotation.y=p.angle
      led.color.setRGB(2.54+6.3*cos(.25*t+i)**18,.02,.009)
   })
 }
}
