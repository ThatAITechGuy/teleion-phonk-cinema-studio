// Small air inclusions travel with the measured horizontal velocity.
// Each independent packet lives under eight seconds. Reconstructing the same
// packets from the previous 32 snapshots makes section boundaries continuous.
import * as T from 'three'
const stride=112*224*4
const {hypot,sin,cos,min,max,floor,abs}=Math
function hash(i){i=Math.imul(i^0x238b9bb3,0x045d9f3b);i=Math.imul(i^(i>>>16),0x045d9f3b);return ((i^(i>>>16))>>>0)/4294967296}
export function particles(scene,sim,minute,w){
 const origin=minute*60-8
 const capacity=5600
 const g=new T.BufferGeometry()
 const pos=new T.BufferAttribute(new Float32Array(capacity*3),3),alpha=new T.BufferAttribute(new Float32Array(capacity*2),2)
 g.setAttribute('position',pos);g.setAttribute('air',alpha)
 const points=new T.Points(g,new T.ShaderMaterial({vertexShader:`
  attribute vec2 air;
  uniform float width;
  varying float opacity;
  void main(){
   vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.);
   opacity=air.y;
   gl_PointSize=clamp(air.x*projectionMatrix[0][0]*width/max(.1,p.w),1.,12.);
   gl_Position=p;
  }`,
  fragmentShader:`
   varying float opacity;
   void main(){
    vec2 xy=(gl_PointCoord-.5)*2.;
    float edge=1.-smoothstep(.68,1.,length(xy));
    float light=.4+.51*smoothstep(.26,.74,length(xy))+.35*smoothstep(-.35,.55,xy.y);
    gl_FragColor=vec4(vec3(.74,.86,.87)*light,opacity*edge);
   }`,
  uniforms:{width:{value:w}},transparent:true,depthWrite:false,depthTest:true}))
 points.frustumCulled=false;points.renderOrder=5;scene.add(points)
 function lookup(dt,x,z,v){
   const tx=x*20+55.5,tz=z*20+111.5
   if(tx<1||tx>110||tz<1||tz>222){v.fill(0);return}
   const i=floor(tx),j=floor(tz),a=tx-i,b=tz-j
   const k=min(271,max(0,floor(dt))),t=min(1,max(0,dt-k))
   const d=k*stride+(i+112*j)*4
   for(let c=0;c<4;c++){
    const u=d+c,p=u+stride
    const ca=(1-b)*((1-a)*sim[u]+a*sim[u+4])+b*((1-a)*sim[u+448]+a*sim[u+452])
    const cb=(1-b)*((1-a)*sim[p]+a*sim[p+4])+b*((1-a)*sim[p+448]+a*sim[p+452])
    v[c]=ca+(cb-ca)*t
   }
   v[0]=(v[0]-128)*1.2/127;v[1]=(v[1]-128)*1.2/127;v[2]=(v[2]-128)/127;v[3]/=255
 }
 const vel=new Float32Array(4),mid=new Float32Array(4)
 let packets=[],prev=-Infinity,next=-Infinity
 function make(index){
   const id=index*79
   const x=(hash(id)-.5)*3.12,z=hash(id+1)*9.5-5.38
   const birth=index/184
   lookup((birth-origin)*4,x,z,vel)
   const power=hypot(vel[0],vel[1])+.31*vel[3]
   if(power<.22||hash(id+7)>power*1.37)return
   const size=.00135+.00335*hash(id+9)
   packets.push({x,z,birth,time:birth,period:1.42+hash(id+2)*6.1,size,spin:hash(id+3)*5.3,n:1+floor(hash(id+5)*7)})
 }
 return t=>{
    if(t<prev||t-prev>.14){packets=[];next=Math.ceil((t-7.6)*184)}
    prev=t
    while(next<=t*184)make(next++)
    let count=0
    packets=packets.filter(a=>a.birth+a.period>t)
    for(const a of packets){
      while(t-a.time>1e-6){
        const dt=min(1/24,t-a.time),s=(a.time-origin)*4
        lookup(s,a.x,a.z,vel)
        lookup(s+dt*2,a.x+vel[0]*dt*.5,a.z+vel[1]*dt*.5,mid)
        a.x+=dt*mid[0];a.z+=dt*mid[1];a.time+=dt
      }
      lookup((t-origin)*4,a.x,a.z,vel)
      const speed=hypot(vel[0],vel[1])
      const life=(t-a.birth)/a.period
      const opa=min(1,life*8,(1-life)*4)*min(1,speed*3)*.89
      const y=.028*vel[2]+.018*vel[3]+.006
      for(let j=0;j<a.n&&count<capacity;j++){
        const d=a.size*j*1.87*(1+life)
        const phi=a.spin*8+j*1.76+life*2
        pos.setXYZ(count,a.x+d*cos(phi),y,a.z+d*sin(phi))
        alpha.setXY(count,a.size*(1-j*.078),opa)
        count++
      }
    }
    pos.needsUpdate=true;alpha.needsUpdate=true;g.setDrawRange(0,count)
 }
}
