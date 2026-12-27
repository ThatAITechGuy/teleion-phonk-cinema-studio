// Original long-hood, short-deck drift coupe. Measurements in metres, Y up.
import * as THREE from 'three';
import { RoundedBoxGeometry } from 'three/addons/geometries/RoundedBoxGeometry.js';
import { mergeGeometries } from 'three/addons/utils/BufferGeometryUtils.js';
import { createPlateAssembly } from './continuous/plate_gen.js';

export function createCar(rival=false, plateOpts=null) {
  const root = new THREE.Group();
  root.name = 'T09 • Touring';
  const V = (x,y,z) => new THREE.Vector3(x,y,z), pi = Math.PI;
  const {sin,cos,abs,sqrt,pow,max,min} = Math;
  const metal = (color,metalness,roughness,envMapIntensity=1) =>
    new THREE.MeshStandardMaterial({color,metalness,roughness,envMapIntensity, side:THREE.DoubleSide});
  const lit = (r,g,b) => new THREE.MeshBasicMaterial({
    color:new THREE.Color().setRGB(r,g,b), side:THREE.DoubleSide
  });
  const paint = metal(rival?0xe27817:0x636976,.74,.19,1.25);
  const lacquer = metal(0x161822,.62,.21);
  const glass = metal(0x09121c,.58,.095,.85);
  const alloy = metal(0xc0b9ae,.84,.22,1.35);
  const steel = metal(0x676569,.68,.42);
  const plastic = metal(0x17171a,.18,.42);
  const rubber = metal(0x111215,.03,.61);
  const black = metal(0x040509,.02,.85,.2);
  const red = metal(0xb5091d,.35,.21);
  const lens = metal(0x7c0113,.35,.2);
  lens.emissive.setRGB(.22,.001,.002);
  const ring = lit(4,.014,.04), filament = lit(9,.22,.15);
  const led = lit(3.2,5.4,8), amber = lit(2.5,.48,.022);
  const fixed = new Map();
  // Bake static parts once. Each batch shares a shader, material and render state.
  function place(m,g,x=0,y=0,z=0,rx=0,ry=0,rz=0) {
    if(g.index) g=g.toNonIndexed();
    if(!g.attributes.uv) g.setAttribute('uv',new THREE.BufferAttribute(new Float32Array(2*g.attributes.position.count),2));
    if(rx||ry||rz) g.applyQuaternion(new THREE.Quaternion().setFromEuler(new THREE.Euler(rx,ry,rz)));
    g.translate(x,y,z);
    if(!fixed.has(m)) fixed.set(m,[]);
    fixed.get(m).push(g);
  }
  function bake(parent) {
    fixed.forEach((list,m)=>{
      const geo=mergeGeometries(list);
      parent.add(new THREE.Mesh(geo,m));
      list.forEach(g=>g.dispose());
    });
    fixed.clear();
  }
  function box(m,x,y,z,w,h,d,r=0,rx=0,ry=0,rz=0) {
    place(m,r ? new RoundedBoxGeometry(w,h,d,1,r) : new THREE.BoxGeometry(w,h,d),x,y,z,rx,ry,rz);
  }
  function pipe(m,points,r,segments=points.length*2,radial=6) {
    const line = points.length===2 ? new THREE.LineCurve3(...points) : new THREE.CatmullRomCurve3(points);
    place(m,new THREE.TubeGeometry(line,segments,r,radial,false));
  }
  function sheet(m,cols,rows,fn) {
    const g = new THREE.BufferGeometry(), vertices=[], faces=[];
    for(let j=0;j<=rows;j++) for(let i=0;i<=cols;i++) {
      vertices.push(...fn(i/cols,j/rows).toArray());
      if(i && j) {
        const a=j*(cols+1)+i;
        faces.push(a-cols-2,a-1,a,a,a-cols-1,a-cols-2);
      }
    }
    g.setAttribute('position',new THREE.Float32BufferAttribute(vertices,3));
    g.setIndex(faces);
    g.computeVertexNormals();
    place(m,g);
  }
  function samples(n,f) { return Array.from({length:n+1},(_,i)=>f(i/n)); }
  function curve(p,z) {
    for(let i=1;i<p.length;i++) if(z<=p[i][0]){
      const [a,b]=p[i-1],[c,d]=p[i],t=max(0,(z-a)/(c-a));
      const slope=(j,k)=>(p[k][1]-p[j][1])/(p[k][0]-p[j][0]);
      const s0=slope(max(i-2,0),i), s1=slope(i-1,min(p.length-1,i+1));
      return b+(d-b)*t*t*(3-2*t)+(c-a)*t*(1-t)*((1-t)*s0-t*s1);
    }
    return p.at(-1)[1];
  }
  const shoulder=z=>curve([[-2.29,.705],[-1.93,.797],[-1.42,.842],[-.85,.859],[.28,.872],[1.36,.942],[2.29,.922]],z);
  const bulge=z=>Math.exp(-(((abs(z)-1.4)/.5)**2));
  const width=z=>.901+.078*bulge(z)-.048*pow(abs(z)/2.29,10);
  function arch(z) {
    const d=abs(abs(z)-1.4);
    if(d<=.391) return .344+sqrt(.391**2-d**2);
    return max(.146,.344-5.6*(d-.391));
  }
  function side(s,z,y) {
    const f=(shoulder(z)-y);
    return V(s*(width(z)-.045*Math.exp(-((f/.087)**2))-.036*pow(max(0,f),2)-.026*Math.exp(-(((f-.34)/.15)**2))*(1-bulge(z))),y,z);
  }
  function hood(x,z) {
    const u=abs(x)/(.955*width(z));
    return shoulder(z)+.037*(1-u**6)+.015*Math.exp(-(((u-.78)/.12)**2))*bulge(z);
  }
  // Loft body with actual wheel openings, flared arch returns and swept shut lines.
  sheet(paint,34,42,(u,v)=>{
    const z=4.58*v-2.29,x=(2*u-1)*(width(z)-.045);
    return V(x,hood(x,z),z);
  });
  for(const s of [-1,1]) {
    const stations=[-2.29,-1.827,-1.791,-1.009,-.973,.973,1.009,1.791,1.827,2.29];
    for(let k=1;k<stations.length;k++) {
      const z0=stations[k-1],z1=stations[k];
      const round=k===3||k===7;
      sheet(paint,round?36:Math.ceil(14*(z1-z0)),14,(u,v)=>{
        const z=z0+(z1-z0)*(round?.5-.5*cos(u*pi):u);
        return side(s,z,shoulder(z)+(arch(z)-shoulder(z))*v);
      });
    }
    for(const c of [-1.4,1.4]) {
      const archPoint=(u,r,offset)=>{
        const a=u*pi,z=c+r*cos(a),y=.344+r*sin(a);
        const p=side(s,z,y);
        p.x+=offset*s;
        return p;
      };
      sheet(paint,36,5,(u,v)=>archPoint(u,.391+v*.052,.017*cos(v*pi*.5)));
      sheet(plastic,36,2,(u,v)=>archPoint(u,.391,.017-v*.31));
      pipe(lacquer,samples(28,u=>archPoint(u,.393,.018)),.006);
      for(let i=1;i<8;i++) {
        const p=archPoint(i/8,.419,.014);
        place(steel,new THREE.CylinderGeometry(.008,.008,.004,6),p.x,p.y,p.z,0,0,pi/2);
      }
    }
    const seam=(y,z)=>side(s,z,y).add(V(s*.003,0,0));
    pipe(lacquer,[
      ...samples(12,u=>seam(.86-.61*u,-.858-.027*sin(pi*u))),
      ...samples(12,u=>seam(.236,-.811+1.35*u)),
      ...samples(12,u=>seam(.249+.625*u,.577+.157*u))
    ],.005,62);
    // Recessed rear brake cooling duct ahead of the quarter panel.
    function vent(u,v) {
      const z=.664+.26*u+.118*v*(1-u),y=.235+.161*v+.028*u;
      return side(s,z,y).add(V(s*.004,0,0));
    }
    sheet(plastic,8,8,vent);
    for(let i=1;i<4;i++) pipe(lacquer,samples(5,u=>vent(u,i/4)),.012,7);
    // Bumper corner returns, carbon extensions and side body swage.
    for(const end of [-1,1]) {
      const skirt=(u,v)=>side(s,end*(1.832+.458*u),.116+.089*v).add(V(s*.017,0,0));
      sheet(lacquer,10,4,skirt);
      sheet(lacquer,10,1,(u,v)=>skirt(u,0).add(V(-s*v*.185,0,0)));
      pipe(paint,samples(8,u=>skirt(u,1)),.01,12);
      pipe(lacquer,samples(8,u=>seam(.577,end*(1.756+.52*u))),.005,12);
    }
    pipe(lacquer,samples(32,u=>{const z=4.52*u-2.26;return seam(shoulder(z)-.075,z)}),.004);
    box(lacquer,s*.898,.766,.53,.032,.052,.19,.015);
    box(paint,s*.916,.778,.53,.019,.02,.155,.008);
    box(paint,s*.898,.18,0,.118,.092,1.99,.022);
    box(lacquer,s*.899,.117,0,.16,.049,2.02,.014);
    box(red,s*.969,.145,0,.012,.012,1.93);
    box(amber,s*.92,.676,-.822,.016,.025,.076,.008);
    pipe(lacquer,samples(13,u=>{
      const z=-2.28+u*1.5,x=s*(.63+.081*u);
      return V(x,hood(x,z)+.002,z);
    }),.005);
    for(let i=0;i<6;i++){
      const z=-1.57+i*.067;
      box(lacquer,s*.404,hood(.404,z)+.004,z,.237,.014,.046,.006,-.039,s*.1);
    }
  }
  box(black,0,.308,0,1.403,.4,4.32,.06);
  // One continuous glasshouse, with compound curved windscreens, braces and seals.
  const top=v=>curve([[0,.898],[.063,.951],[.307,1.257],[.415,1.306],[.59,1.313],[.68,1.278],[.937,1.013],[1,.971]],v);
  function cabin(s,u,v) {
    const z=-.99+2.64*v,base=shoulder(z)+.021;
    const f=top(v)-base,w=.808-.39*f;
    if(u<=1) return V(s*u*w,top(v)-min(f*.41,.043)*u**2,z+(.5-v)*u*u*.118);
    const q=u-1;
    return V(s*(w+(.813-w)*q+.013*sin(q*pi)),base+(f-min(f*.41,.043))*(1-q),z+(.5-v)*.118*(1-q));
  }
  for(const s of [-1,1]){
    for(const [a,b,m] of [[0,.039,paint],[.039,.331,glass],[.331,.674,paint],[.674,.958,glass],[.958,1,paint]])
      sheet(m,10,10,(u,v)=>cabin(s,u,a+(b-a)*v));
    for(const [a,b,m] of [[0,.069,paint],[.069,.616,glass],[.616,.647,lacquer],[.647,.882,glass],[.882,1,paint]])
      sheet(m,5,15,(u,v)=>cabin(s,1+u,a+(b-a)*v));
    for(const v of [.039,.331,.674,.958])
      pipe(lacquer,samples(8,u=>cabin(s,u,v)),.009);
    pipe(lacquer,samples(28,v=>cabin(s,2,v)),.018);
    pipe(paint,samples(28,v=>cabin(s,1,v)),.024);
    pipe(paint,[cabin(s,1,.326),cabin(s,1.48,.204),cabin(s,2,.077)],.026);
    // Triangular sail panels.
    sheet(paint,8,12,(u,v)=>cabin(s,1+v,.676+.219*v+u*(.986-.676-.219*v)));
    pipe(lacquer,samples(12,v=>cabin(s,1+v,.677+.222*v)),.016);
    pipe(plastic,[V(s*.795,.919,-.60),V(s*.967,.981,-.56)],.028);
    box(paint,s*.979,1.004,-.56,.198,.098,.129,.045,0,s*-.20);
    box(glass,s*.979,1.008,-.5,.168,.072,.015,.007,0,s*-.20);
  }
  // Rear fascia and rear aero. Recessed black garnish with concentric LED rings.
  box(paint,0,.545,2.157,1.751,.791,.262,.076);
  box(lacquer,0,.747,2.276,1.727,.262,.046,.021);
  box(paint,0,.938,2.19,1.714,.058,.212,.027);
  box(lacquer,0,.18,2.189,1.78,.143,.214,.039);
  box(black,0,.283,2.273,1.508,.188,.052,.025);
  box(lacquer,0,.469,2.284,.518,.215,.022,.01);
  for(const s of [-1,1]) {
    for(const x of [.515,.752]) {
      const rad=x<.6?.096:.089;
      place(lens,new THREE.CylinderGeometry(rad+.015,rad+.015,.025,40),s*x,.747,2.303,pi/2);
      place(ring,new THREE.TorusGeometry(rad,.014,8,48),s*x,.747,2.315);
      place(filament,new THREE.TorusGeometry(rad,.006,6,48),s*x,.747,2.324);
      place(lacquer,new THREE.CylinderGeometry(rad*.64,rad*.65,.018,28),s*x,.747,2.314,pi/2);
      place(lens,new THREE.TorusGeometry(rad*.51,.006,6,32),s*x,.747,2.323);
      box(x<.6?steel:amber,s*x,.591,2.288,.152,.021,.014);
    }
    box(red,s*.74,.435,2.298,.158,.022,.014);
    place(alloy,new THREE.CylinderGeometry(.087,.084,.195,28),s*.616,.252,2.258,pi/2);
    place(black,new THREE.CylinderGeometry(.076,.076,.007,28),s*.616,.252,2.356,pi/2);
    for(let i=0;i<3;i++) box(plastic,s*(.074+i*.134),.158,2.188,.018,.169,.377,.007,-.13);
    box(lacquer,s*.613,1.067,2.111,.041,.246,.118,.015,.29);
    box(alloy,s*.613,.962,2.076,.086,.027,.209,.01);
    box(lacquer,s*.967,1.184,2.138,.025,.143,.359,.012,-.122);
    box(red,s*.981,1.192,2.138,.004,.011,.337,0,-.122);
    box(alloy,s*.025,.739,2.308,.067,.017,.016,.004,0,0,s*.78);
    box(plastic,s*.743,.435,2.287,.192,.051,.018,.008);
    box(lacquer,s*.446,.465,2.281,.31,.126,.027,.013);
    for(let i=0;i<3;i++) box(plastic,s*.446,.424+.039*i,2.303,.291,.012,.017);
    box(lacquer,s*.239,.555,2.298,.017,.019,.01);
  }
  box(lacquer,0,1.185,2.149,1.951,.047,.289,.023,-.115);
  box(paint,0,1.212,2.283,1.948,.022,.024,.01);
  box(ring,0,1.185,2.295,.568,.012,.01);
  // Authentic embossed stamped aluminum plate with 3D bezel, bolts & PBR maps.
  if(typeof document!=='undefined') {
    const cfg=plateOpts||{
      style:'us',
      header:'TOURING',
      number:rival?'09-02':'09-01',
      footer:'NIGHT RELAY • CLASS 09',
      monthTag:'DEC',
      yearTag:'26',
      widthM:0.360,
      heightM:0.180,
      emissive:0x4a505c,
      emissiveIntensity:0.26,
      seed:rival?902:901
    };
    const plateAssembly=createPlateAssembly(cfg);
    plateAssembly.frame.position.set(0,0.469,2.294);
    root.add(plateAssembly.frame);
  }
  // Front apertures, projector lamps, twin intercooler ducts and splitter.
  box(paint,0,.425,-2.174,1.755,.59,.235,.079);
  box(lacquer,0,.579,-2.283,1.68,.169,.039,.018);
  box(black,0,.327,-2.285,.891,.22,.067,.033);
  for(let i=0;i<7;i++) box(steel,0,.245+i*.026,-2.32,.82,.007,.012);
  box(lacquer,0,.126,-2.11,1.836,.058,.46,.026);
  for(const s of [-1,1]) {
    box(paint,s*.402,.577,-2.294,.054,.168,.041,.018,0,0,s*.255);
    box(black,s*.66,.319,-2.282,.285,.166,.061,.028);
    box(led,s*.657,.525,-2.312,.332,.015,.019,.007);
    box(amber,s*.82,.58,-2.308,.021,.096,.014);
    for(const x of [.545,.692]){
      place(alloy,new THREE.CylinderGeometry(.053,.055,.024,24),s*x,.593,-2.307,pi/2);
      place(led,new THREE.CylinderGeometry(.041,.041,.03,24),s*x,.593,-2.311,pi/2);
    }
  }
  bake(root);

  // Lathe a rounded tire with three circumferential grooves. Axis along +X.
  function revolve(m,profile) {
    const path=profile.map(([x,r])=>new THREE.Vector2(r,x));
    place(m,new THREE.LatheGeometry(path,48),0,0,0,0,0,-pi/2);
  }
  const wheel=new THREE.Group();
  revolve(rubber,[
    [-.135,.24],[-.146,.269],[-.142,.302],[-.127,.331],[-.107,.342],
    [-.079,.344],[-.077,.335],[-.068,.335],[-.066,.344],
    [-.006,.344],[-.004,.335],[.004,.335],[.006,.344],
    [.066,.344],[.068,.335],[.077,.335],[.079,.344],
    [.107,.342],[.127,.331],[.142,.302],[.146,.269],[.135,.24]
  ]);
  revolve(alloy,[[.07,.226],[.133,.228],[.144,.233],[.144,.244],[.133,.248],[.087,.244]]);
  revolve(plastic,[[-.132,.251],[-.132,.225],[.072,.225],[.072,.249]]);
  revolve(steel,[[.028,.043],[.028,.189],[.049,.189],[.049,.043]]);
  revolve(plastic,[[.049,.064],[.061,.071],[.061,.102],[.049,.111]]);
  for(let i=0;i<20;i++){
    const a=i*.1*pi;
    place(plastic,new THREE.CylinderGeometry(.006,.006,.002,5),.05,.166*sin(a),.166*cos(a),0,0,pi/2);
  }
  revolve(lacquer,[[.145,.264],[.148,.266],[.145,.27]]);
  for(let i=0;i<5;i++) {
    const a=2*pi*i/5;
    for(const off of [-1,1]){
      const ang=a+off*.093;
      const p=V(.081,.046*sin(a),.046*cos(a)),q=V(.127,.233*sin(ang),.233*cos(ang));
      const g=new THREE.BoxGeometry(.027,.025,p.distanceTo(q));
      g.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0,0,1),q.clone().sub(p).normalize()));
      place(alloy,g,...p.lerp(q,.5).toArray());
    }
    place(lacquer,new THREE.CylinderGeometry(.009,.009,.015,6),.113,.042*sin(a),.042*cos(a),0,0,pi/2);
  }
  place(alloy,new THREE.CylinderGeometry(.064,.064,.048,24),.079,0,0,0,0,pi/2);
  place(lacquer,new THREE.CylinderGeometry(.029,.029,.02,24),.106,0,0,0,0,pi/2);
  bake(wheel);
  const wheels=[];
  for(const s of [-1,1]) for(const z of [-1.4,1.4]) {
    const carrier=new THREE.Group();
    carrier.position.set(s*.833,.344,z);
    carrier.rotation.order='YXZ';
    carrier.rotation.z=s*.043;
    const rim=wheel.clone();
    rim.rotation.order='XYZ';
    rim.rotation.y=s>0?0:pi;
    carrier.add(rim);
    const caliper=new THREE.Mesh(new RoundedBoxGeometry(.057,.157,.065,1,.016),red);
    caliper.position.set(s*.064,0,.164);
    carrier.add(caliper);
    root.add(carrier);
    wheels.push({carrier,rim,front:z<0});
  }
  function update(t,speed=0,steer=0,brake=0) {
    for(const {carrier,rim,front} of wheels) {
      carrier.rotation.y=front?steer:0;
      rim.rotation.x=-(t*speed)/.344;
    }
    ring.color.setRGB(4+6*brake,.014+.072*brake,.04);
    filament.color.setRGB(9+6*brake,.22+.42*brake,.15+.11*brake);
  }
  return {root,update};
}
