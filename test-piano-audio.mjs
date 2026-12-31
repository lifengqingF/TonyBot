import assert from 'node:assert/strict';
import fs from 'node:fs/promises';
import loadMujoco from './dist/vendor/mujoco.js';
import {createPianoSim} from './dist/piano-engine.mjs';
import {PianoAudio,midiFrequency,strikeVelocity} from './dist/piano-audio.mjs';
const starts=[],stops=[],peaks=[];
const param=()=>({value:0,setValueAtTime(){},linearRampToValueAtTime(v){peaks.push(v)},setTargetAtTime(){},cancelAndHoldAtTime(){}});
const ctx={sampleRate:48000,currentTime:0,state:'suspended',destination:{},async resume(){this.state='running'},createGain(){return {gain:param(),connect(){},disconnect(){}}},createOscillator(){return {frequency:{value:0},connect(){},disconnect(){},start(){starts.push(this.frequency.value)},stop(){stops.push(this.frequency.value)}}}};
const audio=new PianoAudio(()=>ctx);
assert.equal(midiFrequency(69),440);assert.equal(midiFrequency(72),2*midiFrequency(60));
assert.equal(strikeVelocity({velocity_mm_s:250}),64);
assert.equal(strikeVelocity({velocity_0_127:31,velocity_mm_s:500}),31);
audio.consume({type:'key_on',midi:60,velocity_mm_s:250});assert.equal(starts.length,0);
assert(await audio.enable());audio.consume({type:'key_on',midi:60,velocity_0_127:20});
const soft=peaks.at(-6);audio.consume({type:'key_off',midi:60});assert.equal(audio.voices.size,0);
audio.consume({type:'key_on',midi:60,velocity_0_127:100});
assert(peaks.at(-6)>soft);audio.disable();assert.equal(audio.voices.size,0);assert(stops.length>0);
await audio.enable();
const M=await loadMujoco();
for(const [xml,geo,f] of [['piano-model.xml','piano-geometry.json',.70],['piano-probes.xml','piano-probes-geometry.json',.85]]){
 const sim=createPianoSim(M,await fs.readFile('dist/'+xml,'utf8'),JSON.parse(await fs.readFile('dist/'+geo,'utf8')));
 let cursor=0;function run(forces,n=800){for(let i=0;i<n;i++){sim.advance(forces);while(cursor<sim.events.length)audio.consume(sim.events[cursor++]);}}
 run({60:.02});assert.equal(audio.voices.size,0);
 run({60:f,64:f});assert.equal(audio.voices.size,2);assert(audio.voices.has(60)&&audio.voices.has(64));
 run({});assert.equal(audio.voices.size,0);assert.equal(cursor,4);sim.close();
}
const data=JSON.parse(await fs.readFile('dist/piano-scale-events.json','utf8'));
const ons=[];let previous=-1;
for(const event of data.events){assert(event.time_s>=previous);previous=event.time_s;audio.consume(event);if(event.type==='key_on')ons.push(event.midi)}
assert.deepEqual(ons,[60,62,64,65,67,69,71,72]);assert.equal(audio.voices.size,0);
console.log('PASS audio mapping, velocity, mute/release, real full/probe physics events, 16 recorded independent-scale events.');
