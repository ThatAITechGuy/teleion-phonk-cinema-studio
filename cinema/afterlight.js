// Six 30-bar movements. Cuts below are in quarter notes at 144 BPM.
const movements=[
 '0 harbor approach 12 hood 18 rim 22 tail 24 harbor slide 32 pursuit 40 crane 48 bridge lead 56 side 62 nose 64 rise 76 harbor fly 84 rim 88 tunnel launch 96 chase 104 lead 112 vanishing',
 '0 refinery orbit 12 tail 16 profile 24 refinery slide 30 rim 32 pursuit 40 rise 48 tunnel fly 56 chase 64 refinery nose 68 lead 76 crane 84 tail 88 refinery rush 96 side 104 bridge pursuit 112 hood',
 '0 bridge reveal 8 pair 16 duel 24 arcade chase 32 sweep 40 pair 48 arcade duel 56 nose 60 tail 64 tunnel launch 72 pair 80 reveal 88 arcade sweep 96 chase 104 arcade duel 112 vanishing',
 '0 refinery approach 12 hood 24 bridge rise 32 pursuit 40 high 48 harbor orbit 64 harbor vanishing 72 tail 80 lead 88 bridge slide 96 fly 104 crane 112 nose',
 '0 tunnel rush 8 pursuit 16 rim 20 nose 24 arcade launch 30 tail 32 sweep 40 lead 48 refinery reveal 56 duel 64 pair 72 refinery chase 80 hood 84 rim 88 arcade slide 96 rise 104 arcade duel 112 chase',
 '0 bridge pair 8 reveal 16 tail 20 nose 24 coast sunrise 36 profile 44 duel 52 hood 60 orbit 72 coast high 80 pursuit 88 coast launch 96 lead 104 sunrise 112 horizon'
]
const places=new Set(['harbor','bridge','tunnel','arcade','refinery','coast'])
export const longCut=movements.flatMap((m,chapter)=>{
  let fields=m.split(' '), place
  const shots=[]
  while(fields.length){
    const start=chapter*120+Number(fields.shift())
    if(places.has(fields[0]))place=fields.shift()
    shots.push([start,place,fields.shift()])
  }
  return shots
})
export function newCamera(rig,k,aim,side,racing){
  const a=Math.PI*k, turn=side===-1?-1:1
  switch(rig){
    case 'approach':aim(2.7+1.65*Math.sin(a),2.82-2.05*k,15-9.38*k,0,1.13,.24,30+4*k,-.02);break
    case 'hood':aim(.17+.58*k,1.19,-1.21,.24,1.46,-11,64,0);break
    case 'profile':aim(5.62,1.13-.72*k,3.64-6.66*k,0,.76,0,34,-.035);break
    case 'chase':aim(1.06*Math.cos(a),.29+.27*k,7.81-2.67*k,0,.89,0,38,-.012);break
    case 'crane':aim(-3.84+5.6*k,1.2+4.2*Math.sin(a*.68),-6.55,0,.56,-.35,37,.048*Math.sin(a));break
    case 'orbit':{
      const angle=racing?a*.58+.42*Math.PI:a
      aim(-4.9*Math.cos(angle),.69+1.21*Math.sin(angle),5.8*Math.sin(angle)+.79,0,.69,.18,40-8*Math.sin(angle),-.026*Math.cos(angle))
      break
    }
    case 'launch':aim(.39+.44*k,.52+1.5*k,4.97+4.38*k,0,.8,.57,36+4*Math.sin(a),-.013);break
    case 'sweep':aim(4.65,.66+1.06*Math.sin(a),-5.8+12*k,0,.78,0,42,.067*Math.sin(a));break
    case 'rush':aim(-1.65+4.92*k,1.14-.63*k,-14.8+9.52*k,0,.88,-.67,26+7*k,.019);break
    case 'vanishing':aim(.04,1.17+.27*k,-2.62,0,1.64,-30,71-23*k,.018*turn*Math.sin(a));break
    case 'high':aim(1.09*Math.cos(a),8.32+4.83*Math.sin(a),5.34-10.68*k,0,.49,0,37,turn*a*.29);break
    case 'sunrise':aim(-2.13+2.09*k,2.15-.96*k,10.13-2*k,-.33,1.46,-.07,35,.008);break
    case 'horizon':aim(-1.4,1.13+3*k,6.09+36*k*k,-1.1,1.58,0,39-10*k);break
    default:return false
  }
  return true
}
export const chapterNames=['AFTERLIGHT','BURN LINE','CROSSFADE','LOW TIDE','OVERTAKE','FIRST LIGHT']
export const colors=[['#47e5ff','#ff3261'],['#ff8f32','#ff3247'],['#53fbff','#ef4afa'],['#669aff','#59f5ea'],['#ff3155','#b783ff'],['#ffac58','#ffe7b5']]
