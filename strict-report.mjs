import { mkdir, writeFile } from 'node:fs/promises';
import { parseArgs } from 'node:util';

const origin = 'http://127.0.0.1:8766';
const count = n => Number.isSafeInteger(n) && n >= 0;
const valid = ok => { if (!ok) throw Error('Incomplete or inconsistent strict-scale telemetry'); };

export async function snapshot(get = async path => {
  const response = await fetch(origin + path, { redirect: 'error', signal: AbortSignal.timeout(5000) });
  if (!response.ok) throw Error('Monitor HTTP ' + response.status);
  return response.json();
}) {
  const s = await get('/status');
  if (s.phase !== 'complete' || s.error) throw Error('Wait for a completed run without a service error');
  valid([s.run, s.frames, s.frame_seq, s.event_count].every(count));
  const a = await get('/av?run=' + s.run + '&after=0&frame=' + s.frame_seq);
  valid(['run','phase','frames','frame_seq','event_count','result','sim_time'].every(k => a[k] === s[k])
    && !a.error && ['PASS','FAIL'].includes(a.result) && Number.isFinite(a.sim_time)
    && Array.isArray(a.events) && a.events.length === a.event_count);
  const held = new Map(), rows = [];
  let last = 0;
  for (const [i,e] of a.events.entries()) {
    valid(e.sequence === i+1 && Number.isFinite(e.time_s) && e.time_s >= last && e.time_s <= a.sim_time
      && count(e.midi) && e.midi <= 127 && count(e.velocity_0_127) && e.velocity_0_127 <= 127
      && ['key_on','key_off'].includes(e.type));
    last = e.time_s;
    const row = { midi:e.midi, velocity:e.velocity_0_127 };
    if (e.type === 'key_on') {
      row.on = last;
      rows.push(row);
      held.set(e.midi, row);
    } else {
      const press = held.get(e.midi);
      if (press) press.off = last;
      else rows.push({...row, off:last});
      held.delete(e.midi);
    }
  }
  return {run:a.run, result:a.result, frames:a.frames, events:a.event_count, duration:a.sim_time, rows};
}

export function render({run,result,frames,events,duration,rows}) {
  const ms = s => s == null ? '—' : Math.round(s*1000);
  const pct = s => 100*s/(duration || 1);
  return `<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TonyBot · Run ${run}</title>
<style>
body{background:#101923;color:#e5eef7;font:16px system-ui;margin:6vh auto;padding:0 4vw;max-width:970px}
a,b{color:#76dfd1} table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}
td,th{text-align:right;border-bottom:1px solid #304358;padding:14px 5px}
td:first-child,th:first-child{text-align:left} i{display:block;background:#76dfd1;height:14px;border-radius:3px}
small,p,th{color:#b1c4d6} section{overflow:auto} strong{color:#ffbf70}
</style>
<small>TONYBOT / 44-SPOOL SIMULATION / EXPERIMENTAL 2804</small>
<h1>Run ${run} · Evaluator ${result}</h1>
<p>Completed snapshot · ${frames} rendered frames · ${events} key events · ${ms(duration)} ms</p>
<section><table><thead><tr><th>Key</th><th>On ms</th><th>Off ms</th><th>Hold ms</th><th>Velocity</th>
<th style="width:44%;min-width:220px">Simulation time →</th></tr></thead><tbody>
${rows.map(({midi,on,off,velocity})=>{
    const key = 'C C♯ D D♯ E F F♯ G G♯ A A♯ B'.split(' ')[midi%12] + (Math.floor(midi/12)-1);
    const hold = off-on;
    const durationLabel = !Number.isFinite(hold) ? '<strong>Unpaired</strong>' :
      (hold < .14-1e-9 || hold > .18+1e-9 ? '<strong>'+ms(hold)+'</strong>' : ms(hold));
    return `<tr><td>${key}</td><td>${ms(on)}</td><td>${ms(off)}</td><td>${durationLabel}</td>
<td>${on == null ? '—' : velocity}</td><td>${Number.isFinite(hold) ? '<i style="margin-left:'+pct(on)+'%;width:'+pct(hold)+'%"></i>' : ''}</td></tr>`;
  }).join('')}
</tbody></table></section>
<p>Amber marks missing pairs or holds outside 140–180 ms. Times rounded to milliseconds. Velocity uses the MIDI scale.</p>
<a href="${origin}/" rel="noreferrer">Open live camera, sound and recording controls ↗</a></html>`;
}

if (import.meta.main) {
  const {values} = parseArgs({options:{out:{type:'string'}}});
  const data = await snapshot();
  const path = values.out ?? 'runs/strict-' + data.run + '-' + Date.now() + '.html';
  if (!values.out) await mkdir('runs',{recursive:true});
  await writeFile(path, render(data), {flag:'wx'});
  console.log(path, JSON.stringify(data));
}
