// Body geometry: BMW M4 Competition M Package by SRT Performance (CC BY 4.0).
// See sources/cars.md. The modifications below run on the original, intact GLB.
import * as T from 'three'
import {GLTFLoader} from 'three/addons/loaders/GLTFLoader.js'
const V=(x,y,z)=>new T.Vector3(x,y,z)
const scale=.2424
// The source uses a far-away design origin, with its road in XY. In the film
// forward is -Z and dimensions are in metres. This is a proper rotation.
const frame=new T.Matrix4().set(-scale,0,0,285.696*scale, 0,0,-scale,0, 0,-scale,0,-165.4*scale, 0,0,0,1)
const axle=[[-.790,.363,-1.536],[.789,.363,-1.536],[-.818,.372,1.322],[.818,.372,1.322]]
const clamp=x=>Math.max(0,Math.min(1,x))
const paintColors={pearl:0xc9c9c4,smoke:0x606465,steel:0x868a8e,black:0x10141a,blue:0x163d52,green:0x134c43,wine:0x641115}
export async function vehicle({color='pearl',diag=false,view=0}={}){
 const [gltf,ao]=await Promise.all([
    new GLTFLoader().loadAsync('./assets/m4.glb'),
    fetch('./assets/occlusion.bin').then(r=>r.arrayBuffer()).then(v=>new Uint8Array(v))
 ])
 const root=new T.Group(),shell=new T.Group()
 root.name='Coupe';root.add(shell)
 const standard=(base,m=.04,r=.45,map=null)=>new T.MeshStandardMaterial({
  color:base,metalness:m,roughness:r,map,side:T.DoubleSide,vertexColors:true
 })
 const physical=(base,m,r,coat,blur)=>new T.MeshPhysicalMaterial({
   color:base,metalness:m,roughness:r,clearcoat:coat,clearcoatRoughness:blur,side:T.DoubleSide,vertexColors:true
 })
 const paint=physical(paintColors[color]??color,.58,.255,.95,.085)
 const glass=physical(0x10181c,.39,.091,.72,.06)
 glass.transparent=true;glass.opacity=.89;glass.depthWrite=false
 glass.envMapIntensity=.7
 const headlights=new T.MeshBasicMaterial({color:new T.Color(5,6,7),side:T.DoubleSide})
 const taillights=new T.MeshBasicMaterial({color:new T.Color(6,.032,.012),side:T.DoubleSide})
 const lampGlass=physical(0x03060d,.18,.16,.89,.11)
 lampGlass.transparent=true;lampGlass.opacity=.18;lampGlass.depthWrite=false
 const rubber=standard(0x3d3c3c,.01,.62)
 function material(index,old){
   const map=old.map
   if(map)map.anisotropy=6
   switch(index){
    case 0:return standard(0x101114,.15,.35)
    case 1:return standard(0x4c5053,.56,.28,map)
    case 2:return paint
    case 3:return standard(0x17191b,.18,.38)
    case 4:return standard(0x161719,.5,.4)
    case 5:case 9:case 12:case 13:return standard(0x333338,.1,.58,map)
    case 6:return standard(0x0d0e10,.25,.22)
    case 7:return lampGlass
    case 8:case 20:return standard(0xfffafa,.45,.18,map)
    case 10:return standard(0x242527,.38,.29)
    case 11:return taillights
    case 14:return standard(0x888888,.51,.27,map)
    case 15:return standard(0x444444,.12,.58,map)
    case 16:return standard(0x888888,.58,.25,map)
    case 17:return standard(0x969699,.34,.26,map)
    case 18:return standard(0x3c4040,.22,.4,map)
    case 19:return glass
    case 21:return headlights
    case 22:return paint
    case 23:return standard(0x850708,.27,.23)
    case 24:return standard(0x313337,.23,.48,map)
    case 25:return standard(0x8d1815,.41,.36)
    case 26:return standard(0x97989b,.66,.25,map)
    case 27:rubber.map=map;rubber.color.set(0xc7c7c7);return rubber
    default:throw Error(index)
   }
 }
 const wheels=axle.map(([x,y,z],i)=>{
   const swivel=new T.Group(),spin=new T.Group()
   swivel.position.set(x,y,z);swivel.add(spin);root.add(swivel)
   return {swivel,spin}
 })
 const model=await gltf.parser.getDependencies('mesh')
 let offset=0
 const mats={}
 const mapped={}
 for(const [i,node] of model.entries()){
   const mi=gltf.parser.json.meshes[i].primitives[0].material
   const geo=node.geometry
   geo.applyMatrix4(frame)
   const p=geo.getAttribute('position'),shade=new Float32Array(p.count*3)
   for(let j=0;j<p.count;j++){
     let a=ao[offset+j]/255
     let v=.064+.936*Math.pow(a,.84)
     if(mi===19||mi===7)v=1
     shade.fill(v,3*j,3*j+3)
   }
   offset+=p.count;geo.setAttribute('color',new T.BufferAttribute(shade,3))
   let mat=mats[mi]??=material(mi,node.material)
   if(diag)mat=new T.MeshBasicMaterial({color:new T.Color().setHSL((mi*.4232)%1,.86,.51),side:T.DoubleSide})
   if(typeof view==='string'&&!view.split(',').includes(''+mi))continue
   if(mi>=25){
     // The downloaded asset joins the four wheels by material. Classify
     // triangles by quadrant, keep brake calipers out of the rotating group.
     const groups=[[],[],[],[]],id=geo.index.array
     for(let j=0;j<id.length;j+=3){
       const k=id[j],q=(p.getZ(k)<0?0:2)+(p.getX(k)>0?1:0)
       groups[q].push(id[j],id[j+1],id[j+2])
     }
     groups.forEach((indices,q)=>{
       const g=new T.BufferGeometry()
       for(const [name,attr] of Object.entries(geo.attributes))g.setAttribute(name,attr)
       g.setIndex(indices)
       const obj=new T.Mesh(g,mat)
       obj.position.set(-axle[q][0],q<2?-.382:-.372,-axle[q][2])
       ;(mi===25?wheels[q].swivel:wheels[q].spin).add(obj)
     })
   }else{
     const obj=new T.Mesh(geo,mat)
     obj.name=node.material.name
     shell.add(obj);(mapped[mi]??=[]).push(obj)
   }
 }
 if(offset!==ao.length)throw new Error('AO / vehicle topology mismatch')
 const update=(travel,yaw=0,steer=0,brake=0,lights=1,bodyRoll=0,susp=0)=>{
   root.rotation.y=yaw
   shell.position.y=susp-.014;shell.rotation.z=bodyRoll
   wheels.forEach(({swivel,spin},i)=>{
     swivel.rotation.y=i<2?steer:0
     spin.rotation.x=-travel/(i<2?.363:.372)
   })
   taillights.color.setRGB(.11+lights*4.1+brake*9,.002+lights*.017+brake*.05,.001+lights*.006+brake*.01)
   headlights.color.setRGB(.028+4.7*lights,.035+5.35*lights,.045+6.14*lights)
 }
 update(0)
 return {root,shell,update,paint,glass,headlights,taillights,mats,mapped,wheels}
}
