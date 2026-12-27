import * as T from 'three'
const rgb=(r,g,b)=>new T.Color(r,g,b)
const pi=Math.PI
// The light tent is captured in linear HDR. Long emitters trace the contours
// of the paint even when their source is just outside the camera frustum.
export function environment(renderer){
  const w=1024,h=512, data=new Float32Array(w*h*4)
  for(let y=0;y<h;y++) for(let x=0;x<w;x++){
    const u=x/w,v=y/h-.5
    const c=rgb(.006,.009,.017)
    function band(y,thick,f,r,g,b){
      const a=Math.exp(-Math.pow((v-y)/thick,2))*f
      c.r+=a*r; c.g+=a*g; c.b+=a*b
    }
    const pulse=(n,p=0)=>Math.pow(.5+.5*Math.cos(2*pi*n*u+p),5)
    band(.19,.22,.6,.14,.24,.48)
    band(.06,.07,.18+pulse(7),.28,.48,.8)
    band(.02,.009,pulse(12),4,6,9)
    band(.29,.045,pulse(4),7,9,12)
    band(.11,.014,pulse(6,2),12,3,1)
    band(.24,.025,pulse(3,3),.5,2,6)
    band(-.023,.012,pulse(5),5,.08,.02)
    band(-.28,.12,.3,.05,.07,.13)
    data.set([c.r,c.g,c.b,1],(y*w+x)*4)
  }
  const tex=new T.DataTexture(data,w,h,T.RGBAFormat,T.FloatType)
  tex.mapping=T.EquirectangularReflectionMapping;tex.needsUpdate=true
  const pm=new T.PMREMGenerator(renderer), map=pm.fromEquirectangular(tex)
  tex.dispose();pm.dispose()
  return map.texture
}

function facade(seed) {
  let rand=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
  const canvas=document.createElement('canvas')
  canvas.width=512;canvas.height=1024
  const c=canvas.getContext('2d')
  c.fillStyle='#070b17';c.fillRect(0,0,512,1024)
  for(let y=0;y<1024;y+=16){
    const density=rand()>.2?rand()*.6:0
    let color=rand()
    for(let x=0;x<512;x+=10){
      const on=rand()<density
      const a=rand()
      c.fillStyle=on?(a>.9?'#ffd29c':color>.45?'#98dbff':'#d2ebff'):'#182e46'
      c.globalAlpha=on?.2+rand()*.75:.27
      c.fillRect(x+1,y+1,8,10)
      if(on){
        c.globalAlpha=.46;c.fillStyle='#040817'
        c.fillRect(x+1,y+rand()*6,8,rand()*4)
        c.fillRect(x+4,y,1,12)
      }
    }
  }
  const t=new T.CanvasTexture(canvas)
  t.colorSpace=T.SRGBColorSpace;t.anisotropy=4
  return t
}

function sign(top,sub,num){
  const canvas=document.createElement('canvas')
  canvas.width=1024;canvas.height=320
  const g=canvas.getContext('2d')
  g.fillStyle='#024134';g.fillRect(0,0,1024,320)
  g.strokeStyle=g.fillStyle='#e6fff2';g.lineWidth=6;g.strokeRect(8,8,1008,304)
  g.font='700 108px sans-serif';g.fillText(top,180,145)
  g.font='bold 57px sans-serif';g.fillText(sub,184,240)
  g.beginPath();g.arc(885,130,78,0,2*pi);g.stroke()
  g.textAlign='center';g.font='bold 83px sans-serif';g.fillText(num,885,159)
  g.font='bold 143px sans-serif';g.fillText('↑',92,214)
  const t=new T.CanvasTexture(canvas);t.colorSpace=T.SRGBColorSpace;t.anisotropy=8
  return t
}

