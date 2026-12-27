import * as T from 'three'
const target=(w,h,depthBuffer=false,samples=0)=>new T.WebGLRenderTarget(Math.ceil(w),Math.ceil(h),{type:T.HalfFloatType,depthBuffer,samples})
const u=value=>({value})
export function pavement(scene,w,h){
  const mirror=target(w*.68,h*.68,true)
  const cam=new T.PerspectiveCamera()
  const uniforms={
    other:u(new T.Vector2()),roadView:u(mirror.texture),size:u(new T.Vector2(w,h)),progress:u(0),car:u(new T.Vector2()),
    haze:u(new T.Color()),angle:u(0),brake:u(0),tunnel:u(0)
  }
  const ground=new T.Mesh(new T.PlaneGeometry(16,320),new T.ShaderMaterial({
    uniforms,vertexShader:`
    varying vec3 pos;
    void main(){pos=(modelMatrix*vec4(position,1.)).xyz;gl_Position=projectionMatrix*viewMatrix*vec4(pos,1.);}
    `,fragmentShader:`
    varying vec3 pos;
    uniform vec2 size,car,other;
    uniform vec3 haze;
    uniform sampler2D roadView;
    uniform float progress,angle,brake,tunnel;
    float hash(vec2 p){
      vec3 p3=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
      p3+=dot(p3,p3.yzx+33.33);return fract((p3.x+p3.y)*p3.z);
    }
    float noise(vec2 p){
      vec2 i=floor(p),a=fract(p);a=a*a*(3.-2.*a);
      return mix(mix(hash(i),hash(i+vec2(1,0)),a.x),mix(hash(i+vec2(0,1)),hash(i+1.),a.x),a.y);
    }
    float sq(float f){return f*f;}
    float pool(vec2 p,vec2 r){p/=r;return exp(-dot(p,p));}
    void main(){
      vec2 p=pos.xz-vec2(0.,progress);
      vec3 V=normalize(cameraPosition-pos);
      float dist=length(cameraPosition-pos);
      float coarse=noise(p*vec2(1.9,.53));
      float m=noise(p*vec2(8.,3.));
      float n=noise(p*vec2(140.,25.));
      float grain=hash(floor(p*vec2(310.,128.)));
      float puddle=smoothstep(.34,.78,.7*coarse+.25*m+.15*n);
      float rough=mix(.21,.024,puddle);
      vec2 uv=gl_FragCoord.xy/size;
      uv.y=1.-uv.y;
      float dy=(n-.5)*.28+(grain-.5)*.22+(m-.5)*.13;
      uv+=rough*vec2((m-.5)*.034+(grain-.5)*.057,dy)*min(1.,9./dist);
      vec3 reflection=vec3(0.);
      for(int i=-3;i<=3;i++){
        vec2 sampleUV=uv+vec2(0.,float(i)*rough*.049);
        reflection+=texture2D(roadView,clamp(sampleUV,.002,.998)).rgb/7.;
      }
      float facing=pow(1.-max(V.y,0.),4.);
      float x=abs(p.x);
      float dash=(1.-smoothstep(.061,.079,abs(x-1.88)))*(1.-smoothstep(3.,3.03,mod(p.y+2.,9.)));
      float side=1.-smoothstep(.062,.086,abs(x-5.67));
      float joint=smoothstep(.018,.034,abs(mod(p.y,24.)-12.));
      float poolLight=sq(sq(cos(p.y*3.14159/12.)))*(.25+tunnel*.9);
      float speck=(.37+.48*n+.32*grain+.23*m);
      vec3 asphalt=vec3(.018,.027,.042)*speck*(.55+poolLight);
      asphalt+=(dash*vec3(.31,.35,.41)+side*vec3(.64,.35,.065))*speck*(.55+poolLight);
      asphalt+=vec3(.1,.13,.14)*poolLight*smoothstep(2.,6.,x)*speck;
      vec2 q=pos.xz-car;
      q=mat2(cos(angle),sin(angle),-sin(angle),cos(angle))*q;
      float ao=smoothstep(.71,1.27,length(pow(abs(q)/vec2(1.08,2.34),vec2(4.)))); 
      vec2 beam=vec2(abs(q.x)-.65,q.y);
      float tail=pool(beam-vec2(0,2.25),vec2(.49,1.24));
      float head=pool(beam+vec2(0.,4.6),vec2(.84+.13*max(0.,-q.y-4.),3.5));
      asphalt+=speck*(vec3(.32,.003,.006)*tail*(.48+brake)+vec3(.19,.34,.59)*head);
      vec2 q2=pos.xz-other;
      ao*=smoothstep(.71,1.27,length(pow(abs(q2)/vec2(1.08,2.34),vec2(4.))));
      vec2 beam2=vec2(abs(q2.x)-.65,q2.y);
      asphalt+=speck*(vec3(.19,.001,.003)*pool(beam2-vec2(0,2.25),vec2(.46,1.21))
                         +vec3(.19,.34,.59)*pool(beam2+vec2(0.,4.6),vec2(.94,3.33)));
      vec3 color=mix(asphalt,reflection*(.68+.33*grain),(.21+.42*facing+.22*puddle));
      color*=mix(.35,1.,joint)*mix(.055,1.,ao);
      color=mix(color,haze,1.-exp(-dist*dist*.00032));
      gl_FragColor=vec4(color,1.);
    }`
  }))
  ground.rotation.x=-Math.PI/2
  scene.add(ground)
  const dir=new T.Vector3()
  return (renderer,camera,distance,body,brakes,isTunnel,other)=>{
    uniforms.other.value.set(other.visible?other.position.x:-22,other.position.z)
    uniforms.progress.value=distance
    uniforms.car.value.set(body.position.x,body.position.z)
    uniforms.angle.value=body.rotation.y
    uniforms.haze.value.copy(scene.fog.color)
    uniforms.brake.value=brakes;uniforms.tunnel.value=Number(isTunnel)
    cam.copy(camera)
    cam.position.y*=-1
    camera.getWorldDirection(dir);dir.y*=-1
    cam.up.set(0,1,0).applyQuaternion(camera.quaternion)
    cam.up.x*=-1;cam.up.z*=-1
    cam.lookAt(dir.add(cam.position))
    ground.visible=false
    renderer.setRenderTarget(mirror);renderer.render(scene,cam)
    ground.visible=true
  }
}

