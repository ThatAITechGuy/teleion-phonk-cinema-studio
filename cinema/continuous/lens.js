import * as T from 'three'
// Each exposure integrates shutter subframes in linear light. DOF is driven
// by subject distance, physical focal length and iris, with a restrained halo.
const u=value=>({value})
const vertexShader='varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}'
function target(w,h,depth=false,samples=0){
 const a=new T.WebGLRenderTarget(Math.ceil(w),Math.ceil(h),{type:T.HalfFloatType,depthBuffer:depth,samples})
 if(depth)a.depthTexture=new T.DepthTexture(w,h,T.UnsignedIntType)
 return a
}
function material(uniforms,frag){
 return new T.ShaderMaterial({uniforms,vertexShader,depthWrite:false,depthTest:false,
  fragmentShader:'varying vec2 v;\n'+frag})
}
export function lens(renderer,w,h,{samples=1,msaa=0}={}){
 const color=target(w,h,true,0),integrated=target(w,h)
 const aperture=target(w,h)
 const mips=[2,4,8,16,32,64].map(q=>target(w/q,h/q))
 const quad=new T.Mesh(new T.PlaneGeometry(2,2)),cam=new T.OrthographicCamera(-1,1,1,-1,0,1)
 const sum=material({frame:u(color.texture),weight:u(1/samples)},`
  uniform sampler2D frame;
  uniform float weight;
  void main(){
   vec3 c=min(texture2D(frame,v).rgb,vec3(24.));
   gl_FragColor=vec4(c*weight,1.);
  }`)
 sum.transparent=true;sum.blending=T.AdditiveBlending
 const bokeh=material({src:u(integrated.texture),zbuf:u(color.depthTexture),planes:u(new T.Vector2()),
   focus:u(4),cameraFactor:u(1),pixel:u(new T.Vector2(1/w,1/h))},`
   uniform sampler2D src,zbuf;
   uniform vec2 planes,pixel;
   uniform float focus,cameraFactor;
   float dist(vec2 p){return planes.x*planes.y/(planes.y-texture2D(zbuf,p).r*(planes.y-planes.x));}
   void main(){
     float z=dist(v);
     float coc=clamp(cameraFactor*(1.-focus/z),-21.,15.);
     vec3 c=texture2D(src,v).rgb;
     float radius=abs(coc);
     if(radius>.49){
       vec3 a=c;float total=1.;
       vec2 dir=vec2(1.,0.);
       mat2 turn=mat2(-.737369,.67549,-.67549,-.737369);
       float variation=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))));
       for(int i=0;i<27;i++){
         dir=turn*dir;
         vec2 uv=v+dir*pixel*(radius*sqrt((float(i)+variation)/27.));
         float zn=dist(uv);
         float reject=(coc>0.?smoothstep(.7,.95,zn/z):1.);
         vec3 s=texture2D(src,uv).rgb;
         float w=reject*(1.+min(2.,dot(s,vec3(.5,.75,.3))));
         a+=s*w;total+=w;
       }
       c=mix(c,a/total,smoothstep(.48,1.46,radius));
     }
     gl_FragColor=vec4(c,1.);
   }`)
 const down=material({src:u(null),size:u(new T.Vector2()),threshold:u(0)},`
   uniform sampler2D src;
   uniform vec2 size;uniform float threshold;
   void main(){
     vec2 d=.85*size,dy=d*vec2(1.,-1.);
     vec3 c=texture2D(src,v).rgb*4.;
     c+=texture2D(src,v+d).rgb+texture2D(src,v-d).rgb+texture2D(src,v+dy).rgb+texture2D(src,v-dy).rgb;
     c*=.125;
     gl_FragColor=vec4(max(vec3(0.),c-threshold),1.);
   }`)
 const finish=material({
    src:u(aperture.texture),blooms:u(mips.map(x=>x.texture)),exposure:u(1),fade:u(1),grain:u(1),time:u(0),
    ratio:u(w/h),balance:u(new T.Vector3(1,1,1)),strength:u(1),look:u(0)
 },`
    uniform sampler2D src,blooms[6];
    uniform float exposure,fade,grain,time,ratio,strength,look;
    uniform vec3 balance;
    vec3 soft(vec3 v){
       v=max(vec3(0.),v-.0021);
       vec3 knee=(v*(2.48*v+.066))/(v*(2.43*v+.71)+.19);
       return pow(clamp(knee,0.,1.),vec3(.468));
    }
    void main(){
       vec2 p=v-.5;
       float r=dot(p,p);
       vec2 a=v+p*(.022*(r-.41));
       vec2 d=.0025*p*r;
       vec3 c=vec3(texture2D(src,a+d).r,texture2D(src,a).g,texture2D(src,a-d).b);
       vec3 small=texture2D(blooms[0],a).rgb*.12+texture2D(blooms[1],a).rgb*.17+texture2D(blooms[2],a).rgb*.24;
       vec3 wide=texture2D(blooms[3],a).rgb*.21+texture2D(blooms[4],a).rgb*.13+texture2D(blooms[5],a).rgb*.10;
       vec3 flare=vec3(0.);
       for(int i=-8;i<=8;i++){
          float k=float(i)/8.;
          flare+=texture2D(blooms[2],a+vec2(.055*k,0.)).rgb*(1.-abs(k))/8.;
       }
       c+=(small*vec3(.48,.39,.37)+wide*.34+flare*vec3(.052,.075,.091))*strength;
       c*=exposure*balance*(1.-r*1.17);
       float l=dot(c,vec3(.22,.69,.09));
       float sat=look==2.?.15:look==1.?.68:.84;
       c=mix(vec3(l),c,sat);
       c=soft(c);
       c=clamp(c*1.03-.013,0.,1.);
       c+=vec3(.009,.017,.023)*(1.-c);
       float noise=fract(52.982*fract(dot(gl_FragCoord.xy,vec2(.06711056,.00583715))+time));
       c+=(noise-.5)*grain*(.019+.027*c.g);
       gl_FragColor=vec4(c*fade,1.);
    }`)
 function cast(m,rt){quad.material=m;renderer.setRenderTarget(rt);renderer.render(quad,cam)}
 function expose(scene,camera,index,count){
   renderer.setRenderTarget(color)
   renderer.render(scene,camera)
   if(count!==1){
     renderer.setRenderTarget(integrated)
     if(index===0)renderer.clear()
     renderer.autoClear=false
     sum.uniforms.weight.value=1/count
     cast(sum,integrated)
     renderer.autoClear=true
   }
 }
 function develop(camera,settings,count,out=null){
   const {focus=4,iris=2.8,ev=1,grain=.72,fade=1,clock=0,wb=[.98,1,1.06],bloom=1,look=0}=settings
   bokeh.uniforms.src.value=count===1?color.texture:integrated.texture
   bokeh.uniforms.planes.value.set(camera.near,camera.far)
   bokeh.uniforms.focus.value=focus
   // 36mm horizontal gate. Convert the circle of confusion to pixel radius.
   const focal=.018/Math.tan(Math.atan(Math.tan(camera.fov*Math.PI/360)*camera.aspect))
   bokeh.uniforms.cameraFactor.value=w*focal*focal/(.072*iris*Math.max(.07,focus-focal))
   cast(bokeh,aperture)
   let prev=aperture
   for(const rt of mips){
      down.uniforms.src.value=prev.texture
      down.uniforms.size.value.set(1/prev.width,1/prev.height)
      down.uniforms.threshold.value=prev===aperture?.31:0
      cast(down,rt);prev=rt
   }
   const u=finish.uniforms
   u.exposure.value=ev;u.grain.value=grain;u.fade.value=fade
   u.time.value=clock;u.balance.value.set(...wb);u.strength.value=bloom;u.look.value=look
   cast(finish,out)
 }
 return {expose,develop}
}
