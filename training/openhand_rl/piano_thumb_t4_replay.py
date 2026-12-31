"""Actual T4 new-thumb moving palm and finger six-view silent semantic trace."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import torch
from .piano_p4 import run_groups,KEY_MIN,KEY_MAX
from .piano_thumb_t4 import fixtures,TEST_SEED,load
from .piano import piano_geometry
from .piano_p1_replay import VIEWS
from .common import sha256
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--p1",type=Path,required=True);ap.add_argument("--short",type=Path,required=True);ap.add_argument("--thumb",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1)
    net=load(a.p1);short=load(a.short);thumb=load(a.thumb)
    keys=[{"note":k.midi,"white":k.white,"x":k.x_m,"ref_y":k.reference_y_m,"z":k.top_z_m,"pivot_y":k.pivot_y_m,"pivot_z":k.pivot_z_m}
          for k in piano_geometry(KEY_MIN,KEY_MAX)]
    cases=[]
    for mode,i,groups,params in fixtures(TEST_SEED,25):
        if i!=0:continue
        r=run_groups(groups,net,params,trace=True,opposed_thumb=True,thumb_net=thumb,short_net=short,adaptive_geometry=True,adaptive_motion=True)
        if not r["success"]:raise ValueError(f"held-out replay case failed {mode}, evaluate rather than hide")
        trace=[]
        for row in r["trace"][::3]:
            trace.append({"t":round(row["t"],5),"phase":row["phase"],"palm":np.round(row["palm"],6).tolist(),
                "fingers":[{"id":f["id"],"q":np.round(f["q"],6).tolist(),"ctrl":np.round(f["ctrl"],6).tolist(),
                             "links":np.round(f["links"],6).tolist()} for f in row["fingers"]],
                "contacts":[{**c,"force_N":round(c["force_N"],5),"depth_mm":round(c["depth_mm"],5)} for c in row["contacts"]]})
        cases.append({"mode":mode,"groups":groups,"events":r["events"],"targets":r["targets"],"trace":trace})
    manifest={"schema":"openhand.thumb.t4.replay.v1","p1_sha256":sha256(a.p1),"short_sha256":sha256(a.short),"thumb_sha256":sha256(a.thumb),"key_geometry":keys,
              "views":VIEWS,"cases":cases,"scope":"Actual MuJoCo state and contacts; orthographic projections reconstructed from geometry. Actual physics events at 1ms; display samples at 30ms; no audio or camera image."}
    compact=json.dumps(manifest,separators=(",",":"),allow_nan=False)
    (a.out/"T4_Six_View_Trace.json").write_text(compact,encoding="utf-8")
    html=r"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>T4 拇指、转腕跨键回放</title><style>
body{font:16px system-ui;max-width:1000px;margin:auto;padding:16px;background:#121a23;color:#e1edf2}h1{font-size:23px}p{color:#bacad4}label,button{margin:4px}button,select{font:inherit;padding:8px}input{width:100%}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.card{border:1px solid #456;padding:7px;background:#1c2934;border-radius:7px}svg{width:100%;height:auto}#metrics{font:14px monospace;line-height:1.7;white-space:pre-wrap}@media(max-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
<h1>T4｜新拇指、腕部转动与跨键</h1><p>实际 MuJoCo 物理轨迹。腕部和手掌采用可达性筛选与距离自适应路径，拇指及普通指使用独立学习策略。六正交语义视图，无声回放。</p>
<label>测试模式 <select id="level"><option>黑白键移动</option><option>五白键同步</option><option>双黑键</option><option>黑白混合双键</option></select></label><button id="play">播放</button><span id="time"></span><input id="seek" type="range" min="0" value="0"><pre id="metrics"></pre><div class="grid" id="views"></div><script>
const data=__DATA__,cases=data.cases,keys=data.key_geometry,vs=['front','back','left','right','top','bottom'],labels=['前','后','左','右','上','下'];let idx=0,timer=null,level=0;const colors=['#f6a65d','#66e5bd','#d9a4ff','#8ab3ff','#ff8f85'];const el=id=>document.getElementById(id),fmt=x=>Number(x).toFixed(2);const frames=()=>cases[level].trace;
const dot=(p,v)=>p.reduce((a,x,i)=>a+x*v[i],0);
function xy(p,name){let [right,up]=data.views[name],x=dot(p,right),y=dot(p,up);let hx=name==='left'?.03:name==='right'?-.03:0,scale=['left','right'].includes(name)?780:440;return [110+(x-hx)*scale,100-(y-.06)*scale]}
function draw(){let r=frames()[idx];el('seek').max=frames().length-1;el('seek').value=idx;el('time').textContent=fmt(r.t)+'s';el('metrics').textContent='阶段 '+r.phase+' · 腕 '+fmt(r.palm[3]*180/Math.PI)+'° · 掌 XYZ '+r.palm.slice(0,3).map(x=>fmt(x*1000)).join(', ')+' mm\n'+r.contacts.map(f=>'键 '+f.key+' · '+fmt(f.force_N)+' N，'+fmt(f.depth_mm)+' mm').join('\n');
let cs=new Map(r.contacts.map(c=>[c.key,c]));el('views').innerHTML=vs.map((name,i)=>{let ksvg=keys.map(k=>{let c=cs.get(k.note),dep=c?c.depth_mm/1000:0;let [a,b]=[[k.x,k.ref_y,k.z-dep],[k.x,k.pivot_y,k.pivot_z]].map(x=>xy(x,name));let color=c?'#f0bd67':(k.white?'#a5bac6':'#53707f');return '<path d="M'+a.join(' ')+' L'+b.join(' ')+'" stroke="'+color+'" stroke-width="3" stroke-linecap="round"/>'}).join('');let fingers=r.fingers.map((f,j)=>{let p=f.links.map(x=>xy(x,name));return '<polyline points="'+p.map(q=>q.join(',')).join(' ')+'" stroke="'+colors[j]+'" stroke-width="4" fill="none" stroke-linejoin="round"/>'+p.map(q=>'<circle cx="'+q[0]+'" cy="'+q[1]+'" r="2.5" fill="'+colors[j]+'"/>').join('')}).join('');let c=r.palm,ang=c[3],pal=[-.06,.06].map(x=>xy([c[0]+x*Math.cos(ang),c[1]+x*Math.sin(ang),c[2]],name));let palm='<path d="M'+pal[0].join(' ')+' L'+pal[1].join(' ')+'" stroke="#86b6dc" stroke-width="7"/>';return '<div class="card">'+labels[i]+'视图<svg viewBox="0 0 220 200"><path d="M0 100H220 M110 0V200" stroke="#304451" stroke-dasharray="3 4"/>'+ksvg+palm+fingers+'</svg></div>'}).join('')}
function stop(){clearInterval(timer);timer=null;el('play').textContent='播放'}el('level').onchange=()=>{stop();level=el('level').selectedIndex;idx=0;draw()};el('seek').oninput=()=>{idx=+el('seek').value;draw()};el('play').onclick=()=>{if(timer){stop();return}if(idx>=frames().length-1)idx=0;el('play').textContent='暂停';timer=setInterval(()=>{if(idx>=frames().length-1){stop();return}idx++;draw()},30)};draw();</script></html>"""
    (a.out/"T4_Six_View_Replay.html").write_text(html.replace("__DATA__",compact),encoding="utf-8")
    print([(c["mode"],len(c["events"]),len(c["trace"])) for c in cases])
if __name__=="__main__":main()
