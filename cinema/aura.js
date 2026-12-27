import * as T from 'three'
import {drawDancers} from './dancers.js'
import {chapterNames,colors} from './afterlight.js'

const {sin,cos,PI,exp,floor,min,max}=Math
const sat=x=>min(1,max(0,x))
const fade=x=>sat(x)**2*(3-2*sat(x))
const storms=[9.65,23.97,71.6,88.1,135.8,144.6,181.8,201.2,221.8,260.6,302.2,362.6,384.1,427.6,448,477.8,530.1,552,572.4,601,622.4]
export function lightning(beat){
  const d=beat-storms.findLast(b=>b<=beat)
  return d>=0&&d<1.65?.74*exp(-3.65*d)+.18*exp(-((d-.51)**2)*66):0
}
export function lightningBolt(c,w,h,beat,energy){
  let seed=Math.floor(100*storms.findLast(b=>b<=beat))
  const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
  const side=random()>.5?1:-1
  const X=w*(.5+side*(.23+random()*.21))
  const glow=c.createRadialGradient(X,0,1,X,0,.63*h)
  glow.addColorStop(0,'#cbdfffa0');glow.addColorStop(1,'#80bbff00')
  c.save();c.globalAlpha=min(1,energy*1.3);c.fillStyle=glow;c.fillRect(0,0,w,h)
  c.globalCompositeOperation='lighter'
  c.shadowColor='#7aaaff';c.shadowBlur=9
  function arc(x,y,length,dx,weight){
    c.beginPath();c.moveTo(x,y)
    const branches=[]
    for(let i=1;i<=length;i++){
      x+=(random()-.5)*w*.021+dx;y+=h*(.003+random()*.013)
      c.lineTo(x,y)
      if(weight>1&&random()<.16)branches.push([x,y])
    }
    c.lineWidth=weight;c.strokeStyle='#dce9ff';c.stroke()
    for(const [x,y] of branches) arc(x,y,4+floor(random()*9),w*(random()-.5)*.013,.63)
  }
  arc(X,-2,28+floor(random()*8),-side*1.65,1.81)
  c.restore()
}
// Interlocked N / R. The open arcs measure the beat while the inner mark
// holds its orientation. The long expanding ring is triggered by a drop.
const monogram=new Path2D('M-35 15 L-25 -15 L-17 -15 L-8 2 L-2 -15 L6 -15 L-4 15 L-12 15 L-21 -2 L-27 15 Z M10 -15 H29 Q38 -15 35 -6 Q33 2 24 4 L31 15 H20 L12 2 L10 2 L6 15 H-2 L5 -6 H13 L12 -3 H23 Q26 -3 27 -8 H8 Z')
export function mark(c,beat,d,kick,bass,bell,a,b,intro,end){
  c.save()
  const big=max(intro,end)
  const size=.86+big*.86+.063*bass+.089*kick+.04*sin(beat*PI*.5)
  c.translate(640,83+big*135+3*cos(beat*.55))
  c.scale(size,size)
  const halo=c.createRadialGradient(0,0,1,0,0,84+25*bass)
  halo.addColorStop(0,a+'50');halo.addColorStop(.57,b+'22');halo.addColorStop(1,b+'00')
  c.fillStyle=halo;c.fillRect(-115,-115,230,230)
  const g=c.createLinearGradient(-32,-18,26,20)
  g.addColorStop(0,a);g.addColorStop(.47,'#ffffff');g.addColorStop(1,b)
  c.lineCap='round'
  for(let i=0;i<64;i++){
    const u=i*PI/32, amp=3+kick*4+bell*4+5*bass
    const r=47+amp*(.56+.44*sin(u*8+beat*1.57))
    c.globalAlpha=.58+.31*sin(i*.28+beat);c.lineWidth=1.22
    c.strokeStyle=i<32?b:a
    c.beginPath();c.moveTo(cos(u)*46,sin(u)*46);c.lineTo(cos(u)*r,sin(u)*r);c.stroke()
  }
  c.globalAlpha=1
  for(let i=0;i<2;i++){
    const angle=beat*.36+i*PI
    c.strokeStyle=i?b:a;c.lineWidth=1.43+kick
    c.beginPath();c.arc(0,0,41,angle,angle+1.37+bell);c.stroke()
  }
  c.shadowBlur=11+9*kick;c.shadowColor=a;c.fillStyle=g;c.fill(monogram)
  c.shadowBlur=0;c.lineWidth=.62;c.strokeStyle='#ffffff';c.stroke(monogram)
  if(d>=0&&d<3){
    c.globalAlpha=(1-d/3)**2*.83;c.strokeStyle=a;c.lineWidth=2.5
    c.beginPath();c.arc(0,0,57+57*d,0,PI*2);c.stroke()
  }
  c.restore()
}
function lettering(c,chapter,local,end,accent){
  const alpha=fade((local-.32)*2.3)*fade((9-local)/2.1)
  if(!alpha&&!end)return
  c.save()
  c.globalAlpha=max(end,alpha)
  c.shadowColor='#000';c.shadowBlur=9
  const middle=chapter===0||end>0
  const x=middle?640:60+18*(1-alpha),y=middle?394:114
  c.textAlign=middle?'center':'left'
  c.font='bold 13px Menlo, monospace';c.letterSpacing='4px';c.fillStyle=accent
  c.fillText(middle?'N I G H T   R E L A Y':'0'+(chapter+1)+'   /   06',x,y-48)
  c.fillStyle='#fff';c.font=middle?'italic 900 74px Helvetica Neue, Arial':'italic 900 39px Helvetica Neue, Arial'
  c.letterSpacing=middle?'7px':'2px'
  c.fillText(end?'AFTERLIGHT':chapterNames[chapter],x,y+14)
  c.restore()
}
export function overlay(width,height){
  const canvas=document.createElement('canvas')
  const w=canvas.width=1280,h=canvas.height=Math.round(w*height/width)
  const c=canvas.getContext('2d')
  const tex=new T.CanvasTexture(canvas)
  tex.generateMipmaps=false;tex.minFilter=T.LinearFilter
  const random=i=>Math.abs(Math.sin(i*7.831+4.33)*8363.42)%1
  return (t,beat,f,ch,storm,flash,fx)=>{
    c.clearRect(0,0,w,h)
    const l=beat%120, [a,b]=colors[ch],kick=sat(f.kick_energy*fx),bass=sat(f.bass_energy*fx)
    const drop=l>=88?l-88:l>=24?l-24:100
    const intro=ch===0?fade((11-l)/2):0, end=ch===5?fade((l-113)/2):0
    if(storm){
      if(flash>.045)lightningBolt(c,w,h,beat,flash)
      c.save()
      c.lineWidth=.83;c.strokeStyle='#ccedff';c.globalAlpha=.12+.057*bass
      c.beginPath()
      for(let i=0;i<146;i++){
        const z=random(i),x=(random(i+152)*w+t*109*(.35+z))%w
        const y=(random(i+304)*h+t*h*(.53+z))%h
        c.moveTo(x,y);c.lineTo(x+1.9+z*3,y+7+z*19)
      }
      c.stroke();c.restore()
    }
    // Low spectral haze moves at a different rate from rain and wheel spray.
    for(let side=0;side<2;side++){
      c.save()
      const x=side?w:0,y=h*(.96+.03*sin(t*1.6+side))
      const mist=c.createRadialGradient(x,y,0,x,y,h*.56)
      mist.addColorStop(0,(side?b:a)+'96');mist.addColorStop(1,(side?b:a)+'00')
      c.fillStyle=mist;c.globalCompositeOperation='screen'
      c.globalAlpha=.15+.36*bass+.12*kick
      c.fillRect(0,h*.36,w,h*.64)
      c.restore()
    }
    if(intro||end){
      c.fillStyle='rgba(5,7,16,'+(.48*intro+.59*end)+')'
      c.fillRect(0,0,w,h)
    }
    // Enter on the drops and leave negative space in the quieter passages.
    const duration=ch===3?14:ch===5?16:26
    const energy=fade(drop*1.35)*fade((duration-drop)*.6)
    if(energy>0)drawDancers(c,w,h,beat,kick,bass,energy,ch)
    c.save()
    if(h>800)c.translate(0,80)
    mark(c,beat,drop,kick,bass,f.cowbell_energy,a,b,intro,end)
    lettering(c,ch,l,end,a)
    c.restore()
    tex.needsUpdate=true
    return tex
  }
}
