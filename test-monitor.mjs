import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import load from './dist/vendor/mujoco.js';
import {createPianoSim} from './dist/piano-engine.mjs';

const read=name=>readFileSync('dist/'+name,'utf8');
const M=await load();
const sim=createPianoSim(M,read('piano-probes.xml'),
  JSON.parse(read('piano-probes-geometry.json')),JSON.parse(read('drive2804.json')));
const start=sim.cameraFrame();
assert.equal(start.pads.length,5);
assert.equal(start.keys.length,13);
for(let i=0;i<200;i++)sim.advance({60:.1});
assert.equal(sim.events.length,0);
for(let i=0;i<300;i++)sim.advance({60:.85});
const press=sim.cameraFrame();
assert(press.pads[0].xyz[2]<start.pads[0].xyz[2]-.009);
assert(press.keys[0].parts[0].xyz[2]<start.keys[0].parts[0].xyz[2]-.006);
assert.deepEqual(press.keys.filter(k=>k.pressed).map(k=>k.midi),[60]);
for(let i=0;i<700;i++)sim.advance();
assert.deepEqual(sim.events.map(e=>e.type),['note_on','note_off']);
assert(sim.events[0].time_s>.2 && sim.events[0].velocity_mm_s>0);
assert(sim.events[1].time_s>.5 && sim.events[1].velocity_mm_s<0);
assert(!sim.cameraFrame().keys[0].pressed && press.keys[0].pressed);
sim.close();
console.log('PASS live geometry snapshot, subthreshold silence, on/off and release');
