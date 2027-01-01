"""Offline review of recorded events and wrist traces. Never imported by control."""
import argparse
import json
from pathlib import Path


def load(directory):
    runs = []
    for path in sorted(directory.glob("*.json")):
        report = json.loads(path.read_text())
        for row in report["rows"]:
            runs.append(dict(seed=row["config"]["seed"],test=report["fault"] or "scale",
                             passed=row["passed"],sustained=row["sustained"],faults=row["faults"],
                             peak=row["peak_N"],gap=row["min_gap"],arm=row["arm"],
                             task=row["task"],events=row["events"],contact=row["contacts"],
                             abort=row["abort"],under=row["crossing"]))
    if not runs:
        raise ValueError("no records")
    return runs


HTML = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>TonyBot · Octave trials</title>
<style>
body{background:#101e24;color:#eef7f5;font:16px system-ui;margin:4vh auto;padding:0 4vw;max-width:960px}
p,small,th{color:#adc5ca} h1{margin:10px 0}select{background:#19333d;color:white;padding:9px}
section{overflow:auto}table{width:100%;border-collapse:collapse;text-align:right;font-variant-numeric:tabular-nums}
td,th{padding:9px;border-bottom:1px solid #39525c;white-space:nowrap}td:first-child,th:first-child{text-align:left}
b{color:#83e1ba}strong{color:#ffb36c}svg{width:100%;min-width:610px}text{fill:#adc5ca;font:14px system-ui}
</style>
<small>TONYBOT / 18 MOTORS / SIMULATION</small>
<h1>Octave trials</h1><p id="summary"></p>
<label>Trial <select id="trial"></select></label>
<h2 id="result"></h2><p id="metrics"></p>
<section><table><thead><tr><th>Note</th><th>Finger</th><th>Target ms</th><th>On error ms</th>
<th>Off error ms</th><th>Hold ms</th><th>Pad contact intervals</th></tr></thead><tbody id="notes"></tbody></table></section>
<h2>Lateral wrist travel</h2>
<section><svg viewBox="0 0 880 215" id="wrist"></svg></section>
<p id="gap"></p><p>Recorded at 20 ms intervals. The vertical lines mark actual key presses.
The contact evaluator runs every 0.5 ms. A musical pass and uninterrupted contact are scored separately.</p>
<p>Experimental 2804 drive, simulated camera and 95% ideal arm gravity compensation.
No physical performance claim.</p>
<script>
const runs=DATA, $=id=>document.getElementById(id), normal=runs.filter(r=>r.test==='scale');
$('summary').textContent=normal.filter(r=>r.passed).length+' of '+normal.length+' scale trials passed · '+
 normal.filter(r=>r.sustained).length+' sustained · '+(runs.length-normal.length)+' separate camera fault trials';
for(const [i,r] of runs.entries())$('trial').add(new Option(r.seed+' · '+r.test+' · '+(r.passed?'PASS':'FAIL'),i));
const ms=s=>Math.round(s*10000)/10;
function review(){
 const r=runs[+$('trial').value], labels=['C4','D4','E4','F4','G4','A4','B4','C5'];
 $('result').innerHTML=r.passed?'<b>Pass</b> · '+(r.sustained?'continuous contact':'contact interruption'):'<strong>Failed</strong>';
 $('metrics').textContent='Peak force '+r.peak.toFixed(3)+' N · Minimum sampled clearance '+r.gap[0].toFixed(2)+' mm'+
 (r.abort==null?'':' · Abort at '+ms(r.abort)+' ms')+(r.faults.length?' · '+r.faults.join(', '):'');
 $('notes').replaceChildren();
 r.task.forEach((c,j)=>{
   const ev=r.events.filter(e=>e.midi===c.midi),span=r.contact.filter(s=>s[2]===c.name+'_pad'&&s[3].startsWith('piano_key_'+c.midi+'_'));
   const tr=document.createElement('tr');
   const times=ev.length===2?[ms(ev[0].time_s-c.on),ms(ev[1].time_s-c.on-.16),ms(ev[1].time_s-ev[0].time_s)]:['—','—','—'];
   for(const value of [labels[j],c.name,ms(c.on),...times,span.length]){
     const td=document.createElement('td');td.textContent=value;tr.append(td);
   }
   $('notes').append(tr);
 });
 const x=t=>45+810*t/r.arm.at(-1)[0],y=d=>175-d*2;
 let s='';
 for(const mm of [0,20,40,60])s+='<text x="9" y="'+y(mm)+'">'+mm+'</text><path stroke="#39525c" d="M45 '+y(mm)+'H855"/>';
 for(const event of r.events.filter(e=>e.type==='key_on')){
   const px=x(event.time_s*1000);
   s+='<path stroke="#e2ad65" d="M'+px+' 27V179"/><text x="'+(px-9)+'" y="18">'+labels[r.task.findIndex(c=>c.midi===event.midi)]+'</text>';
 }
 s+='<polyline fill="none" stroke="#83e1ba" stroke-width="3" points="'+r.arm.map(a=>x(a[0])+','+y(a[1])).join(' ')+'"/>';
 $('wrist').innerHTML=s+'<text x="7" y="42">mm</text><text x="45" y="205">0 s</text><text x="793" y="205">'+r.arm.at(-1)[0]/1000+' s</text>';
 $('gap').textContent='Closest sampled pair · '+r.gap[2]+' and '+r.gap[3]+' at '+r.gap[1]+' ms.';
}
$('trial').onchange=review;review();
</script></html>"""


if __name__=="__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("directory",type=Path)
    parser.add_argument("output",type=Path)
    args = parser.parse_args()
    data = json.dumps(load(args.directory),allow_nan=False,separators=(",",":")).replace("<",r"\u003c")
    with args.output.open("x",encoding="utf8") as f:
        f.write(HTML.replace("DATA",data))
