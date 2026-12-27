// Two soloists. Limb lengths are fixed; feet key the floor and knees use
// two-link inverse kinematics. Angles in these phrases are local degrees.
const {sin,cos,PI,abs,max,min,sqrt,hypot,floor}=Math
const combos=[
 [[39,86,15,-90],[8,-63,-46,-95],[-20,-84,-76,-111],[33,-53,-54,-161],[53,115,21,-65],[1,-22,32,109],[-38,-91,55,-66],[-9,-87,25,-39]],
 [[18,-64,29,88],[40,-83,14,-48],[58,100,-19,-7],[12,-52,-51,-121],[-26,-86,-64,-109],[-68,-118,-21,-90],[-56,-148,25,-60],[31,-72,52,98]],
 [[-48,-100,13,-71],[-25,-67,44,93],[11,-16,33,-57],[32,98,-29,-89],[12,-48,-18,-11],[-13,-25,26,-71],[-75,-82,15,96],[-52,-147,17,-50]]
]
const buffers=[]
function figure(index,b,kick,bass,chapter){
  let canvas=buffers[index]
  if(!canvas){canvas=buffers[index]=document.createElement('canvas');canvas.width=304;canvas.height=336}
  const c=canvas.getContext('2d')
  c.clearRect(0,0,304,336);c.save();c.translate(152,315)
  c.lineJoin=c.lineCap='round'
  const glow=index?'#ff477e':'#24efff',hot=index?'#ffcee3':'#caffff',shade=index?'#47203c':'#163652',ink='#0a0b21'
  function shape(path,fill=ink,stroke=glow,width=1.8){
    const p=typeof path==='string'?new Path2D(path):path
    if(fill){c.fillStyle=fill;c.fill(p)}
    if(stroke){c.lineWidth=width;c.strokeStyle=stroke;c.stroke(p)}
  }
  const seam=(path,color=hot,n=1.55)=>shape(path,null,color,n)
  function local(x,y,a=0){c.save();c.translate(x,y);c.rotate(a)}
  function link(x,y,X,Y,r,R,bag=0){
    const l=hypot(X-x,Y-y)
    local(x,y,Math.atan2(y-Y,x-X)+PI/2)
    const f=new Path2D()
    f.moveTo(-r,0);f.quadraticCurveTo(-r-bag,.48*l,-R,l)
    f.quadraticCurveTo(0,l+R*1.2,R,l);f.quadraticCurveTo(r+bag,.45*l,r,0)
    f.quadraticCurveTo(0,-r*1.4,-r,0)
    shape(f,ink,glow,1.65)
    seam('M'+(.61*r)+' 3L'+(.59*R)+' '+(l-4),shade,3)
    c.restore()
  }
  const time=b*PI, sway=sin(time*.5), dip=(1+cos(time*2))*.5
  const x=15*sway+5*sin(time),y=-139+10*dip+4*kick+4*cos(time)
  const lean=.14*sin(time*.5+.6)+.07*sin(time)+.04*sin(.25*time)
  // Left and right step on alternating counts with a heel lift.
  for(const s of [-1,1]){
    const step=max(0,cos(time*.5+s*PI*.5))**2
    const px=x+s*11,py=y+s*3*sway
    const fx=s*(36+10*cos(time*.5+s*.8)-16*step),fy=-8-step*(18+9*sin(time*.25))
    const dx=fx-px,dy=fy-py,d=hypot(dx,dy), bend=s*sqrt(max(0,69**2-d*d/4))
    const kx=(px+fx)/2+bend*dy/d,ky=(py+fy)/2-bend*dx/d
    link(px,py,kx,ky,13,10,3)
    link(kx,ky,fx,fy,10,6.3,index?3:8)
    local(fx,fy,s*step*.46);c.scale(s,1)
    shape('M-7 -8H6L8 -2Q22 1 21 6L18 8H-7Z')
    seam('M-6 5H20M-4 -4L5 -4',hot,2)
    c.restore()
    local(kx,ky);seam('M-7 -3L5 -1M-4 1L7 3',index?shade:hot,1.6);c.restore()
  }
  local(x,y,lean)
  const phrase=combos[(chapter+index+floor((b%24)/8))%3]
  const t=b%8,frac=t-floor(t),q=frac*frac*(3-2*frac)
  const next=t<7?phrase[floor(t)+1]:combos[(chapter+index+floor((b%24)/8)+1)%3][0]
  const angles=phrase[floor(t)].map((a,i)=>PI/180*(a*(1-q)+next[i]*q))
  // High ponytail with delayed recoil.
  local(0,-100,-.38*lean)
  const wind=7*sin(time*.5-1.6)+4*sin(time)
  shape('M-7 -7C-10 -27 -32 -20 -34 -3Q-35 16 '+(-48+wind)+' 37Q'+(-19+wind)+' 27 -22 6Q-22 -10 -9 2Z',ink)
  seam('M-14 -10Q-27 -16 -28 5Q-29 14 '+(-39+wind)+' 29',shade,4)
  seam('M-16 -14L-11 -4',hot,3)
  c.restore()
  function arm(side){
    const i=side===1?2:0
    const a=angles[i],f=angles[i+1]
    const ex=20+32*cos(a),ey=-67+32*sin(a)
    const hx=ex+30*cos(f),hy=ey+30*sin(f)
    c.save();c.scale(side,1)
    link(19,-67,ex,ey,8.3,5,1)
    link(ex,ey,hx,hy,5.1,3.6)
    local(hx,hy,f)
    shape('M-4 -4L4 -4L10 -6L9 -3L17 -1L12 2L6 4L-4 3Z',ink,hot,1.2)
    seam('M-5 -4V4M-8 -4V4',glow,2.3)
    c.restore();c.restore()
  }
  arm(1)
  shape('M-19 -70Q-4 -74 -5 -85L6 -85Q5 -76 18 -72L24 -65L20 -49Q9 -34 16 -20L22 -9Q28 3 18 10L2 6L-17 11Q-27 7 -20 -9Q-10 -28 -15 -43L-24 -61Z')
  shape('M-22 -68L-10 -73Q3 -56 12 -73L22 -69L18 -44L-14 -42Z',shade)
  seam('M-13 -46L18 -48M-15 -17Q0 -12 18 -19',hot,2.7)
  seam('M-20 -10Q-5 -6 20 -13M-11 -7L-16 5M15 -9L18 4',glow)
  seam('M-2 -51L6 -62L4 -56H9L-1 -48L2 -54H-3Z',hot,1.4)
  if(index)seam('M-14 -33Q1 -27 14 -36',shade,4)
  else shape('M-22 -69L-12 -75L-7 -40L-19 -36L-26 -51Z',ink)
  arm(-1)
  local(0,-98,-.11*cos(time)-.46*lean)
  shape('M-10 11Q-16 5 -14 -7C-11 -23 13 -22 13 -7L14 -3L17 2L14 3Q14 14 8 15L0 13L-5 15Z')
  shape('M-12 4C-18 -13 -7 -22 7 -17L16 -8Q12 -4 2 -7Q-2 3 -12 4Z',shade)
  seam('M6 -1L12 -2M11 7L14 7',hot,1.45)
  const ear=new Path2D();ear.ellipse(-7,3,4.7,5.7,0,0,2*PI)
  shape(ear,glow,hot,1.55)
  seam('M-7 10L-6 16',hot,1.6)
  c.restore();c.restore();c.restore()
  return canvas
}
export function drawDancers(ctx,w,h,beat,kick,bass,opacity,chapter){
  const scale=min(h/855,w/1430)
  for(let i=0;i<2;i++){
    const sprite=figure(i,beat+i*.36,kick,bass,chapter)
    const light=i?'#ff286b':'#0ae6ff'
    ctx.save()
    ctx.translate(w*(i?.904:.096),h*.951)
    ctx.scale(i?-scale:scale,scale)
    ctx.globalAlpha=opacity*.78
    ctx.strokeStyle=light;ctx.lineWidth=1.9
    ctx.beginPath();ctx.ellipse(0,1,68+kick*10,5+bass*2,0,0,PI*2);ctx.stroke()
    ctx.globalAlpha=opacity
    ctx.shadowColor=light;ctx.shadowBlur=scale*(8+8*kick+4*bass)
    ctx.drawImage(sprite,-152,-315)
    ctx.restore()
  }
}
