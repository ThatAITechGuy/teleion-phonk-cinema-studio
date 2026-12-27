// The pages are held on a registration pin. Discrete cuts and coloured light
// follow each phrase. The photographed ink is not stretched or morphed.
import * as T from 'three'
export async function production(renderer,opts){
 const all=await Promise.all(['vespera','helmet','run'].map(x=>new T.TextureLoader().loadAsync('assets/'+x+'.png')))
 const camera=new T.OrthographicCamera(-1,1,1,-1,0,2)
 const uniforms={panel:{value:null},sec:{value:0},energy:{value:0},hit:{value:0},groove:{value:0},pose:{value:0}}
 const quad=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({uniforms,vertexShader:`
 varying vec2 v;
 void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}
 `,fragmentShader:`
 varying vec2 v;
 uniform sampler2D panel;uniform float sec,energy,hit,groove,pose;
 float hash(vec2 p){return fract(52.982*fract(dot(p,vec2(.06711,.005837))));}
 void main(){
   vec3 printColor=texture2D(panel,v).rgb;
   float red=smoothstep(.18,.58,printColor.r-printColor.g);
   float l=dot(printColor,vec3(.299,.587,.114));
   float black=1.-smoothstep(.059,.34,l);
   float cut=smoothstep(.35,.88,abs(2.*v.x-1.));
   float x=min(v.x,1.-v.x);
   float y=abs(v.y-.5);
   vec3 c=mix(vec3(l*.79,l*.83,l*.94),printColor,.63+.37*groove);
   c=c*(.87+.08*energy+.054*hit);
   c+=vec3(1.,.12,.034)*(.16+.24*hit)*red;
   float beam=pose==1.?.596:pose==0.?.84:.645;
   float glow=exp(-abs(v.y-beam)*93.)*exp(-abs(v.x-.5)*4.);
   c+=vec3(1.,.078,.025)*glow*energy*.55;
   // Thin mirrored oscilloscopes live on the border, never across the face.
   float wave=sin(v.y*41.+sec*2.2)*sin(v.y*93.-sec*4.65)*.33+sin(v.y*21.+sec*2.5)*.36;
   float d=x-(.023+.027*energy*(1.+wave)*exp(-y*2.1));
   float a=exp(-abs(d)*830.)*.81+exp(-abs(d)*220.)*.34+exp(-abs(d)*21.)*.19;
   c+=vec3(1.,.11,.056)*a*groove*(.27+.72*energy)*(1.-smoothstep(.31,.495,y));
   float cell=floor(v.y*70.-v.x*16.);
   float spark=hash(vec2(cell,2.));
   float shaft=fract(v.x+.17*v.y+sec*(.17+spark*.42)+spark*23.);
   float fleck=smoothstep(.91,1.,shaft)*smoothstep(.94,1.,fract(v.y*70.-v.x*16.));
   c+=fleck*cut*black*vec3(1.,.8,.67)*energy;
   gl_FragColor=vec4(c,1.);
 }`}))
 return t=>{
   const b=t/.45,section=Math.floor((t+.0001)/3.6)%24
   const panel=[0,0,1,1,2,2,1,2,1,2,0,0,1,1,2,2,2,1,2,1,1,2,2,0][section]
   const groove=t<7.2?.21:t<36?1:t<50.4?.18:1
   let beat=0
   for(let step of [0,3,6,8,11,14])beat=Math.max(beat,Math.exp(-((b*4+16-step+.0001)%16)*.72))
   uniforms.panel.value=all[panel];uniforms.hit.value=beat;uniforms.energy.value=(.19+.73*beat+.076*Math.sin(13.96*t))*groove
   uniforms.pose.value=panel;uniforms.groove.value=groove;uniforms.sec.value=t
   renderer.render(quad,camera)
 }
}
