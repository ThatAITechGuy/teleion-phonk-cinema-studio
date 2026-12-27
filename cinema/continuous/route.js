// SI units. Track station is true arc length. The two axes returned by sample()
// define road-normal lateral offset and travel forward along a turn.
export const {sin,cos,PI,max,min,abs,sqrt,exp,pow,floor}=Math
export const lerp=(a,b,u)=>a+(b-a)*u
export const sat=x=>min(1,max(0,x))
export function smooth(x){x=sat(x);return x*x*(3-2*x)}
export const ease=(a,b,x)=>smooth((x-a)/(b-a))
export const mod=(x,n)=>x-floor(x/n)*n
export const speedKeys=[
 [0,0],[13.6,0],[20.7,7.4],[25.4,9.1],[29.6,8.2],[39.9,22],[45,23],[54,19],[60.5,22.2],[73,26.8],[81,24.6],
 [91.8,19.2],[102.2,25.6],[113.3,27.3],[126,22.3],[140,24.1],[148,17.9],[159,16.8],[172,20.5],[186,26.9],[196,27.5],
 [202,24],[208,21],[220,25.3],[232,26.1],[244,21.3],[251,23.4],[262,16.3],[269.5,11],[277,8.9],[287,4.6],[292,0],[300,0]]
let distance=0
speedKeys.forEach((it,i)=>{
 if(i)distance+=(it[0]-speedKeys[i-1][0])*(it[1]+speedKeys[i-1][1])*.5
 it.push(distance)
})
export const length=distance
export function motion(t){
 const index=max(0,min(speedKeys.length-2,speedKeys.findLastIndex(k=>k[0]<=t)))
 const [start,v0,s]=speedKeys[index],[end,v1]=speedKeys[index+1],dur=end-start
 const u=sat((t-start)/dur),v=lerp(v0,v1,smooth(u)),a=(v1-v0)*6*u*(1-u)/dur
 const d=s+dur*u*(v0+(v1-v0)*u*u*(1-u*.5))
 return {d,v,a}
}
// Soft, variable-radius horizontal transitions into the ramps and tunnels.
const turns=[
 [0,0],[62,0],[112,-.21],[212,-.29],[322,.09],[420,.18],[602,.17],[780,-.12],
 [976,-.22],[1270,.09],[1530,.11],[1870,-.3],[2000,-.29],[2290,-.04],[2410,.07],
 [2660,.21],[2960,.14],[3090,.13],[3310,-.39],[3520,-.49],[3730,-.19],[4050,-.13],
 [4380,.14],[4650,.42],[4810,.33],[5020,.03],[5240,-.22],[length-105,-.05],[length-60,.1],[length,.1],[length+400,.1]]
function course(s){
 let i=min(turns.length-2,max(0,turns.findLastIndex(([a])=>a<=s)))
 let [a,u]=turns[i],[b,v]=turns[i+1]
 return lerp(u,v,ease(a,b,s))
}
const xs=[0],zs=[0]
for(let i=0;i<length+550;i++){
 const angle=course(i+.5)
 xs.push(xs[i]-sin(angle));zs.push(zs[i]-cos(angle))
}
export function sample(s,x=0,h=0){
 const i=floor(s),f=s-i
 if(i<0)return {x,y:h,z:-s,angle:0}
 const angle=course(s)
 return {x:lerp(xs[i],xs[i+1],f)+x*cos(angle),y:h,z:lerp(zs[i],zs[i+1],f)-x*sin(angle),angle}
}
export function lane(s){
 return -.12-.93*ease(56,183,s)-.82*ease(142,310,s)+.13*sin(s*.017)
       +3.56*(ease(1100,1260,s)-ease(1920,2092,s))
       +3.39*(ease(3470,3617,s)-ease(4235,4388,s))
       +1.83*ease(length-201,length-20,s)
}
export function carState(t){
 const {d,v,a}=motion(t)
 const yaw=sample(d).angle
 const dx=(lane(d+1)-lane(d-1))*.5
 const yawRate=(sample(d+1).angle-sample(d-1).angle)*.5-(lane(d+1)-2*lane(d)+lane(d-1))
 const turn=2.86*yawRate,latAccel=yawRate*v*v
 const pitch=(sin(d*1.63)+.5*sin(d*.72))*.0007*sat(v/12)-a*.0031
 const roll=-.007*latAccel
 const brake=sat(-a*1.09+(.8*ease(289,292,t)*(1-ease(294,295,t))))
 return {d,v,a,side:lane(d),heading:yaw-Math.atan(dx),turn,roll,pitch,brake,lights:ease(3.25,3.44,t)*(1-ease(296.5,297,t))}
}