// Linear HDR pyramid. Keep the narrow halation around LEDs separate from
// the wide veiling glare in the mist, then apply one display transform.
export function lens(renderer,w,h){
  const base=target(w,h,true,w>2300?0:4)
  base.depthTexture=new T.DepthTexture(w,h,T.UnsignedIntType)
  const scales=[2,4,8,16,32,64].map(s=>target(w/s,h/s))
  const quad=new T.Mesh(new T.PlaneGeometry(2,2))
  const camera=new T.OrthographicCamera(-1,1,1,-1,0,2)
  const vertexShader='varying vec2 v; void main(){v=uv; gl_Position=vec4(position.xy,0.,1.);}'
  const down=new T.ShaderMaterial({uniforms:{tex:u(null),pixel:u(new T.Vector2())},vertexShader,fragmentShader:`
    varying vec2 v;
    uniform sampler2D tex;
    uniform vec2 pixel;
    void main(){
      vec2 d=pixel*.76;
      vec3 s=texture2D(tex,v).rgb*4.;
      s+=texture2D(tex,v+d).rgb+texture2D(tex,v-d).rgb;
      d.y*=-1.;
      s+=texture2D(tex,v+d).rgb+texture2D(tex,v-d).rgb;
      gl_FragColor=vec4(s*.125,1.);
    }`})
  const fin=new T.ShaderMaterial({uniforms:{
    art:u(null),hasArt:u(false),second:u(new T.Vector3()),grade:u(0),depth:u(base.depthTexture),inv:u(new T.Matrix4()),vp:u(new T.Matrix4()),vehicle:u(new T.Matrix4()),src:u(base.texture),mips:u(scales.map(rt=>rt.texture)),time:u(0),hit:u(0),edge:u(0),fx:u(1),fade:u(1)
  },vertexShader,fragmentShader:`
    varying vec2 v;
    uniform sampler2D depth,src,mips[6];
    uniform mat4 inv,vp,vehicle;uniform vec3 second;
    // Reproject the world during a 100-degree shutter. The tracking
    // camera removes the coupe's translation but the wheels still rotate.
    vec3 shutter(vec2 a, vec2 split){
      float z=texture2D(depth,a).x;
      vec4 w=inv*vec4(2.*vec3(a,z)-1.,1.);
      w/=w.w;
      vec3 local=(vehicle*w).xyz;
      vec4 moved=w;
      
      bool onCar=abs(local.z)<2.41 && abs(local.x)<1.11 && local.y>.012 && local.y<1.38;
      vec3 otherLocal=w.xyz-second;
      bool paired=abs(otherLocal.z)<2.41 && abs(otherLocal.x)<1.11 && otherLocal.y>.012 && otherLocal.y<1.38;
      if(paired){local=otherLocal;onCar=true;}
      if(onCar){
        vec2 arm=vec2(local.y-.344,local.z-sign(local.z)*1.4);
        if(abs(local.x)>.71 && length(arm)<.266){
          vec2 axis=arm.yx*vec2(1.,-1.)*(1.-smoothstep(.215,.27,length(arm)));
          moved.xyz+=(vec3(0.,axis)*mat3(vehicle))*.59;
        }
      }else{
        moved.z+=w.y<.01?.105:.32;
      }
      vec4 b=vp*moved;
      vec2 delta=clamp(.5*b.xy/b.w+.5-a,vec2(-.09),vec2(.09));
      vec3 result=texture2D(src,a).rgb;
      for(int i=1;i<=5;i++){
        vec2 d=delta*(float(i)*.097)+split;
        vec2 lo=a-d, hi=a+d;
        if(!onCar){
          if(texture2D(depth,lo).x<z-.001)lo=a;
          if(texture2D(depth,hi).x<z-.001)hi=a;
        }
        result+=texture2D(src,hi).rgb+texture2D(src,lo).rgb;
      }
      return result/11.;
    }
    uniform bool hasArt; uniform sampler2D art;
    uniform float grade,time,hit,edge,fx,fade;
    vec3 curve(vec3 x){
      x=max(vec3(0.),x-.003);
      return clamp(x*(2.51*x+.03)/(x*(2.43*x+.59)+.14),0.,1.);
    }
    void main(){
      vec2 p=v-.5;
      float r=dot(p,p);
      vec2 a=v+p*(r-.38)*.029;
      vec2 d=p*(.0015*r+fx*(.004*hit+.002*edge));
      vec3 color=shutter(a,vec2(0.));
      color.rb+=.36*(vec2(texture2D(src,a+d).r,texture2D(src,a-d).b)-texture2D(src,a).rb);
      vec3 glow=texture2D(mips[0],a).rgb*.09+texture2D(mips[1],a).rgb*.12+
          texture2D(mips[2],a).rgb*.22+texture2D(mips[3],a).rgb*.29+
          texture2D(mips[4],a).rgb*.25+texture2D(mips[5],a).rgb*.19;
      vec3 streak=vec3(0.);
      for(int i=-10;i<=10;i++){
        float p=float(i);
        streak+=texture2D(mips[2],a+vec2(.005*p,0.)).rgb*(1.-abs(p)/11.);
      }
      color+=max(glow-.042,vec3(0.))*.42+max(streak/11.-.085,vec3(0.))*.06;
      color*=.91*(1.+fx*hit*.27)*(1.-r*1.19);
      if(grade==1.)color*=vec3(1.21,.87,.82);
      if(grade==2.)color*=vec3(.82,1.08,.94);
      color=curve(color);
      if(grade==2.)color=mix(color,vec3(dot(color,vec3(.24,.66,.1))),.15);
      color=pow(color,vec3(.48));
      float noise=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))+time));
      color+=(noise-.5)*.032+vec3(.009,.012,.024);
      if(hasArt){
        vec4 ink=texture2D(art,v);
        color=mix(color,ink.rgb,ink.a);
      }
      gl_FragColor=vec4(color*fade,1.);
    }`})
  return (scene,cam,t,impact,snare,fx,fade,car,grade,rival,art)=>{
    renderer.setRenderTarget(base)
    renderer.render(scene,cam)
    quad.material=down
    let src=base
    for(const level of scales){
      down.uniforms.tex.value=src.texture
      down.uniforms.pixel.value.set(1/src.width,1/src.height)
      renderer.setRenderTarget(level);renderer.render(quad,camera)
      src=level
    }
    quad.material=fin
    fin.uniforms.vp.value.multiplyMatrices(cam.projectionMatrix,cam.matrixWorldInverse)
    fin.uniforms.inv.value.copy(fin.uniforms.vp.value).invert()
    fin.uniforms.vehicle.value.copy(car.matrixWorld).invert()
    if(rival.visible)fin.uniforms.second.value.copy(rival.position)
    else fin.uniforms.second.value.set(-90,0,0)
    fin.uniforms.art.value=art;fin.uniforms.hasArt.value=!!art
    fin.uniforms.grade.value=grade;fin.uniforms.time.value=t;fin.uniforms.hit.value=impact;fin.uniforms.edge.value=snare
    fin.uniforms.fx.value=fx;fin.uniforms.fade.value=fade
    renderer.setRenderTarget(null);renderer.render(quad,camera)
  }
}
