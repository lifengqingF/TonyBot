export const settings={friction:.8,mass:.1,radius:.030,offsetX:0,offsetY:0,drive:.016,dt:.002};
const pad=.0058, L1=.049,L2=.038;
const nums=(...a)=>a.join(" ");
export function xml(params={}){
 const p={...settings,...params}; const fingers=[];
 for(let i=0;i<4;i++){
  const side=i<2?-1:1,y=i%2===0?-.019:.019;
  fingers.push(`<body name="prox${i}" pos="${nums(side*.047,y,0)}" euler="0 ${-side*.30} 0">
    <joint name="j${i}a" type="hinge" axis="0 ${side} 0" range="0 1.37" stiffness=".035" damping=".0022" armature=".000035"/>
    <geom name="pad${i}a" type="capsule" fromto="0 0 -.008 0 0 -.043" size="${pad}" mass=".018" rgba=".65 .80 .83 1"/>
    <site name="root${i}" pos="0 0 0" size=".001"/>
    <body name="dist${i}" pos="0 0 -${L1}" euler="0 ${-side*.16} 0">
     <joint name="j${i}b" type="hinge" axis="0 ${side} 0" range="0 1.25" stiffness=".092" damping=".0017" armature=".00002"/>
     <geom name="pad${i}b" type="capsule" fromto="0 0 -.004 0 0 -.033" size="${pad}" mass=".014" rgba=".78 .88 .90 1"/>
     <site name="tip${i}" pos="0 0 -${L2}" size=".001"/>
    </body>
   </body>`);
 }
 const tendon=Array.from({length:4},(_,i)=>`<joint joint="j${i}a" coef=".002"/><joint joint="j${i}b" coef=".0015"/>`).join("");
 return `<mujoco model="openhand-model-t-flexure-pilot">
 <compiler angle="radian" autolimits="true"/>
 <option timestep="${p.dt}" gravity="0 0 -9.81" integrator="implicitfast" cone="elliptic" solver="Newton" iterations="80" tolerance="1e-10"/>
 <default>
   <geom condim="3" friction="${p.friction} .0002 .0001" solref=".008 1" solimp=".94 .99 .001"/>
 </default>
 <worldbody>
  <geom name="floor" type="plane" size=".3 .3 .02" rgba=".28 .34 .39 1" friction=".90 .001 .0001" priority="2"/>
  <body name="palm" pos="0 0 .120" gravcomp="1">
   <joint name="stage_z" type="slide" axis="0 0 1" range="-.008 .11" damping="18"/>
   <geom name="palmplate" type="cylinder" pos="0 0 .012" size=".051 .010" mass=".42" rgba=".29 .45 .50 1"/>
   <geom name="upperplate" type="cylinder" pos="0 0 .066" size=".051 .006" mass=".07" rgba=".38 .53 .58 1" contype="0" conaffinity="0"/>
   ${fingers.join("")}
  </body>
  ${p.noObject?"":`<body name="object" pos="${p.offsetX} ${p.offsetY} .037">
   <freejoint name="object_free"/>
   <geom name="cylinder" type="cylinder" size="${p.radius} .037" mass="${p.mass}" rgba=".24 .55 .90 1"/>
  </body>`}
 </worldbody>
 <tendon><fixed name="ideal_two_stage_differential">${tendon}</fixed></tendon>
 <actuator>
  <position name="external_lift_stage" joint="stage_z" kp="4500" kv="110" ctrlrange="0 .095" forcerange="-80 80"/>
  <motor name="one_grasp_motor" tendon="ideal_two_stage_differential" gear="1" ctrlrange="0 72"/>
 </actuator>
 </mujoco>`;
}
export const smooth=x=>{x=Math.max(0,Math.min(1,x));return x*x*(3-2*x)};
export function schedule(t,p){
 return {stage:.08*smooth((t-1.7)/1.3),drive:p.drive*smooth((t-.25)/1.2),phase:t<.25?"settle":t<1.7?"close":t<3?"lift":t<3.4?"stabilize":t<5.4?"hold":"complete"};
}
export function createSim(M,params={}){
 const p={...settings,...params},model=M.MjModel.from_xml_string(xml(p)),data=new M.MjData(model);
 const ids={};const lookup=(kind,name)=>M.mj_name2id(model,M.mjtObj[kind].value,name);
 ids.palm=lookup("mjOBJ_BODY","palm");ids.object=p.noObject?-1:lookup("mjOBJ_BODY","object");ids.objGeom=p.noObject?-1:lookup("mjOBJ_GEOM","cylinder");ids.floor=lookup("mjOBJ_GEOM","floor");
 ids.fingers=Array.from({length:4},(_,i)=>({a:lookup("mjOBJ_BODY","prox"+i),b:lookup("mjOBJ_BODY","dist"+i),tip:lookup("mjOBJ_SITE","tip"+i),ga:lookup("mjOBJ_GEOM","pad"+i+"a"),gb:lookup("mjOBJ_GEOM","pad"+i+"b"),ja:lookup("mjOBJ_JOINT","j"+i+"a"),jb:lookup("mjOBJ_JOINT","j"+i+"b")}));
 const buffer=new M.DoubleBuffer(6);
 M.mj_forward(model,data);
 let t=0,command=schedule(0,p),tension=0,baseRel=null,holdRel=null,holdMax=0,minClear=Infinity,holdGround=false,contactHistory=0,peak=0;
 const v3=(a,i)=>Array.from(a.slice(3*i,3*i+3)),v9=(a,i)=>Array.from(a.slice(9*i,9*i+9));
 const getContacts=()=>{
  let cs=[],normal=0,floorForce=0;let contacts=data.contact;
  try{for(let j=0;j<contacts.size();j++){
   const c=contacts.get(j);if(!c)continue;
   try{
    const a=c.geom1,b=c.geom2,other=a===ids.objGeom?b:b===ids.objGeom?a:-1;
    if(other<0)continue;
    M.mj_contactForce(model,data,j,buffer);
    const force=Array.from(buffer.GetView()),N=Math.max(0,force[0]);
    if(N<.0001)continue;
    if(other===ids.floor){floorForce+=N;continue;}
    let i=ids.fingers.findIndex(f=>f.ga===other||f.gb===other);
    if(i>=0){normal+=N;cs.push({finger:i,segment:ids.fingers[i].ga===other?0:1,pos:Array.from(c.pos),normal:N,tangent:Math.hypot(force[1],force[2])});}
   }finally{c.delete()}
  }}finally{contacts.delete()}
  return {cs,normal,floorForce};
 };
 function sample(){
  const palm=v3(data.xpos,ids.palm),object=p.noObject?null:v3(data.xpos,ids.object),rotation=p.noObject?null:v9(data.xmat,ids.object),rel=object?object.map((v,i)=>v-palm[i]):null;
  const fingers=ids.fingers.map(f=>{let q=[data.qpos[model.jnt_qposadr[f.ja]],data.qpos[model.jnt_qposadr[f.jb]]];return {points:[v3(data.xpos,f.a),v3(data.xpos,f.b),v3(data.site_xpos,f.tip)],q,travel:8*q[0]+6*q[1]}});
  let contact=getContacts();let clearance=object?object[2]-(Math.abs(rotation[8])*.037+p.radius*Math.hypot(rotation[6],rotation[7])):null;
  const slip=baseRel&&rel?Math.hypot(...rel.map((v,i)=>v-baseRel[i])):null;
  const holdShift=holdRel&&rel?Math.hypot(...rel.map((v,i)=>v-holdRel[i])):null;
  return {t,phase:command.phase,drive:command.drive,stage:command.stage,tension,palm,object,rotation,rel,clearance,slip,holdShift,fingers,contact,holdMax,minClear,holdGround,peak,contactHistory,verdict:t>=5.4-1e-8?(p.noObject?"empty":(!holdGround&&minClear>.008&&holdMax<.003&&slip<.015?"held":"notHeld")):"running"};
 }
 function step(){
   command=schedule(t,p);
   // Tendon coordinate is the average of the four moment-arm-weighted branch displacements.
   // One tensile generalized force is distributed to all eight joints by the fixed tendon Jacobian.
   const len=data.ten_length[0];tension=Math.max(0,Math.min(18,1200*(command.drive-len)));
   data.ctrl[0]=command.stage;data.ctrl[1]=4*tension;
   M.mj_step(model,data);t=data.time;
   if(!p.noObject){
    const rel=v3(data.xpos,ids.object).map((v,i)=>v-data.xpos[3*ids.palm+i]);
    if(t>=1.7&&!baseRel)baseRel=rel;
    if(t>=3.4-1e-8){if(!holdRel)holdRel=rel;holdMax=Math.max(holdMax,Math.hypot(...rel.map((v,i)=>v-holdRel[i])));const pos=v3(data.xpos,ids.object),mat=v9(data.xmat,ids.object);minClear=Math.min(minClear,pos[2]-(Math.abs(mat[8])*.037+p.radius*Math.hypot(mat[6],mat[7])));}
   }
 }
 function observe(){
  const r=sample();
  if(!p.noObject){contactHistory=Math.max(contactHistory,new Set(r.contact.cs.map(c=>c.finger)).size);peak=Math.max(peak,r.contact.normal);if(t>=3.4-1e-8&&r.contact.floorForce>.02)holdGround=true;}
  return {...r,holdGround,peak,contactHistory,verdict:t>=5.4-1e-8?(p.noObject?"empty":(!holdGround&&minClear>.008&&holdMax<.003&&r.slip<.015?"held":"notHeld")):"running"};
 }
 return {p,model,data,ids,step,sample:observe,close(){buffer.delete();data.delete();model.delete();}};
}
