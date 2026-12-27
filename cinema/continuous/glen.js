// Scene around the wetted domain. All rocks in the flow mask come from
// the same transformed meshes as the visible geology.
import * as T from 'three'
import {RGBELoader} from 'three/addons/loaders/RGBELoader.js'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
const {sin,cos,PI,min,max,floor,abs}=Math
const V=(...x)=>new T.Vector3(...x)
const gLoader=new GLTFLoader(),tLoader=new T.TextureLoader()
const base='./assets/'
export async function tex(file,srgb=false){
  const pic=await tLoader.loadAsync(base+file+'.jpg')
  pic.wrapS=pic.wrapT=T.RepeatWrapping;pic.anisotropy=6
  if(srgb)pic.colorSpace=T.SRGBColorSpace
  return pic
}
async function mesh(name,res='1k'){
 const g=await gLoader.loadAsync(base+name+'/'+name+'_'+res+'.gltf')
 return Promise.all(g.parser.json.meshes.map((_,i)=>g.parser.getDependency('mesh',i)))
}
export async function binary(name,ctor=Uint8Array){
 const resp=await fetch(base+name+'.bin')
 if(!resp.ok)throw Error(name+' unavailable')
 return new ctor(await resp.arrayBuffer())
}
let seed=92209
function rand(){return (seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296}
const rr=(a,b)=>a+(b-a)*rand()
const gen=(n,f)=>Array.from({length:n},(_,i)=>f(i))
const mapN=(v,low,high)=>min(high,max(low,v))
export const moss=`
 float simplex(vec2 p){
   vec3 a=fract(vec3(p.xyx)*vec3(.1031,.103,.0973));a+=dot(a,a.yzx+33.33);
   return fract((a.x+a.y)*a.z);
 }
 float lobe(vec2 p){
   vec2 d=floor(p),f=fract(p);f=f*f*(3.-2.*f);
   return mix(mix(simplex(d),simplex(d+vec2(1.,0.)),f.x),mix(simplex(d+vec2(0.,1.)),simplex(d+vec2(1.)),f.x),f.y);
 }
 float gobo(vec3 p){
    vec2 uv=p.xz+p.y*vec2(.32,.47);
    return smoothstep(.38,.68,lobe(uv*1.81)*.54+lobe(uv*4.3)*.23+lobe(uv*9.)*.14+lobe(uv*20.)*.09);
 }
`
const wetMaterials=new WeakSet()
function treat(m,kind){
 if(wetMaterials.has(m))return
 wetMaterials.add(m)
 if(m.map)m.map.anisotropy=6
 if(m.normalMap)m.normalMap.anisotropy=5
 if(kind==='rock'){
   m.color.setRGB(.85,1.04,.75)
   m.normalScale.set(.79,.79);m.roughness=.88
 }
 m.onBeforeCompile=shader=>{
   shader.vertexShader='varying vec3 site;\n'+shader.vertexShader.replace('#include <project_vertex>',`
     vec4 point=vec4(transformed,1.);
     #ifdef USE_INSTANCING
       point=instanceMatrix*point;
     #endif
     site=(modelMatrix*point).xyz;
     #include <project_vertex>
   `)
   shader.fragmentShader='varying vec3 site;\n'+moss+shader.fragmentShader
   shader.fragmentShader=shader.fragmentShader.replace('#include <roughnessmap_fragment>',`
      #include <roughnessmap_fragment>
      float waterline=1.-smoothstep(-.008,.065+.055*lobe(site.xz*11.),site.y);
      roughnessFactor=mix(roughnessFactor,.185,waterline*.91);
      diffuseColor.rgb*=1.-.48*waterline;
   `).replace('#include <opaque_fragment>',`
      float light=gobo(site);
      outgoingLight*=mix(vec3(.169,.209,.291),vec3(1.29,1.16,.88),light);
      outgoingLight*=mix(.56,1.,smoothstep(-.002,.17,site.y));
      if(site.y<-.01)outgoingLight*=1.65;
      #include <opaque_fragment>
   `)
 }
 m.customProgramCacheKey=()=>kind+'wet'
 m.needsUpdate=true
}
function batches(scene,groups){
 for(const [ref,list] of groups){
   const o=new T.InstancedMesh(ref.geometry,ref.material,list.length)
   list.forEach(([transform,color],j)=>{o.setMatrixAt(j,transform);o.setColorAt(j,color)})
   o.castShadow=o.receiveShadow=true;o.computeBoundingSphere();scene.add(o)
 }
}
export async function glen(renderer,opts){
 seed=92209
 const [rockA,rockB,fern,grass,root,log,leaves,blades,bed,layout,env,wood,woodNormal]=await Promise.all([
  mesh('rock_moss_set_01','4k'),mesh('rock_moss_set_02','4k'),mesh('fern_02','2k'),mesh('grass_medium_01'),
  mesh('pine_roots'),mesh('dead_tree_trunk'),tex('fern_02_alpha_2k'),tex('grass_medium_01_alpha_1k'),
  binary('bed',Float32Array),fetch(base+'placement.json').then(r=>r.json()),new RGBELoader().loadAsync(base+'mossy_forest_2k.hdr'),
  tex('bark_willow_diff_1k',true),tex('bark_willow_nor_gl_1k')
 ])
 const stack=new T.Scene()
 env.mapping=T.EquirectangularReflectionMapping
 stack.environment=env;stack.environmentIntensity=opts.env??.67
 stack.background=env;stack.backgroundIntensity=.63;stack.backgroundBlurriness=.05
 stack.environmentRotation.y=stack.backgroundRotation.y=1.3
 stack.fog=new T.FogExp2(0x677559,.053)
 const go=new Map()
 function add(ref,matrix,tint=1){
   if(!go.has(ref))go.set(ref,[])
   go.get(ref).push([matrix,new T.Color(tint,tint,tint)])
 }
 const rock=[...rockA,...rockB]
 for(const [i,scale,mx,my,mz,x,y,z,theta] of layout){
   const a=new T.Matrix4().makeRotationY(theta).scale(V(scale,scale,scale))
   a.setPosition(V(x,y,z).sub(V(mx,my,mz).applyMatrix4(a)))
   treat(rock[i].material,'rock')
   add(rock[i],a,rr(.68,1.22))
 }
 function depth(x,z){
   const i=mapN(floor((x+2.8)*40),0,223),j=mapN(floor((z+5.6)*40),0,447)
   const inside=bed[i+224*j]
   return inside+max(0,abs(x)-2.78)*.46+max(0,abs(z)-5.58)*.073
 }
 function scatter(lib,x,y,z,s,a=0,lean=0){
   const ref=lib[floor(rand()*lib.length)]
   const mat=new T.Matrix4().makeRotationFromEuler(new T.Euler(lean,a,0,'YXZ')).scale(V(s,s,s)).setPosition(x,y,z)
   add(ref,mat,rr(.65,1.18))
 }
 for(const [library,alpha] of [[fern,leaves],[grass,blades]]){
   for(const obj of library){
    const m=obj.material
    m.alphaMap=alpha;m.alphaTest=.38;m.transparent=false;m.depthWrite=true
    m.side=T.DoubleSide
    m.color.setRGB(.74,1.16,.56)
    treat(m,'leaf')
   }
 }
 root.forEach(o=>treat(o.material,'root'))
 log.forEach(o=>treat(o.material,'log'))
 for(const side of [-1,1]){
   for(let i=0;i<98;i++){
     const x=side*rr(1.57,4.7),z=rr(-8,5)
     scatter(fern,x,depth(x,z)-.04,z,rr(.74,1.9),rr(0,6.28),rr(-.27,.27))
   }
   for(let i=0;i<175;i++){
     const x=side*rr(1.38,3.39),z=rr(-7.5,5.4)
     scatter(grass,x,depth(x,z)-.024,z,rr(.85,2.21),rr(0,6.28))
   }
   for(let i=0;i<5;i++){
     const x=side*rr(1.36,2.35),z=rr(-5,3.66)
     scatter(root,x,depth(x,z)+.033,z,rr(.58,1.24),rr(-.84,.84))
   }
   for(let i=0;i<10;i++){
     const x=side*rr(1.6,2.87),z=rr(-7.2,3.5)
     scatter(log,x,depth(x,z)+.06,z,rr(.16,.48),rr(-1.25,1.25))
   }
 }
 scatter(log,.36,.39,-4.73,1.28,.286,.14)
 scatter(log,-1.53,.16,1.67,.63,1.45,-.17)
 const tree=new T.Mesh(new T.CylinderGeometry(.182,.29,14,14),new T.MeshStandardMaterial({map:wood,normalMap:woodNormal,roughness:.95}))
 wood.repeat.set(1,6);woodNormal.repeat.set(1,6)
 treat(tree.material,'bark')
 for(let i=0;i<133;i++){
   let x=rr(-13,13),z=rr(-20,7)
   if(abs(x)<3.28&&z>-7.3)continue
   const a=new T.Matrix4().makeRotationFromEuler(new T.Euler(rr(-.07,.07),rr(-3,3),rr(-.08,.08)))
   const r=rr(.47,1.52);a.scale(V(r,1,r)).setPosition(x,6.3+depth(x,z),z);add(tree,a,rr(.55,1.16))
 }
 for(let i=0;i<85;i++){
    const z=rr(-12,-5.6),x=rr(-8,8)
    scatter(fern,x,depth(x,z)-.07,z,rr(1.1,2.8),rr(.1,6.28))
 }
 function geometry(width,len,sx,sz,off){
   const g=new T.PlaneGeometry(width,len,sx,sz)
   g.rotateX(-PI/2)
   const pos=g.attributes.position,uv=g.attributes.uv,colors=[]
   for(let i=0;i<pos.count;i++){
      const x=pos.getX(i),z=pos.getZ(i)+off
      const rough=.0042*sin(z*59.4+x*31)+.0034*sin(z*34-x*67)+.006*(rand()-.5)
      const y=depth(x,z)+rough
      pos.setY(i,y);pos.setZ(i,z)
      uv.setXY(i,(x+.06*sin(z*3.4))*.43,(z+.043*sin(x*3.7))*.43)
      const b=.68+.24*sin(2.91*x+z*2.14)+.08*sin(z*6-x*8)
      colors.push(b,b*.98,b*.86)
   }
   g.setAttribute('color',new T.Float32BufferAttribute(colors,3));g.computeVertexNormals()
   return g
 }
 const [gravel,normal,rough,forest,surface,pebs,pebNormal]=await Promise.all([
   tex('dry_river_pebbles_diff_2k',true),tex('dry_river_pebbles_nor_gl_2k'),tex('dry_river_pebbles_rough_2k'),
   tex('forest_ground_04_diff_2k',true),tex('forest_ground_04_nor_gl_2k'),tex('ganges_river_pebbles_diff_1k',true),tex('ganges_river_pebbles_nor_gl_1k')
 ])
 const soil=new T.MeshStandardMaterial({map:gravel,normalMap:normal,roughnessMap:rough,vertexColors:true})
 // Blend scanned gravel into the forest soil on the raised banks.
 treat(soil,'bed')
 const baseHook=soil.onBeforeCompile
 soil.onBeforeCompile=shader=>{
   baseHook(shader)
   shader.uniforms.leafLitter={value:forest};shader.uniforms.litterN={value:surface}
   shader.fragmentShader='uniform sampler2D leafLitter,litterN;\n'+shader.fragmentShader.replace('#include <map_fragment>',`
     float bank=smoothstep(-.07,.14,site.y);
     diffuseColor.rgb*=mix(texture2D(map,vMapUv).rgb*1.77,texture2D(leafLitter,site.xz*.45).rgb,bank);
   `).replace('#include <normal_fragment_maps>',`
     vec3 ns=mix(texture2D(normalMap,vNormalMapUv).xyz,texture2D(litterN,site.xz*.45).xyz,bank)*2.-1.;
     normal=normalize(tbn*ns);
   `)
 }
 const terrain=new T.Mesh(geometry(13,21,410,720,-3),soil)
 terrain.receiveShadow=true;stack.add(terrain)
 const stoneMat=new T.MeshStandardMaterial({map:pebs,normalMap:pebNormal,roughness:.71})
 treat(stoneMat,'pebbles')
 const stones=gen(6,i=>{
   const g=new T.IcosahedronGeometry(1,1)
   const p=g.attributes.position,uv=g.attributes.uv
   for(let k=0;k<p.count;k++){
     const x=p.getX(k),y=p.getY(k),z=p.getZ(k)
     const scale=.94+.08*sin(3*x+y*6+4*z+i*3)
     p.setXYZ(k,x*scale,y*scale,z*scale)
     uv.setXY(k,x*.014+.07+i*.17,z*.014+.124+i*.128)
   }
   return new T.Mesh(g,stoneMat)
 })
 for(let i=0;i<3240;i++){
   const x=rr(-1.86,1.86),z=rr(-5.1,4.1)
   const r=.014+.105*rand()**4,thick=r*rr(.32,.71)
   const M=new T.Matrix4().makeRotationFromEuler(new T.Euler(rr(-.29,.29),rr(.1,6.28),rr(-.31,.31)))
   M.scale(V(r,thick,r*rr(.51,1.14))).setPosition(x,depth(x,z)+.004,z)
   add(stones[i%6],M,rr(.27,1.11))
 }
 batches(stack,go)
 const sun=new T.DirectionalLight(0xffebc6,opts.sun??3.15)
 sun.position.set(-4.2,8.6,-2.4);sun.castShadow=true
 Object.assign(sun.shadow.camera,{left:-6,right:6,top:6,bottom:-6,near:.1,far:22})
 sun.shadow.camera.updateProjectionMatrix()
 sun.shadow.mapSize.set(2048,2048);sun.shadow.bias=-.00024;sun.shadow.normalBias=.012;sun.shadow.radius=2.2
 renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;renderer.shadowMap.autoUpdate=false;renderer.shadowMap.needsUpdate=true
 const sky=new T.HemisphereLight(0xb7e3ff,0x596a40,opts.sky??1.64)
 stack.add(sun,sky)
 return {stack,env,sun,sky,depth}
}
