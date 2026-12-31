"""T1 learned thumb physical trajectories, six silent orthographic views."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import torch
from .piano_thumb_t1 import samples,TEST_SEED
from .piano_p4 import run_groups,model,KEY_MIN,KEY_MAX
from .piano import piano_geometry
from .piano_p1_replay import VIEWS
from .common import sha256

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--p1",type=Path,required=True)
    ap.add_argument("--thumb",type=Path,required=True);ap.add_argument("--out",type=Path,required=True)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1)
    p1=model();p1.load_state_dict(torch.load(a.p1,weights_only=True,map_location="cpu"));p1.eval()
    th=model();th.load_state_dict(torch.load(a.thumb,weights_only=True,map_location="cpu"));th.eval()
    keys=[{"note":k.midi,"white":k.white,"x":k.x_m,"ref_y":k.reference_y_m,"z":k.top_z_m,"pivot_y":k.pivot_y_m,"pivot_z":k.pivot_z_m} for k in piano_geometry(KEY_MIN,KEY_MAX)]
    cases=[]
    for black,level,i,n,yaw,speed,params in samples(TEST_SEED,50):
        if i!=0:continue
        r=run_groups([[(0,n,yaw,speed)]],p1,params=params,opposed_thumb=True,thumb_net=th,trace=True)
        assert r["success"]
        rows=[]
        for row in r["trace"][::3]:
            rows.append({"t":round(row["t"],5),"phase":row["phase"],"palm":np.round(row["palm"],6).tolist(),
              "fingers":[{"id":f["id"],"q":np.round(f["q"],6).tolist(),"ctrl":np.round(f["ctrl"],6).tolist(),
                 "links":np.round(f["links"],6).tolist()} for f in row["fingers"]],
              "contacts":[{**c,"force_N":round(c["force_N"],5),"depth_mm":round(c["depth_mm"],5)} for c in row["contacts"]]})
        cases.append({"black":black,"level":level,"note":n,"events":r["events"],"trace":rows})
    data={"schema":"openhand.piano.thumb.t1.replay.v1","thumb_policy_sha256":sha256(a.thumb),
          "normal_digit_policy_sha256":sha256(a.p1),"key_geometry":keys,"views":VIEWS,"cases":cases,
          "scope":"Actual physics and learned thumb actions, 30ms spatial samples and exact 1ms events, silent."}
    compact=json.dumps(data,allow_nan=False,separators=(",",":"))
    (a.out/"T1_Thumb_Six_View_Trace.json").write_text(compact,encoding="utf8")
    html=r"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>T1 拇指训练回放</title><style>
body{font:16px system-ui;max-width:1000px;margin:auto;padding:16px;background:#121a23;color:#e1edf2}h1{font-size:23px}p{color:#bacad4}label,button{margin:4px}button,select{font:inherit;padding:8px}input{width:100%}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.card{border:1px solid #456;padding:7px;background:#1c2934;border-radius:7px}svg{width:100%;height:auto}#metrics{font:14px monospace;line-height:1.7;white-space:pre-wrap}@media(max-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
<h1>T1｜拇指学习策略及黑白键控制</h1><p>橙色为拇指。独立训练深度增量策略，实际物理手掌路径/关节IK为解析控制；真实触键数据，无声六视图。</p>
<label>测试 <select id="level"><option>白键 轻</option><option>白键 中</option><option>白键 重</option><option>黑键 轻</option><option>黑键 中</option><option>黑键 重</option></select></label><button id="play">播放</button><span id="time"></span><input id="seek" type="range" min="0" value="0"><pre id="metrics"></pre><div class="grid" id="views"></div><script>
const data=__DATA__,cases=data.cases,keys=data.key_geometry,vs=['front','back','left','right','top','bottom'],labels=['前','后','左','右','上','下'];let idx=0,timer=null,level=0;const colors=['#f6a65d','#66e5bd','#d9a4ff','#8ab3ff','#ff8f85'];const el=id=>document.getElementById(id),fmt=x=>Number(x).toFixed(2);const frames=()=>cases[level].trace;const dot=(p,v)=>p.reduce((a,x,i)=>a+x*v[i],0);
function xy(p,name,r){let [right,up]=data.views[name],origin=[r.palm[0],.03,.06],q=p.map((x,i)=>x-origin[i]);return [110+dot(q,right)*900,100-dot(q,up)*900]}
function draw(){let r=frames()[idx];el('seek').max=frames().length-1;el('seek').value=idx;el('time').textContent=fmt(r.t)+'s';el('metrics').textContent='阶段 '+r.phase+' · 腕 '+fmt(r.palm[3]*180/Math.PI)+'° · 目标键 '+cases[level].note+'\n'+r.contacts.map(f=>'键 '+f.key+' · '+fmt(f.force_N)+'N，'+fmt(f.depth_mm)+'mm').join('\n')+'\nCMC/MCP/IP '+r.fingers[0].q.map(x=>fmt(x*180/Math.PI)+'°').join(' / ');
let cs=new Map(r.contacts.map(c=>[c.key,c]));el('views').innerHTML=vs.map((name,i)=>{let ksvg=keys.map(k=>{let c=cs.get(k.note),dep=c?c.depth_mm/1000:0;let [a,b]=[[k.x,k.ref_y,k.z-dep],[k.x,k.pivot_y,k.pivot_z]].map(x=>xy(x,name,r));let color=c?'#f0bd67':(k.white?'#a5bac6':'#53707f');return '<path d="M'+a.join(' ')+' L'+b.join(' ')+'" stroke="'+color+'" stroke-width="4"/>'}).join('');let fingers=r.fingers.map((f,j)=>{let p=f.links.map(x=>xy(x,name,r));return '<polyline points="'+p.map(q=>q.join(',')).join(' ')+'" stroke="'+colors[j]+'" stroke-width="4" fill="none" stroke-linejoin="round"/>'+p.map(q=>'<circle cx="'+q[0]+'" cy="'+q[1]+'" r="3" fill="'+colors[j]+'"/>').join('')}).join('');return '<div class="card">'+labels[i]+'视图<svg viewBox="0 0 220 200"><path d="M0 100H220 M110 0V200" stroke="#304451" stroke-dasharray="3 4"/>'+ksvg+fingers+'</svg></div>'}).join('')}
function stop(){clearInterval(timer);timer=null;el('play').textContent='播放'}el('level').onchange=()=>{stop();level=el('level').selectedIndex;idx=0;draw()};el('seek').oninput=()=>{idx=+el('seek').value;draw()};el('play').onclick=()=>{if(timer){stop();return}if(idx>=frames().length-1)idx=0;timer=setInterval(()=>{if(idx>=frames().length-1){stop();return}idx++;draw()},30)};draw();</script></html>"""
    (a.out/"T1_Thumb_Six_View_Replay.html").write_text(html.replace("__DATA__",compact),encoding="utf8")
    print([(c["black"],c["level"],c["events"][0]["velocity_mm_s"]) for c in cases])
if __name__=="__main__":main()
