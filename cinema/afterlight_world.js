// Afterlight / industrial expressway, light gallery and offshore wind farm.
// All distances in metres, road direction -Z. No external geometry or textures.
import * as T from 'three'
const {cos,sin,PI,hypot}=Math
const rgb=(r,g,b)=>new T.Color(r,g,b)
const cube=new T.BoxGeometry(),round=new T.CylinderGeometry(.5,.5,1,16)
const metal=new T.MeshStandardMaterial({metalness:.61,roughness:.46})
const flat=new T.MeshBasicMaterial()
const ivory=rgb(2.8,3.4,3.9),butane=rgb(.29,1.74,3.6),amber=rgb(5.4,1.48,.15)
const red=rgb(7,.058,.009), black=0x171a24, slate=0x364355, rusty=0x8f422c

// Build once. A truss, lamp or pipe adds a matrix rather than a draw call.
function assembly(parent,build){
  const batch=new Map()
  const add=(shape,material,x,y,z,w,h,d,color,rx=0,ry=0,rz=0)=>{
    const m=new T.Matrix4().makeRotationFromEuler(new T.Euler(rx,ry,rz))
    m.scale(new T.Vector3(w,h,d));m.setPosition(x,y,z)
    if(!batch.has(shape)) batch.set(shape,new Map())
    const sel=batch.get(shape)
    if(!sel.has(material))sel.set(material,[])
    sel.get(material).push([m,new T.Color(color)])
  }
  const box=(...a)=>add(cube,metal,...a)
  const lamp=(...a)=>add(cube,flat,...a)
  const pipe=(...a)=>add(round,metal,...a)
  const tube=(...a)=>add(round,flat,...a)
  build(box,lamp,pipe,tube)
  for(const [shape,table] of batch) for(const [mat,arr] of table){
    const mesh=new T.InstancedMesh(shape,mat,arr.length)
    arr.forEach(([m,c],i)=>{mesh.setMatrixAt(i,m);mesh.setColorAt(i,c)})
    parent.add(mesh)
  }
}

function refinery(root){
  const vents=[]
  assembly(root,(b,l,p,g)=>{
    for(const side of [-1,1]){
      // Pipe rack, running rails, alternating amber road lights.
      for(const [x,y,r,paint] of [[8.5,1.6,.67,slate],[8.5,2.3,.49,rusty],[8.5,2.86,.33,slate],[10,1,1.34,black]]){
        p(x*side,y,0,r,582,r,paint,PI/2)
      }
      for(let i=-36;i<=36;i++){
        const z=8*i
        b(8.5*side,1.47,z,1.26,.17,.13,black)
        b(8.01*side,1.33,z,.17,3.8,.17,slate)
        if(i%2===0){
          p(side*7.1,3.94,z,.126,8,.126,slate)
          b(side*6.3,7.87,z,2,.08,.16,slate)
          l(side*5.37,7.81,z,.56,.10,.36,amber)
          l(side*7.09,3.3,z,.14,1.47,.14,amber)
        }
      }
      for(let i=-11;i<=11;i++){
        const z=i*24+6*side,k=((i+25+(side+1))%4)
        // Process towers beyond the rack.
        const x=side*(24+6*sin(k*PI/2+side)),h=[29,19,43,16][k]
        p(x,h/2-5,z,3.25,h+10,3.25,0x52515b)
        p(x,h-1.7,z,3.31,2.42,3.31,rusty)
        p(x,h+.26,z,3.53,.42,3.53,black)
        g(x,h-.15,z,3.47,.154,3.47,red)
        g(x,h+.96,z,.46,.29,.46,red)
        if(k===0||k===2)vents.push([x,h,z])
        for(let j=3;j<h-2;j+=4.7){
          p(x,j,z,4.38,.24,4.38,black)
          p(x,j+1,z,4.1,.08,4.1,rusty)
          g(x,j-.13,z,4.18,.078,4.18,amber)
          b(x-2*side,j+2,z,.09,4.97,.08,0x7c6f60)
          l(x-1.9*side,j+.7,z,.12,.29,.13,ivory)
        }
        for(let j=0;j<5;j++){
          const xx=x+side*(12+j*7),yy=11+7*cos(k*PI/2+j)+j*3
          b(xx,yy/2-3,z,6.9,yy+6,17,0x232e40)
          l(xx,yy+.31,z,.44,.31,.23,red)
          for(let k=1;k<6;k++){
            l(xx-side*3.49,yy*k/6,z,.13,.3,6+5*cos(j*k),j%2?amber:butane)
          }
        }
        // Horizontal drums, weld seams and pressure bands.
        if(k%2===0){
          p(side*14,1.2,z,8.2,13.2,8.2,0x64616a)
          p(side*14,7.88,z,8.45,.32,8.45,slate)
          p(side*14,6.73,z,8.26,.81,8.26,rusty)
          for(let r=1;r<=8;r+=1.15)p(side*14,r,z,8.31,.062,8.31,black)
          for(let r=-2;r<=2;r++)l(side*(14-4*cos(r)),8.15,z+4*sin(r),.25,.15,.18,amber)
        }
        if(k!==3)continue
        // Cross-road gantries with a row of hanging work lights.
        for(const off of [-1.24,1.24]){
          b(0,8.32,z+off,25,.26,.35,rusty)
          b(0,10.25,z+off,25,.26,.35,rusty)
          for(let a=-5;a<=5;a++)b(a*2.2,9.31,z+off,.21,2.9,.24,rusty,0,0,(a%2?1:-1)*.84)
        }
        for(const d of [-1,1]){
          b(7.5*d,4.88,z,.45,11,2.81,black)
          b(7.21*d,5.05,z,.205,10.2,.23,rusty)
          l(7.07*d,5.25,z,.083,1.5,.64,red)
          l(d*3.53,8.03,z,3.21,.15,1.13,amber)
          l(d*7.28,10.86,z,.32,.28,.31,red)
        }
        p(0,9.29,z,1.65,30,1.65,0x30313c,0,0,PI/2)
      }
    }
  })
  // Distinct plumes above the two taller distillation columns.
  const clouds=new T.InstancedMesh(new T.PlaneGeometry(),new T.ShaderMaterial({
    transparent:true,depthWrite:false,uniforms:{time:{value:0}},
    vertexShader:`
      varying vec2 coord;varying float alpha; uniform float time;
      void main(){
        float seed=instanceMatrix[0].x;
        float phase=fract(seed+time*.125);
        vec3 w=(modelMatrix*vec4(instanceMatrix[3].xyz,1.)).xyz;
        w.x+=phase*phase*14.+sin(17.*seed+phase*9.)*phase*2.;
        w.y+=phase*20.;
        vec4 v=viewMatrix*vec4(w,1.);
        v.xy+=position.xy*(3.+phase*24.);
        alpha=(1.-phase)*smoothstep(0.,.115,phase)*exp(-.00018*v.z*v.z);
        coord=uv*2.-1.;gl_Position=projectionMatrix*v;
      }`,
    fragmentShader:`
      varying vec2 coord;varying float alpha;
      void main(){gl_FragColor=vec4(.27,.20,.18,.57*alpha*pow(max(0.,1.-dot(coord,coord)),2.));}`
  }),vents.length*7)
  vents.forEach(([x,y,z],i)=>{for(let j=0;j<7;j++)clouds.setMatrixAt(7*i+j,new T.Matrix4().makeScale(j/7+(z+768)%96*.077,1,1).setPosition(x,y,z))})
  clouds.frustumCulled=false;root.add(clouds)
  return (distance,t)=>{root.position.z=distance%96;clouds.material.uniforms.time.value=t}
}

