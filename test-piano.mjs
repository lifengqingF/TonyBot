import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import loadMujoco from './dist/vendor/mujoco.js';
const M=await loadMujoco();
const folder = 'training/artifacts/piano-dev/';
const G=9.81;
const depth=(k,q)=>k.lever_m*Math.sin(q)+k.point_z_m*(1-Math.cos(q));
for(const profile of ['piano_88','piano_local_13','piano_local_13_5probes']){
 const geo=JSON.parse(readFileSync(folder+profile+'_geometry.json','utf-8'));
 const model=M.MjModel.from_xml_string(readFileSync(folder+profile+'.xml','utf-8'));
 const data=new M.MjData(model);
 assert.equal(model.nv,geo.nv);
 assert.equal(model.nq,geo.nq);
 for(const k of geo.keys){
    const id=M.mj_name2id(model,M.mjtObj.mjOBJ_JOINT.value,k.joint_name);
    assert.equal(id,k.joint_id);
    assert.equal(model.jnt_qposadr[id],k.qpos_address);
    assert.equal(model.jnt_dofadr[id],k.dof_address);
 }
 M.mj_forward(model,data);
 const k=geo.keys.find(x=>x.midi===60);
 // Direct calibration force at reference point, with exact rotated lever arm.
 const step=(n,force)=>{
  for(let i=0;i<n;i++){
   data.qfrc_applied.fill(0);
   const q=data.qpos[k.qpos_address];
   data.qfrc_applied[k.dof_address]=force*(k.lever_m*Math.cos(q)+k.point_z_m*Math.sin(q));
   M.mj_step(model,data);
  }
  return depth(k,data.qpos[k.qpos_address])*1000;
 };
 step(120,0);
 const sub=step(800,49/1000*G);
 const down=step(800,51/1000*G);
 const held=step(500,26/1000*G);
 const up=step(800,24/1000*G);
 // Other unpressed keys remain near initial rest, including full 88.
 assert(Math.abs(sub)<.1);
 assert(Math.abs(down-10)<.1);
 assert(held>9);
 assert(Math.abs(up)<.1);
 assert(geo.keys.filter(x=>x.midi!==60).every(x=>Math.abs(depth(x,data.qpos[x.qpos_address])*1000)<.1));
 console.log(JSON.stringify({profile,nv:model.nv,sub_mm:sub,down_mm:down,held_mm:held,up_mm:up}));
 if(geo.probes.length){
   const keyBy=Object.fromEntries(geo.keys.map(k=>[k.midi,k]));
   const probeBy=Object.fromEntries(geo.probes.map(p=>[p.midi,p]));
   const keyDepth=n=>depth(keyBy[n],data.qpos[keyBy[n].qpos_address])*1000;
   const probeStep=(loads,n)=>{
     for(let i=0;i<n;i++){
       data.qfrc_applied.fill(0);
       for(const [note,force] of Object.entries(loads))
         data.qfrc_applied[probeBy[note].dof_address]=force;
       M.mj_step(model,data);
     }
   };
   const contactBuffer=new M.DoubleBuffer(6);
   const contactForce=n=>{
     let total=0,contacts=data.contact;
     try{for(let j=0;j<contacts.size();j++){
       const c=contacts.get(j);
       try{
         if(keyBy[n].surface_geom_ids.includes(c.geom1)||keyBy[n].surface_geom_ids.includes(c.geom2)){
           M.mj_contactForce(model,data,j,contactBuffer);
           total+=Math.max(0,contactBuffer.GetView()[0]);
         }
       }finally{c.delete();}
     }}finally{contacts.delete();}
     return total;
   };
   probeStep({60:.72,64:.66},350);
   assert(keyDepth(60)>9.8&&keyDepth(64)>9.8);
   assert(contactForce(60)>.2&&contactForce(64)>.2);
   assert(geo.keys.filter(x=>![60,64].includes(x.midi)).every(x=>Math.abs(keyDepth(x.midi))<.1));
   console.log(JSON.stringify({physical_probes:true,p60_mm:keyDepth(60),p64_mm:keyDepth(64),
                              p60_N:contactForce(60),p64_N:contactForce(64)}));
   probeStep({64:.66},250);
   assert(Math.abs(keyDepth(60))<.1&&keyDepth(64)>9.8);
   probeStep({},400);
   assert(Math.abs(keyDepth(60))<.1&&Math.abs(keyDepth(64))<.1);
   contactBuffer.delete();
 }
 data.delete();model.delete();
}
console.log('PASS weighted piano native XML and metadata in browser WASM (88/13/13+5).');
