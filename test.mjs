import assert from 'node:assert/strict';
import loadMujoco from './dist/vendor/mujoco.js';
import {createSim,settings} from './dist/physics.mjs';
const M=await loadMujoco();
function run(params){
 const s=createSim(M,params),n=Math.round(5.4/s.p.dt),skip=Math.round(.02/s.p.dt);
 // Exactly one grasp actuator and one independent external stage actuator.
 assert.equal(s.model.nu,2);
 assert.equal(s.model.ntendon,1);
 let maxAsym=0,peakObjHeight=0,peakN=0;
 for(let i=0;i<n;i++){
   s.step();
   if((i+1)%skip===0||i===n-1){const a=s.sample();
    assert(Number.isFinite(a.palm[2]));assert(a.tension>=0&&a.tension<=18.00001);
    assert(a.fingers.every(f=>f.q.every(Number.isFinite)));
    maxAsym=Math.max(maxAsym,Math.max(...a.fingers.map(f=>f.travel))-Math.min(...a.fingers.map(f=>f.travel)));
    if(a.clearance!=null)peakObjHeight=Math.max(peakObjHeight,a.clearance);peakN=Math.max(peakN,a.contact.normal);
   }
 }
 const r=s.sample();s.close();
 console.log(JSON.stringify({params,verdict:r.verdict,final_clearance_mm:r.clearance==null?null:r.clearance*1000,hold_drift_mm:r.holdMax*1000,total_relative_shift_mm:r.slip==null?null:r.slip*1000,floor_supported:r.holdGround,peak_N:peakN,branch_spread_mm:maxAsym}));
 return {...r,maxAsym,peakObjHeight,peakN};
}
let low=run({friction:.08}),high=run({friction:.8}),lowFine=run({friction:.08,dt:.001}),highFine=run({friction:.8,dt:.001}),off=run({friction:.8,offsetX:.008,offsetY:.004}),empty=run({noObject:true});
assert.equal(low.verdict,"notHeld");assert(low.holdGround&&low.peakObjHeight<.003&&low.contactHistory===4);
assert.equal(high.verdict,"held");assert(high.minClear>.07&&high.holdMax<.003&&!high.holdGround&&high.contactHistory===4);
assert.equal(lowFine.verdict,low.verdict);assert.equal(highFine.verdict,high.verdict);
assert(Math.abs(highFine.clearance-high.clearance)<.0001);assert(Math.abs(highFine.holdMax-high.holdMax)<.0001);
assert(off.maxAsym>1);assert.equal(empty.verdict,"empty");assert.equal(empty.contactHistory,0);
for(let p of [
 {friction:.01,mass:.5,radius:.034,offsetX:.01,offsetY:.006,drive:.007},
 {friction:1.2,mass:.05,radius:.024,offsetX:-.01,offsetY:-.006,drive:.020},
 {friction:.35,mass:.25,radius:.032,offsetX:.01,offsetY:-.006,drive:.020},
 {friction:.8,mass:.5,radius:.024,drive:.007}
])run(p);
console.log("PASS: low/high default outcomes, half-step convergence, empty and asymmetric controls, four additional boundary scenarios.");
