import * as T from 'three'
import {sample,lane,sin,cos,PI,ease,sat,mod} from './route.js'
// Wet glass is evaluated in metre-like screen space. The two wiper pivots
// follow an oscillating crank. For every point in their swept arcs we invert
// that motion to find the most recent blade crossing.
export function weatherTake(time,opts){
  const lap=Math.floor(time/120),t=mod(time,120)
  const seed=lap%2
  const phase=lap*2.399963
  const offset=lap?388*(.5+.5*cos(phase)):0
  const delta=lap?246*(.5+.5*sin(phase)):0
  const cruise=20.51-(offset+delta)/120
  const d=1584+t*cruise+41*sin(t*.069)+16*sin(t*.13)+offset
  const lead=15.6+2.46*sin(t*.204+phase)+4.5*sin(t*.071+phase*.7)+4.*sin(phase*.32)
  const a=sample(d).angle,dx=(lane(d+.7)-lane(d-.7))/1.4
  const v=cruise+41*.069*cos(t*.069)+16*.13*cos(t*.13)
  const side=lane(d)+.22*sin(t*.4)
  const behind=lane(d-lead)+(.38+.16*sin(.08*t))*(seed?1:-1)-side
  const angle=sample(d-lead).angle
  const turn=sin((angle-a)*.24)
  const taxi=seed?-.12:.14
  const motion={d,v,side,heading:a-Math.atan(dx),turn,pitch:0,roll:turn*.43,lights:1,brake:Math.pow(Math.max(0,cos(t*.28+seed)),9)*.93}
  return {from:[behind+taxi,1.245+.027*sin(t*1.18),lead],
    to:[lane(d+13)-side+.41*sin(t*.241),1.11+.13*cos(t*.4),-14],
    rough:.43,focal:27.5+3.17*cos(phase),iris:3.4,focus:lead+1.31,roll:.005*sin(t*.85+seed),motion,gain:1.09+.145*sin(phase),
    since:lap*120,until:(lap+1)*120}
}
const U=value=>({value})
const vertexShader='varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}'
export function conditions(sec){
 const t=sec%120
 const weight=.215+.685*ease(1,31,t)-.24*ease(40,55,t)+.28*ease(67,83,t)-.69*ease(91,116,t)
 const integral=(a,b)=>{let x=sat((t-a)/(b-a));return (b-a)*(x*x*x-.5*x*x*x*x)+Math.max(0,t-b)}
 const sum=.215*t+.685*integral(1,31)-.24*integral(40,55)+.28*integral(67,83)-.69*integral(91,116)
 let lightning=0,index=0
 for(const [n,on] of [26.18,60.62,84.21].entries()){
    const dt=t-on
    if(dt>=0&&dt<1.48){
      index=n+1
      lightning=Math.exp(-dt*5.6)*.79+.41*Math.exp(-Math.pow((dt-.14)/.054,2))
    }
 }
 return {weight,sum,lightning,index,t}
}
export async function rain(renderer,w,h,opts){
 const config=await (await fetch('assets/weather.json')).json()
 const source=new T.WebGLRenderTarget(w,h,{generateMipmaps:true,minFilter:T.LinearMipmapLinearFilter,depthBuffer:false})
 const film=new T.WebGLRenderTarget(w,h,{type:T.HalfFloatType,depthBuffer:false})
 const uni={clock:U(0),turn:U(0),aspect:U(w/h),rainfall:U(0),skyFlash:U(0),eventId:U(0),surface:U(film.texture),frame:U(source.texture),
   px:U(new T.Vector2(1/w,1/h)),frequency:U(1),fog:U(config.fog),slip:U(config.slip),clearance:U(config.clear),drain:U(config.drain),strength:U(opts.drops??1)}
 const noise=`
 float n(vec2 p){vec3 v=fract(p.xyx*vec3(.1031,.1030,.0973));v+=dot(v,v.yzx+33.33);return fract((v.x+v.y)*v.z);}
 float smoothNoise(vec2 p){
   vec2 q=floor(p),f=fract(p);f=f*f*(3.-2.*f);
   return mix(mix(n(q),n(q+vec2(1,0)),f.x),mix(n(q+vec2(0,1)),n(q+vec2(1,1)),f.x),f.y);
 }
 float sq(float x){return x*x;}
 `
 const dew=new T.ShaderMaterial({vertexShader,uniforms:uni,depthTest:false,depthWrite:false,fragmentShader:noise+`
 varying vec2 v;
 uniform float clock,turn,frequency,aspect,rainfall,slip,drain,clearance,strength;
 float blade=0.,streak=0.,deposit=0.;
 float swept(vec2 p,float farDistance,float start,float arc){
    float theta=atan(p.y,p.x);
    float radius=length(p);
    float x=(theta-start)*1./arc;
    float phase=acos(clamp(1.-2.*x,-1.,1.))*.159154943;
    float recent=min(fract(turn-phase),fract(turn+phase))/frequency;
    float sector=smoothstep(-.001,.006,x)*(1.-smoothstep(.997,1.002,x))*smoothstep(.21,.23,radius)*(1.-smoothstep(farDistance-.006,farDistance+.013,radius));
    float angle=start+arc*(.5-.5*cos(6.283185*turn));
    vec2 uv=mat2(cos(angle),-sin(angle),sin(angle),cos(angle))*p;
    float margin=smoothstep(.014,.032,uv.x)*(1.-smoothstep(farDistance-.006,farDistance+.014,uv.x));
    float taper=.0052+.0022*cos(uv.x*6.);
    float rubber=(1.-smoothstep(taper,taper+.005,abs(uv.y)))*margin;
    float arm=(1.-smoothstep(.011,.018,abs(uv.y+.018*smoothstep(.25,.53,uv.x))))*smoothstep(0.,.017,uv.x)*(1.-smoothstep(.58,.61,uv.x));
    float clip=exp(-sq((uv.x-.54)/.06)-sq(uv.y/.015));
    blade=max(blade,max(rubber,max(arm,clip)));
    deposit+=exp(-sq((abs(uv.y)-.014)/.008))*margin*.006*rainfall;
    streak+=sector*exp(-recent*9.)*(.71+.29*sin(730.*radius))*(.23+rainfall*.77);
    return mix(12.,recent,sector);
 }
 vec2 drops(vec2 p,float density,float since,float salt){
    vec2 cells=vec2(density,density*.75);
    vec2 id=floor(p*cells+salt);
    float period=.43+1.97*n(id+71.);
    float time=(clock+13.*n(id+78.))/period;
    float age=fract(time)*period;
    vec2 tag=id+floor(time)*vec2(3.27,11.86);
    float radius=(.05+.22*pow(n(tag+46.1),2.))*(.64+.49*rainfall);
    vec2 q=fract(p*cells+salt)-.5;
    q+=(vec2(n(tag+3.),n(tag+5.))-.5)*.43;
    q.y+=(age/period-.5)*(.08+radius*1.14)*drain;
    q.x+=slip*.074*sin(age*5.+tag.x);
    q*=vec2(1.,1.15-smoothstep(.1,.27,radius)*.39);
    float m=length(q);
    float ageFade=smoothstep(0.,.022,age)*smoothstep(0.,.12,period-age);
    float residual=1.-clearance;
    float mask=mix(residual,1.,1.-smoothstep(since-.018,since+.015,age));
    float chance=smoothstep(n(tag)-.05,n(tag)+.04,.13+.93*rainfall);
    float bump=1.-smoothstep(.08*radius,radius,m);
    float height=radius/density*sqrt(max(.0,bump))*mask*ageFade*chance;
    return vec2(height,bump*mask*ageFade*chance);
 }
 float trail(vec2 p,float stripe,float speed,float age){
    float id=floor(p.x*stripe);
    float noise=n(vec2(id,6.5));
    float t=clock*speed+noise*18.;
    float wave=sin(p.y*32.+id*77.+clock)*.08+sin(p.y*79.+noise*7.)*.021;
    float x=fract(p.x*stripe)-.5+wave;
    float y=fract(p.y*1.65+t)-.28;
    float bw=.034+.057*noise;
    return smoothstep(.13,.94,noise)*exp(-sq(x/bw))*smoothstep(-.04,.013,y)*
           exp(-max(.0,y)*8.)*smoothstep(.014,.53,age)*rainfall;
 }
 void main(){
   vec2 p=v*vec2(aspect,1.);
   float a=swept(p-vec2(.107,-.158),1.025,.237,1.288);
   float b=swept(p-vec2(.842,-.168),.983,.248,1.453);
   float age=min(a,b);
   vec2 d=drops(p,27.,age,2.8)+drops(p,49.,age,19.)+drops(p,111.,age,7.)+drops(p,185.,age,11.);
   float tracks=trail(p,18.,.18,age)+trail(p+vec2(.181,.282),27.,.241,age);
   float film=smoothstep(.01,.72,age)*(smoothNoise(p*vec2(60.,14.)+clock*vec2(.18,4.2))-.5);
   float run=film*rainfall*.0047+deposit+.0065*tracks;
   gl_FragColor=vec4((d.x+run)*strength,clamp(d.y+tracks,0.,1.),blade,clamp(age*.77+streak*.53,0.,1.));
 }`})
 const composite=new T.ShaderMaterial({uniforms:uni,vertexShader,depthTest:false,depthWrite:false,fragmentShader:noise+`
 uniform sampler2D frame,surface;
 uniform vec2 px;
 uniform float skyFlash,clock,fog,aspect,rainfall,eventId;
 varying vec2 v;
 float bolt(vec2 p){
   float y=p.y;
   float x=(eventId==1.?.67:(eventId==2.?.28:.56))+.102*(y-.72);
   float wiggle=.081*(smoothNoise(vec2(6.*y,eventId))-.5)+.036*(smoothNoise(vec2(y*32.,3.*eventId))-.5)+.012*(smoothNoise(vec2(y*123.,eventId+12.))-.5);
   float d=abs(x-p.x+wiggle);
   float fork=abs(x-p.x+wiggle*.94-max(0.,.831-y)*.35);
   return ((.0008/(d+.00074)+.00021/(fork+.0009))+.023/(.034+d))*smoothstep(.55,.74,y);
 }
 void main(){
   vec2 p=v;
   vec4 H=texture2D(surface,p);
   vec2 grad=vec2(texture2D(surface,p+vec2(px.x,0.)).r-texture2D(surface,p-vec2(px.x,0.)).r,
                  texture2D(surface,p+vec2(0.,px.y)).r-texture2D(surface,p-vec2(0.,px.y)).r);
   vec2 G=clamp(grad*379.,-.97,.97);
   vec2 a=clamp(p+G*vec2(.042,.086),vec2(.002),vec2(.998));
   float blur=.13+(.28+1.92*rainfall)*H.a+.93*H.g;
   vec3 c=textureLod(frame,a,blur).rgb;
   vec3 broad=textureLod(frame,a,5.16).rgb;
   float haze=fog*2.8+rainfall*(.082+.168*H.a);
   c=mix(c,broad,haze);
   c+=vec3(.11,.151,.185)*(haze+.135*rainfall);
   vec2 skySpace=clamp(p+G*.011,.0,.999);
   if(skyFlash>.007){
     float sky=smoothstep(.41,.85,p.y)*smoothstep(.005,.32,c.b);
     c+=skyFlash*vec3(.57,.72,.96)*(.115+sky*(.68+bolt(skySpace)));
   }
   float drops=length(G);
   c*=1.-.45*H.g-.083*drops;
   c+=max(.0,G.y)*(.55+.4*H.g)*(broad+.12);
   c+=max(vec3(0.),textureLod(frame,clamp(.7-p*.35+G*.17,.002,.998),2.1).rgb-.16)*H.g*.48;
   float roadGlare=exp(-sq((p.y-.39)/.166))*.28;
   c+=roadGlare*rainfall*broad;
   c=mix(c,vec3(.008,.011,.015),smoothstep(.05,.99,H.b)*.982);
   // A soft, out-of-focus dashboard lip and A-pillar falloff.
   float y=.058+.082*sq(2.*p.x-1.)+.014*sin(p.x*6.);
   float cabin=1.-smoothstep(y-.009,y+.01,p.y);
   vec3 dash=vec3(.014,.018,.028)+.08*broad+exp(-sq((p.y-y+.017)/.004))*.018;
   c=mix(c,dash,cabin);
   float border=smoothstep(.46,.54,abs(p.x-.5)+.051*sq(p.y))*.84;
   c=mix(c,vec3(.008,.009,.014),border);
   c+=(n(gl_FragCoord.xy+clock)-.5)*.024;
   gl_FragColor=vec4(c,1.);
 }`})
 const quad=new T.Mesh(new T.PlaneGeometry(2,2),dew)
 const cam=new T.OrthographicCamera(-1,1,1,-1,0,2)
 return {source,finish(time){
   const {weight,sum,t,lightning,index}=conditions(time)
   uni.clock.value=time;uni.rainfall.value=weight*config.rain*(.96+.23*sin(time*.0062))
   uni.frequency.value=config.freq*(.35+.74*weight)
   uni.turn.value=config.freq*(.35*t+.74*sum)
   uni.skyFlash.value=lightning*(.74+.21*cos(time*.0347));uni.eventId.value=index
   quad.material=dew;renderer.setRenderTarget(film);renderer.render(quad,cam)
   quad.material=composite;renderer.setRenderTarget(null);renderer.render(quad,cam)
 }}
}
