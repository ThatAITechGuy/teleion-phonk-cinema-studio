import {weatherTake} from './rain.js'
import {carState,lerp,smooth,PI,sin,cos,min,max,abs,mod,ease} from './route.js'
// The camera rig is separate from the moving vehicle. Each mark specifies
// a mount, a lens in millimetres and reversibility for drive-by coverage.
const tour=[
 [0,'rear'],[6,'tail'],[10,'quarter'],[16,'wheel'],[20,'front'],[26,'lamp'],[28,'pursuit'],[36,'side'],[40,'fly'],[46,'lead'],[52,'far'],[56,'center'],
 [61,'pursuit'],[68,'lead'],[72,'tire'],[76,'rear'],[82,'rig'],[88,'front'],[92,'dash'],[99,'rise'],[104,'profile'],[108,'reveal'],[116,'fly'],[122,'quarter'],[128,'pursuit'],[135,'dash'],
 [141,'long'],[149,'lead'],[156,'center'],[166,'rear'],[174,'front'],[180,'fly'],[184,'tire'],[188,'pursuit'],[196,'profile'],[200,'lead'],[208,'center'],[212,'rear'],[218,'wheel'],[222,'quarter'],[228,'side'],[234,'lead'],[240,'far'],[250,'rear'],[258,'rise'],[266,'front'],[274,'pursuit'],[280,'side'],[286,'tail'],[292,'end']]
const variants=[
 [0,'quarter'],[6,'lamp'],[10,'rear'],[16,'tire'],[20,'profile'],[26,'tail'],[28,'lead'],[36,'pursuit'],[40,'rig'],[46,'center'],[52,'dash'],[56,'reveal'],[61,'front'],[68,'side'],[72,'wheel'],[76,'long'],[82,'fly'],[88,'center'],[92,'lead'],[99,'rig'],[104,'rear'],[108,'far'],[116,'side'],[122,'lead'],[128,'rise'],[135,'quarter'],[141,'dash'],[149,'rear'],[156,'rise'],[166,'lead'],[174,'side'],[180,'reveal'],[184,'nose'],[188,'front'],[196,'dash'],[200,'pursuit'],[208,'fly'],[212,'tire'],[218,'side'],[222,'reveal'],[228,'lead'],[234,'pursuit'],[240,'profile'],[250,'center'],[258,'lead'],[266,'far'],[274,'center'],[280,'front'],[286,'lamp'],[292,'far']]