function arcade(root){
  assembly(root,(b,l,p)=>{
    // Staggered ceramic wall fins and dark expansion joints.
    b(0,9.78,0,17,.4,460,black)
    for(const s of [-1,1]){
      b(s*8.04,4.8,0,.42,10,460,0x273049)
      for(let i=0;i<9;i++)b(s*7.79,1+i*.84,0,.11,.052,460,black)
      for(let i=0;i<4;i++)p(s*(1+i*1.6),9.34,0,.28,460,.28,slate,PI/2)
      b(s*7.54,1.14,0,.42,1.4,460,0x293344)
      l(s*7.28,1.79,0,.08,.042,460,rgb(.43,.92,1.3))
    }
    function arch(z,width,depth,color,light=false,offset=0){
      const draw=light?l:b
      const x=7.13+offset,h=8.92+offset,w=4.41
      draw(0,h,z,w*2+.12,width,depth,color)
      for(const side of [-1,1]){
        draw(side*x,3.12,z,width,6.24,depth,color)
        draw(side*(w+x)/2,(h+6.2)/2,z,width,hypot(h-6.2,x-w)+.094,depth,color,0,0,side*PI/4)
      }
    }
    for(let i=-34;i<=34;i++){
      const z=i*6
      arch(z,.65,.61,0x101826)
      arch(z,.21,.18,slate,false,-.25)
      for(const d of [-1,1]) arch(z+.32*d,.13,.059,i%4===0?rgb(5.2,.53,.125):ivory,true,-.15)
      if(i%2===0)arch(z+3,.07,.12,butane,true,.42)
      for(const s of [-1,1]){
        b(s*7.72,4.4,z+3,.14,8.95,.21,slate)
        b(s*7.65,4.8,z+1.5,.15,2.1,1.63,black)
        for(let j=-2;j<=2;j++)b(s*7.53,4.8+j*.30,z+1.5,.21,.12,1.55,slate)
        l(s*7.56,2.26,z+3,.2,.123,1.98,i%4?butane:amber)
      }
    }
  })
  return distance=>{root.position.z=distance%24}
}

