import test from 'node:test';
import assert from 'node:assert/strict';
import {snapshot,render} from './strict-report.mjs';

const events = [60,64,60,64].map((midi,i)=>({
  midi,sequence:i+1,time_s:i*.08,velocity_0_127:i<2?45:0,type:i<2?'key_on':'key_off'
}));
const status = {run:2,phase:'complete',result:'PASS',frames:154,frame_seq:310,event_count:4,sim_time:1};
const read = patch => snapshot(async path => {
  if (path === '/status') return status;
  assert.equal(path,'/av?run=2&after=0&frame=310');
  return {...status, events, ...patch};
});

test('pair simultaneous keys by MIDI, using frame cursor and measured times',async()=>{
  const a = await read();
  assert.deepEqual(a.rows.map(r=>Math.round(1000*(r.off-r.on))),[160,160]);
  assert.match(render(a),/C4/);
  assert.doesNotMatch(render(a),/<strong>/);
});
test('reject changed run, incomplete, duplicated or invalid samples',async()=>{
  for(const patch of [{run:3},{events:events.slice(1)},{events:events.with(2,events[1])},
    {events:events.with(2,{...events[2],time_s:-1})},{error:'renderer stopped'}])
    await assert.rejects(read(patch),/inconsistent/);
});
test('retain failed trials and unpaired events',async()=>{
  const a = await snapshot(async()=>({...status,result:'FAIL',events:events.with(2,{...events[2],midi:61})}));
  assert.match(render(a),/Evaluator FAIL/);
  assert.equal(render(a).match(/Unpaired/g).length,2);
});
test('never request telemetry during setup',async()=>{
  await assert.rejects(snapshot(async path=>{
    assert.equal(path,'/status');
    return {...status,phase:'setup'};
  }),/completed run/);
});