const fast=[[0,'front'],[2,'rim'],[3,'tail'],[4,'nose'],[6,'slide'],[8,'quarter'],[10,'tail'],[11,'wheel'],[12,'lead'],[14,'profile'],[15,'rear'],[16,'rig'],[18,'front'],[20,'tire'],[22,'lamp'],[23,'tail'],[24,'low'],[26,'fly'],[28,'front'],[29,'rim'],[30,'side'],[32,'slide'],[34,'wheel'],[35,'lamp'],[36,'pursuit']]
export function shot(time,opts){
 if(opts.weather)return weatherTake(time,opts)
 const speed=opts.cut==='vector',second=time>=300
 const t=second?time-300:time
 const sheet=speed?fast:second?variants:tour
 const i=Math.max(0,sheet.findLastIndex(c=>c[0]<=t)),[start,rig]=sheet[i]
 const end=sheet[i+1]?.[0]??(speed?40:300),phase=(t-start)/(end-start)
 const k=lerp(phase,smooth(phase),.47),S=sin(k*PI),s=second?-1:1
 const here=speed?[7,7,7,12,62,73,83,76,61,158,71,157,130,15,144,211,212,76,72,72,194,217,218,191,222,63][i]+(t-start)*.79:t
 const motion=carState(here),m=motion.side
 const wide=m<0?1:-1
 let roll=(.005+S*.009)*s*(i%2?1:-1)
 let result={since:start+(second?300:0),until:end+(second?300:0),motion,rough:1,iris:2.75,gain:1}
 function camera(a,b,c,x,y,z,f,focalDist=null){
   result.from=[a,b,c];result.to=[x,y,z];result.focal=f;result.roll=roll
   if(focalDist)result.focus=focalDist
 }
 if(opts.angle!=null){
  const aims=[
   [[3.61,1.15,6.6],[0,.81,-.03],35],[[-3.21,.78,-5.94],[0,.765,-.48],37],
   [[5.25,.88,.25],[0,.72,0],31],[[0,1.12,8.5],[0,.84,0],44],
   [[.35,1.26,-6.05],[0,.68,-.52],41],[[1.71,1.08,3.85],[.51,.84,2.18],61],
   [[1.6,.85,-3.73],[.62,.64,-2.1],57],[[2.54,.43,2.1],[.84,.4,1.31],43],
   [[3.27,1.54,-1.62],[.76,.47,-1.56],52],[[3.95,2.54,10],[0,1.27,-1.28],42],
   [[0,1.21,-1.36],[0,1.37,-25],24],[[-2.42,.42,4.67],[0,.66,.82],29]]
  const [from,to,focal]=aims[opts.angle===-1?Math.round((t-Math.floor(t))*100):opts.angle]
  return {from,to,focal,iris:2.66,since:0,until:301,motion}
 }
 switch(rig){
   case 'rear':camera(wide*(4.04-1.72*k),1.23-.46*k,6.45-.26*k,0,.786,-.12,37+5*k);break
   case 'tail':camera(s*(1.93-1.19*k),1.04-.14*k,3.62+.22*k,.53*s,.852,2.159,58);result.iris=2;break
   case 'nose':case 'lamp':camera(s*(1.58-.83*k),.68+.06*k,-3.64-.23*k,.598*s,.686,-2.094,62);result.iris=2.26;break
   case 'quarter':camera(-wide*(3.71-1.49*k),.66+.43*k,-6.11+.33*k,0,.744,-.38,37+3*k);break
   case 'rim':case 'wheel':camera(wide*(2.55-.17*k),.48+.16*k,2.32-1.52*k,.81*wide,.426,1.32,37);result.iris=3.4;break
   case 'tire':camera(wide*2.69,.53+.24*k,-1.21-1.56*k,.78*wide,.487,-1.49,38);result.iris=3.2;break
   case 'side':camera(wide*5.07,.85+.47*S,2.67-4.82*k,.02,.74,-.12,30.2);break
   case 'profile':camera(wide*(4.98+.53*S),1.16-.38*k,-3.42+6.49*k,.04,.734,.02,31);break
   case 'rise':camera(wide*(3.42+.18*k),.94+3.37*k,6.77+4.73*k,0,.85,-1.18,41);break
   case 'reveal':camera(wide*(1.1+2.96*k),1.72-.92*k,9.32-2.52*k,0,.8,.04,41-4*k);break
   case 'pursuit':camera(wide*(2.31-.74*k),.51+.38*k,5.84+2.06*k,0,.782,.46,41+3*k);break
   case 'lead':camera(wide*(-2.63+5.41*k),1.31-.6*k,-6.67+.14*S,0,.77,-.18,41);break
   case 'front':camera(s*(-.74+1.25*k),.68+.27*k,-6.66+.21*k,0,.717,-.51,48+3.1*k);break
   case 'center':camera(.37-.95*k,1.45-.72*k,8.1-1.58*k,0,.91,-.21,43);break
   case 'rig':camera(wide*1.34,.81+.24*k,2.95,.81*wide,.757,-.9,25.8);result.focus=1.47;result.iris=4;break
   case 'fly':camera(wide*(4.83+.38*S),1.4-.87*k,7.28-13.57*k,.08,.766,.23-.3*k,29+5*(1-S));break
   case 'dash':camera(.12,1.18,-.92,.15,1.06,-28,25);result.focus=19;result.rough=.25;result.iris=5.6;break
   case 'long':camera(-wide*(1.83+1.19*k),1.12+.33*k,16.9-7.81*k,0,.95,-.42,68-16*k);break
   case 'far':camera(wide*3.6,.85+1.61*k,7.95+8.11*k,0,.88,-.67,43);break
   case 'end':camera(-4.15+.27*k,1.21+.14*k,6.84+2*k,0,.8,.11,38);break
   case 'slide':camera(wide*(.31+4.59*k),.44+.71*k,7-3.7*k,0,.748,.27,34);break
   case 'low':camera(.03,.27+.47*k,-5.4-k,0,.789,-.3,35);break
   default:throw Error(rig)
 }
 if(speed){
   result.roll=roll*3+(i%2?1:-1)*.094*S
   result.focal*=1.018+.044*Math.exp(-phase*10)
   if(opts.w<opts.h){
     const q=['tail','lamp','wheel','rim','tire','nose'].includes(rig)?1.68:1.52
     result.focal/=q
     if(['side','fly','profile','rig'].includes(rig))result.focal*=.78
   }
 }else if(!second)result.fade=ease(-.39,.43,t)*(1-ease(297.8,300,t))
 return result
}