function coast(root){
  // The mountains and cloud bank subtend only a few degrees along the route.
  // Project them on the sky so that they show no near-field translation.
  const sky=new T.Mesh(new T.SphereGeometry(300,40,24),new T.ShaderMaterial({
    side:T.BackSide,depthWrite:false,uniforms:{travel:{value:0}},
    vertexShader:`varying vec3 ray;void main(){
      ray=position;gl_Position=projectionMatrix*vec4(mat3(viewMatrix)*position,1.);
    }`,
    fragmentShader:`
      varying vec3 ray;uniform float travel;
      float hash(vec2 p){vec3 q=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));q+=dot(q,q.yzx+33.33);return fract((q.x+q.y)*q.z);}
      float n(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);
        return mix(mix(hash(i),hash(i+vec2(1,0)),f.x),mix(hash(i+vec2(0,1)),hash(i+1.),f.x),f.y);}
      float fb(vec2 p){return .56*n(p)+.25*n(p*2.3)+.13*n(p*5.1)+.06*n(p*11.5);}
      void main(){
        vec3 v=normalize(ray);
        vec3 sun=normalize(vec3(.2,.102,-1.));
        float y=max(0.,v.y);
        float d=length(v-sun);
        float glare=exp(-3.6*d);
        vec3 low=mix(vec3(.54,.22,.19),vec3(1.,.47,.15),glare);
        vec3 c=mix(low,vec3(.15,.066,.17),smoothstep(.0,.23,y));
        c=mix(c,vec3(.021,.064,.145),smoothstep(.18,.49,y));
        vec2 p=v.xz/(.12+y)*vec2(1.8,3.7)+vec2(0.,.000075*travel);
        float cloud=smoothstep(.41,.79,fb(p))*smoothstep(.016,.13,y);
        c=mix(c,mix(vec3(.58,.21,.105),vec3(.118,.105,.17),smoothstep(.08,.34,y)),cloud*.73);
        c+=vec3(1.25,.436,.105)*exp(-10.*d);
        c+=vec3(3.4,2.15,.78)*(1.-smoothstep(.0375,.039,d));
        for(int i=0;i<3;i++){
          float k=float(i);
          float ridge=(fb(v.xz*(5.+k*4.)+k*16.)-.25)*(.23-k*.053);
          ridge*=.63+.52*abs(v.x);
          c=mix(c,mix(vec3(.26,.115,.126),vec3(.045,.029,.063),k*.5),1.-smoothstep(ridge-.001,ridge+.001,v.y));
        }
        if(v.y<0.){
          vec2 water=v.xz/max(.002,-v.y)*vec2(6.,25.)-vec2(0.,travel);
          float chop=n(water)*.69+n(water*2.13)*.31;
          float line=length(normalize(v.xz)-normalize(sun.xz));
          float shine=exp(-line*12.)*smoothstep(.44,.81,chop);
          c=mix(vec3(.036,.059,.097),low*.49,exp(9.*v.y)*(.31+.6*chop));
          c+=vec3(2.,.64,.13)*shine;
        }
        gl_FragColor=vec4(c,1.);
      }`}))
  sky.renderOrder=-10;root.add(sky)
  const towers=new T.Group();root.add(towers)
  const rotors=[]
  assembly(towers,(b,l,p,g)=>{
    for(const side of [-1,1]){
      for(let j=-6;j<=6;j++){
        const z=j*72+side*18,x=side*(75+13*cos(j*PI/2)),h=31+5*sin(j*PI/2)
        const body=0xbac2d3
        p(x,(h-10)/2,z,1.47,h+10,1.47,body)
        p(x,-2.9,z,3.62,7,3.62,slate)
        b(x,h,z,2.13,2.4,5.24,body)
        g(x,h+1.43,z,.37,.44,.37,red)
        const rotor=new T.Group()
        rotor.position.set(x,h,z+2.8)
        towers.add(rotor);rotors.push(rotor)
        assembly(rotor,(b,l,p)=>{
          p(0,0,.3,2.36,2.6,2.36,body,PI/2)
          for(let k=0;k<3;k++){
            const a=k*2*PI/3
            for(let q=0;q<5;q++){
              const r=q*3.82+2.29
              b(sin(a)*r,cos(a)*r,0,1.38-.226*q,3.89,.31,body,0,0,-a)
            }
          }
        })
      }
    }
  })
  const delineators=new T.Group();root.add(delineators)
  assembly(delineators,(b,l)=>{
    for(let i=-15;i<=15;i++)for(const s of [-1,1]){
      b(s*6.82,1.48,i*18,.102,1.57,.11,black)
      l(s*6.82,2.3,i*18,.13,.15,.14,amber)
    }
  })
  return (distance,t)=>{
    sky.material.uniforms.travel.value=distance
    towers.position.z=(distance+144)%288-144
    delineators.position.z=distance%18
    rotors.forEach((obj,i)=>{obj.rotation.z=t*.71+(i%4)*.73})
  }
}

export function extendedWorld(scene){
  const modes={refinery,arcade,coast},live={}
  return (distance,place,t,beat,pulse=0)=>{
    // Physical light strips brighten with the measured drum and sub envelopes.
    flat.color.setRGB(.76+.71*pulse,.71+.65*pulse,.8+.8*pulse)
    if(modes[place]&&!live[place]){
      const group=new T.Group();group.name=place;scene.add(group)
      live[place]={group,update:modes[place](group)}
    }
    for(const [name,{group,update}] of Object.entries(live)){
      group.visible=place===name
      if(group.visible)update(distance,t,beat)
    }
  }
}
