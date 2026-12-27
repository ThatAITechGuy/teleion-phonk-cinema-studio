import * as T from 'three'
import {roadFilm} from './signal_road.js'
import {orbit} from './orbit.js'
import {archiveTram,archiveDome} from './archive.js'
import {drawDancers} from './dancers.js'
import {mark,lightning,lightningBolt} from './aura.js'
import {environment} from './world.js'
const titles=['THE LAST TRAM','SALT LINE','THE NIGHT COLLECTOR','RED SHIFT','RETURN SIGNAL']
const palette=[['#ffd498','#ff724b'],['#40e7fe','#ff7856'],['#8fffe7','#e8b257'],['#a4d6ff','#ef6ed1'],['#53f3ff','#ff407e']]
const {floor,min,max,sin,cos,PI}=Math
const clamp=x=>min(1,max(0,x))
const smooth=x=>clamp(x)**2*(3-2*clamp(x))
function titlesLayer(){
 const canvas=document.createElement('canvas');canvas.width=1280;canvas.height=720
 const c=canvas.getContext('2d')
 const map=new T.CanvasTexture(canvas);map.minFilter=T.LinearFilter;map.generateMipmaps=false
 const rain=[]
 for(let i=0;i<168;i++)rain.push([Math.abs(sin(i*171))%1,Math.abs(sin(i+42)*144)%1,.38+Math.abs(cos(i*34.5))*.56])
 return (chapter,t,f,fx)=>{
   const beat=t*2.4,[a,b]=palette[chapter]
   const k=clamp(f.kick_energy*fx),bass=clamp(f.bass_energy*fx),drop=beat>=96?beat-96:beat>=32?beat-32:90
   const intro=chapter===0?1-smooth((t-2.63)/1.23):0
   const end=chapter===4?smooth((t-55.4)/1.43):0
   const bookend=max(intro,end)
   const show=chapter===0?smooth((t-4)*2)*smooth((8-t)*1.6):smooth(t*2)*smooth((4-t)*1.6)
   c.clearRect(0,0,1280,720)
   if(chapter===4){
     const power=lightning(beat)*fx
     if(power>.05)lightningBolt(c,1280,720,beat,power)
     c.save();c.globalAlpha=.23;c.strokeStyle='#c0e5ff';c.lineWidth=.92;c.beginPath()
     for(const [a,b,q] of rain){
       const x=(a+t*q*.091)%1*1280,y=(b+t*1.39*q)%1*720
       c.moveTo(x,y);c.lineTo(x+6*q,y+q*22)
     }
     c.stroke();c.restore()
   }
   if(bookend){
     c.fillStyle='rgba(6,7,16,'+.54*bookend+')';c.fillRect(0,0,1280,720)
     c.save();c.globalAlpha=bookend;c.shadowColor='black';c.shadowBlur=15
     c.textAlign='center';c.letterSpacing='5px';c.fillStyle=a;c.font='bold 16px Menlo, monospace'
     c.fillText('NIGHT RELAY   /   02',640,295)
     c.font='italic 900 128px Helvetica Neue,Arial';c.letterSpacing='12px'
     c.fillStyle='#fff';c.fillText('SIGNAL',640,425)
     c.restore()
   }
   if(show){
     c.save();c.globalAlpha=show
     const bg=c.createLinearGradient(0,720,650,500)
     bg.addColorStop(0,'#070713d8');bg.addColorStop(1,'#07071300')
     c.fillStyle=bg;c.fillRect(0,440,700,280)
     c.translate(56+20*(1-show),644)
     c.fillStyle=a;c.font='bold 14px Menlo, monospace';c.letterSpacing='3px'
     c.fillText('0'+(chapter+1)+'    /    05',2,-49)
     c.fillStyle='white';c.font='italic 900 44px Helvetica Neue,Arial';c.letterSpacing='1px'
     c.fillText(titles[chapter],0,0);c.restore()
   }
   c.save()
   const s=.65+.53*bookend
   c.translate((1-bookend)*1168+640*bookend,71+120*bookend);c.scale(s,s);c.translate(-640,-83)
   mark(c,beat,drop,k,bass,f.cowbell_energy,a,b,0,0)
   c.restore()
   const dance=smooth(drop*1.2)*smooth((21-drop)*.54)
   if(dance>0&&(chapter===1||chapter===4))drawDancers(c,1280,720,beat,k,bass,dance,chapter)
   map.needsUpdate=true
   return map
 }
}
function post(renderer,w,h,frame){
 const layer=titlesLayer()

 const camera=new T.OrthographicCamera(-1,1,1,-1,0,2)
 const U={frame:{value:frame},art:{value:null},time:{value:0},pulse:{value:0},cut:{value:1},flash:{value:0},mode:{value:0}}
 const quad=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
  depthTest:false,depthWrite:false,uniforms:U,
  vertexShader:`varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}`,
  fragmentShader:`varying vec2 v;uniform sampler2D frame,art;uniform float time,pulse,cut,flash,mode;
  void main(){
    vec2 p=v-.5;
    float r=dot(p,p);
    vec2 a=.5+p*(.997-.012*pulse);
    vec3 color=texture2D(frame,a).rgb;
    vec2 shift=p*(.001+.003*pulse);
    color.r=texture2D(frame,a+shift).r;color.b=texture2D(frame,a-shift).b;
    color=pow(max(vec3(0.),color),vec3(.45455));
    vec3 glow=vec3(0.);
    for(int i=0;i<16;i++){
       float theta=2.4*float(i);
       vec2 off=vec2(.5625*cos(theta),sin(theta))*(.003+.0014*float(i));
       vec3 z=texture2D(frame,a+off).rgb;
       glow+=max(vec3(0.),z-.46);
    }
    color+=glow*(.052+.018*pulse);
    if(mode==4.||mode==1.){
       vec3 streak=vec3(0.);
       for(int j=0;j<6;j++)streak+=texture2D(frame,a-p*r*float(j)*.025).rgb;
       color=mix(color,pow(streak/6.,vec3(.45455)),smoothstep(.085,.42,r)*.58);
    }
    color=(color-.36)*1.075+.36;
    color*=1.04-.72*r;
    color+=vec3(.012,.01,.029)+flash*vec3(.21,.29,.38);
    float grain=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711,.005837))+time));
    vec4 paint=texture2D(art,v);
    color=mix(color+(grain-.5)*.022,paint.rgb,paint.a);
    gl_FragColor=vec4(color*cut,1.);
  }`
 }))
 return (n,t,f,fx)=>{
   renderer.setRenderTarget(null)
   U.art.value=layer(n,t,f,fx)
   U.time.value=t;U.mode.value=n;U.pulse.value=(.59*f.kick_energy+.41*f.drop_impact)*fx
   U.flash.value=n===4?lightning(t*2.4)*fx:0
   U.cut.value=smooth((60-t)/(n===4?1.68:.32))*(n===0?1:smooth(t/.24))
   renderer.render(quad,camera)
 }
}
export function signal(renderer,w,h){
 const target=new T.WebGLRenderTarget(w,h,{samples:4,colorSpace:T.SRGBColorSpace})
 const finish=post(renderer,w,h,target.texture),loaded=[]
 let env
 function road(night){return roadFilm(renderer,night,env??=environment(renderer))}
 const chapters=[r=>archiveTram(r,true),()=>road(false),r=>archiveDome(r,true),orbit,()=>road(true)]
 return (time,grid,{fx=1}={})=>{
    const n=min(4,floor(time/60)),t=min(59.99999,time-n*60)
    const f=grid.frames[min(8999,Math.round(time*30))]
    if(!loaded[n])loaded[n]=chapters[n](renderer)
    renderer.setRenderTarget(target)
    loaded[n](t,f)
    finish(n,t,f,fx)
 }
}
