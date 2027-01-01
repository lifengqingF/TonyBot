import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import load from './dist/vendor/mujoco.js';
import {createPianoSim} from './dist/piano-engine.mjs';
const M=await load();
const read=f=>readFileSync('./dist/'+f,'utf8');
const profile=JSON.parse(read('drive2804.json'));
const xml=read('piano-probes.xml'), geo=JSON.parse(read('piano-probes-geometry.json'));
for(const overrides of [{},{current_limit_A:.1,spool_radius:.015},{preload_N:0,cable_stiffness:2400,spool_radius:.015}]){
 const p={...profile,...overrides},sim=createPianoSim(M,xml,geo,p);
 const key=()=>sim.states.find(k=>k.midi===60);
 let limited=false;
 function advance(n,cmd){
  for(let i=0;i<n;i++){
   sim.advance(cmd);
   for(const m of key().drive.motors){
    assert(m.tension_N>=0 && Math.abs(m.current_A)<=p.current_limit_A+1e-9);
    assert(Math.abs(m.angle_rad)<=p.spool_limit && Number.isFinite(m.energy_J));
    limited ||= m.limited;
   }
  }
 }
 advance(200,{});
 assert.equal(sim.events.length,0);
 advance(650,{60:.85,64:.85});
 console.log(overrides,key().depth_mm,sim.events.length,key().drive.force_N);
 if(p.current_limit_A===.1){
  assert(limited && !key().pressed);
 } else {
  assert.deepEqual(sim.states.filter(k=>k.pressed).map(k=>k.midi),[60,64]);
  assert(key().drive.motors[0].temperature_C>p.ambient_C);
 }
 advance(850,{});
 console.log('release',key().depth_mm,sim.events.length);
 assert(key().depth_mm<.2 && !sim.states.some(k=>k.pressed));
 assert.equal(sim.events.length,p.current_limit_A===.1?0:4);
 sim.close();
}