export function highway(scene){
  const groups=[], boxGeometry=new T.BoxGeometry()
  const structures=new T.MeshStandardMaterial({roughness:.56,metalness:.35})
  const lights=new T.MeshBasicMaterial()
  function module(kind,length,build){
    const parent=new T.Group(), queue=new Map()
    scene.add(parent)
    function box(x,y,z,w,h,d,color,mat=structures,ang=0,rz=0){
      if(!queue.has(mat)) queue.set(mat,[])
      const m=new T.Matrix4().makeRotationFromEuler(new T.Euler(ang,0,rz))
      m.scale(new T.Vector3(w,h,d)).setPosition(x,y,z)
      queue.get(mat).push([m,new T.Color(color)])
    }
    function lit(...args){box(...args.slice(0,7),lights,...args.slice(7))}
    build(box,lit,parent)
    for(const [mat,batch] of queue){
      const mesh=new T.InstancedMesh(boxGeometry,mat,batch.length)
      batch.forEach(([m,c],i)=>{mesh.setMatrixAt(i,m);mesh.setColorAt(i,c)})
      parent.add(mesh)
    }
    if(kind==='skyline'){
      const strip=new T.Group()
      strip.add(...parent.children.slice())
      const a=strip.clone(),b=strip.clone()
      a.position.z=-length;b.position.z=length
      parent.add(strip,a,b)
    }
    groups.push({parent,kind,length})
  }
  let seed=171
  const random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296)
  const hot=rgb(5,.22,.025), cold=rgb(1.25,4.3,6), tungsten=rgb(7,3.4,1.25)
  const graphite=0x303743,cement=0x464956
  const skins=Array.from({length:5},(_,i)=>new T.MeshBasicMaterial({map:facade(83+i)}))
  module('skyline',240,(box,lit)=>{
    for(const s of [-1,1]) for(let row=0;row<5;row++){
      for(let z=-120;z<120;z+=18+random()*12){
        let x=s*(23+row*27+random()*12),h=8+random()**2*(30+row*19),w=12+random()*16,d=12+random()*12
        const face=skins[Math.floor(random()*5)]
        box(x,h/2-5,z,w,h+10,d,rgb(.35,.54,.84).multiplyScalar(.25+random()*1.8),face)
        box(x,h+.6,z,w*.74,1.2,d*.76,graphite)
        if(random()<.65){
          box(x,h+2.7,z,.14,5,.14,graphite)
          lit(x,h+5.3,z,.29,.32,.29,hot)
        }
        if(random()<.45){
          const hue=[rgb(.2,1,2),rgb(3,.1,.015),rgb(1,.08,1),rgb(3,1.4,.46)][Math.floor(random()*4)]
          lit(x,h-.24,z,w+.18,.15,d+.18,hue)
          lit(x-s*(w*.5+.08),h*.64,z+d*.46,.18,h*.72,.25,hue)
        }
      }
    }
  })
  module('all',12,(b,l)=>{
    for(const s of [-1,1]){
      b(s*6.65,.37,0,.46,.74,390,cement)
      b(s*6.61,.76,0,.52,.07,390,0x292c35)
      b(s*6.56,.94,0,.15,.09,390,cement)
      b(s*6.56,1.14,0,.15,.08,390,cement)
      b(s*6.38,.16,0,.08,.05,390,graphite)
      for(let z=-180;z<=180;z+=3){
        b(s*6.56,.95,z,.14,.5,.11,graphite)
        b(s*6.409,.36,z,.026,.74,.034,graphite)
        if(z%6===0)l(s*6.38,.61,z,.08,.097,.24,s<0?hot:cold)
      }
    }
  })
  module('outside',24,(b,l)=>{
    for(let z=-168;z<=168;z+=24)for(const s of [-1,1]){
      let k=z+(s==1?12:0)
      b(s*6.58,3.35,k,.115,6.7,.115,cement)
      b(s*5.55,6.88,k,2.25,.116,.13,cement,0,-s*.18)
      b(s*4.32,7.02,k,1.26,.17,.49,graphite)
      l(s*4.32,6.93,k,1.23,.059,.46,s==1?tungsten:cold)
    }
  })
  module('harbor',96,(b,l,parent)=>{
    const boards=[sign('湾岸線','Bayshore','B'),sign('中央環状','Central Loop','C2')]
    for(let z=-240;z<=144;z+=96){
      for(const s of [-1,1]){
        b(s*6.93,3.4,z,.26,6.8,.25,cement)
        b(0,s*.3+6.28,z,14.1,.18,.3,graphite)
        b(0,6.23,z,13.7,.84,.13,graphite)
        for(const face of [-1,1]){
          const panel=new T.Mesh(new T.PlaneGeometry(5.25,1.64),new T.MeshBasicMaterial({map:boards[s>0?1:0],color:rgb(1.4,1.75,1.5)}))
          panel.position.set(s*2.8,6.3,z+face*.24)
          panel.rotation.y=face<0?pi:0
          parent.add(panel)
        }
        l(s*2.8,5.43,z,2.8,.04,.67,rgb(.4,1,.84))
      }
    }
  })
  module('bridge',96,(b,l)=>{
    for(let z=-288;z<192;z+=96)for(const s of [-1,1]){
      b(s*7.35,15,z,1.45,34,2.4,cement)
      l(s*6.6,16,z,.1,32,.28,rgb(.042,.27,.58))
      b(0,30,z,15,1.7,2.3,cement)
      b(0,9.6,z,15,.9,2,graphite)
      l(0,9.06,z,13.5,.18,2,tungsten)
      l(s*7.35,32.2,z,.34,.44,.34,hot)
      for(let i=1;i<=13;i++)for(const dir of [-1,1]){
        const h=10+i*1.33,d=dir*(3+i*3.45)
        l(s*7.1,h/2+1,z+d/2,.085,Math.hypot(h,d),.085,rgb(.28,.71,1.15),Math.atan2(d,h))
        l(s*7,1.45,z+d,.16,.23,.24,tungsten)
      }
    }
  })
  module('tunnel',48,(b,l)=>{
    b(0,6.78,0,18,.5,420,0x222533)
    for(const s of [-1,1]){
      b(s*7.38,3,0,.57,7,420,cement)
      b(s*7.01,3.26,0,.04,.45,420,0x87472c)
      for(let i=0;i<13;i++) b(s*7.06,.6+i*.43,0,.08,.024,420,0x222632)
      for(let k=0;k<5;k++)b(s*(.5+k*1.2),6.47,0,.14,.42,420,graphite)
      b(s*6.54,5.98,0,1.8,.18,420,graphite,0,s*.82)
      l(s*6.45,1.34,0,.055,.032,420,s>0?rgb(1.9,.18,.02):rgb(.04,.7,1))
      for(let z=-192;z<=144;z+=4){
        b(s*7.025,3,z,.065,6,.037,0x252736)
        b(0,6.33,z,14,.13,.18,graphite)
        b(s*4.25,6.05,z,.65,.52,.1,graphite)
        if(z%12===0){
          l(s*4.25,5.88,z,.41,.08,7.85,tungsten)
          l(s*6.89,4.58,z,.19,.19,6.7,cold)
          b(s*6.9,3.2,z,.32,6.4,.65,graphite)
          l(s*6.7,3.32,z,.063,4.4,.11,hot)
          if(z%48===0){
            b(s*6.67,2.17,z,.35,2.4,2.25,0x8a260d)
            l(s*6.47,3.5,z,.08,.29,1.3,rgb(.05,3,1))
          }
        }
      }
    }
  })
  return (distance,look)=>{
    for(const {parent,kind,length} of groups){
      parent.visible=kind==='all'||kind===look||((look==='harbor'||look==='bridge')&&(kind==='outside'||kind==='skyline'))
      parent.position.z=kind==='skyline'?(distance+length/2)%length-length/2:distance%length
    }
  }
}
