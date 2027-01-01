// Same physical MJCF as the native Piano model; browser applies equivalent
// vertical force at the reference press point, not a synthetic key animation.
import {createPair} from './drive2804.mjs';
export function createPianoSim(M,xml,manifest,drive=null){
 if(drive && !manifest.probes?.length)throw Error('2804 requires contact probes');
 const pairs=new Map(), telemetry=new Map();
 if(drive)for(const p of manifest.probes)pairs.set(p.midi,createPair(drive));
 const model=M.MjModel.from_xml_string(xml),data=new M.MjData(model);
 const lookup=(name)=>M.mj_name2id(model,M.mjtObj.mjOBJ_JOINT.value,name);
 const keys=manifest.keys.map(k=>{
  const id=lookup(k.joint_name??('piano_key_'+k.midi+'_hinge'));
  if(id<0)throw Error('Missing key joint '+k.midi);
  return {...k,jid:id,qpos:model.jnt_qposadr[id],dof:model.jnt_dofadr[id]};
 });
 const probes=new Map((manifest.probes??[]).map(p=>{const id=lookup(p.joint_name);return [p.midi,{...p,qpos:model.jnt_qposadr[id],dof:model.jnt_dofadr[id]}]}));
 const geomToKey=new Map();for(const k of keys)for(const g of k.surface_geom_ids??[])geomToKey.set(g,k.midi);
 const buffer=new M.DoubleBuffer(6);
 const press=manifest.params?.press_mm!=null?manifest.params.press_mm/1000:.0075;
 const release=manifest.params?.release_mm!=null?manifest.params.release_mm/1000:.003;
 let states=keys.map(k=>({midi:k.midi,name:k.name,depth_mm:0,velocity_mm_s:0,input_force_N:0,pressed:false})),events=[];
 M.mj_forward(model,data);
 function advance(forces={}){
  if(drive){
   const commands=forces;forces={};
   for(const [midi,pair] of pairs){
    const probe=probes.get(midi);
    const result=pair(Math.max(0,commands[midi]??0),data.qpos[probe.qpos],data.qvel[probe.dof],model.opt.timestep);
    telemetry.set(midi,result);
    forces[midi]=result.force_N;
   }
  }
  let applied=data.qfrc_applied;applied.fill(0);
  for(let i=0;i<keys.length;i++){
   const k=keys[i],q=data.qpos[k.qpos],f=Math.max(0,Number(forces[k.midi]??0));
   if(probes.has(k.midi))applied[probes.get(k.midi).dof]=drive?forces[k.midi]:f;else if(!probes.size)applied[k.dof]=f*(k.lever_m*Math.cos(q)+k.point_z_m*Math.sin(q));
  }
  M.mj_step(model,data);
  const contact=new Map();if(probes.size){const cs=data.contact;try{for(let i=0;i<cs.size();i++){const c=cs.get(i);try{const midi=geomToKey.get(c.geom1)??geomToKey.get(c.geom2);if(midi==null)continue;M.mj_contactForce(model,data,i,buffer);contact.set(midi,(contact.get(midi)??0)+Math.max(0,buffer.GetView()[0]));}finally{c?.delete()}}}finally{cs.delete()}}
  for(let i=0;i<keys.length;i++){
   const k=keys[i],q=data.qpos[k.qpos],w=data.qvel[k.dof];
   const depth=k.lever_m*Math.sin(q)+k.point_z_m*(1-Math.cos(q));const velocity=(k.lever_m*Math.cos(q)+k.point_z_m*Math.sin(q))*w;
   const q0=states[i];let pressed=q0.pressed;
   if(!pressed&&depth>=press){pressed=true;events.push({time_s:data.time,midi:k.midi,name:k.name,type:'note_on',depth_mm:depth*1000,velocity_mm_s:velocity*1000,input_force_N:Number(forces[k.midi]??0)});}
   if(pressed&&depth<=release){pressed=false;events.push({time_s:data.time,midi:k.midi,name:k.name,type:'note_off',depth_mm:depth*1000,velocity_mm_s:velocity*1000,input_force_N:Number(forces[k.midi]??0)});}
   states[i]={midi:k.midi,name:k.name,angle_rad:q,depth_mm:Math.max(0,depth*1000),velocity_mm_s:velocity*1000,...(drive?{drive:telemetry.get(k.midi)}:{}),input_force_N:Number(forces[k.midi]??0),contact_force_N:contact.get(k.midi)??0,probe_travel_mm:probes.has(k.midi)?data.qpos[probes.get(k.midi).qpos]*1000:null,pressed};
  }
  return states;
 }
 // Copy live MuJoCo geometry only when an observer requests a frame.
 const pads=[...probes.values()].map(p=>M.mj_name2id(model,M.mjtObj.mjOBJ_GEOM.value,p.pad_geom_name));
 function cameraFrame(){
  const item=id=>({xyz:Array.from(data.geom_xpos.subarray(id*3,id*3+3)),
   rotation:Array.from(data.geom_xmat.subarray(id*9,id*9+9)),
   size:Array.from(model.geom_size.subarray(id*3,id*3+3))});
  return {time_s:data.time,keys:keys.map((key,i)=>({white:key.white,pressed:states[i].pressed,
   midi:key.midi,parts:key.surface_geom_ids.map(item)})),pads:pads.map(item)};
 }
 return {keys,probes,drive,cameraFrame,dt:model.opt.timestep,advance,get states(){return states},get events(){return events},get time(){return data.time},nv:model.nv,
   close(){buffer.delete();data.delete();model.delete();}};
}
