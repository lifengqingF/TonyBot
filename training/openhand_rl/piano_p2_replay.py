"""Export two-finger learned control as silent six-view schematic replay."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import torch
from .piano_p2 import model,jobs,trial,TEST_SEED
from .piano import piano_geometry
from .piano_p1_replay import VIEWS,project
from .common import json_write,sha256
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--policy",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1)
    net=model();net.load_state_dict(torch.load(a.policy,weights_only=True,map_location="cpu"));net.eval()
    cases=[];compact=[]
    keys=piano_geometry(60,66)
    for mode,j,cues,kw in jobs(TEST_SEED,25):
        if j!=0:continue
        r=trial(cues,net,trace=True,**kw)
        assert r["success"],mode
        rows=[]
        for row in r["trace"]:
            depths={f["key"]:f["depth_mm"]*.001 for f in row["fingers"]}
            row["views"]={}
            for name,axes in VIEWS.items():
                row["views"][name]={"fingers":[{"key":f["key"],"points":project(f["links"],*axes)}
                    for f in row["fingers"]],
                    "keys":[{"key":g.midi,"white":g.white,
                        "points":project([[g.x_m,g.reference_y_m,g.top_z_m-depths.get(g.midi,0)],
                                          [g.x_m,g.pivot_y_m,g.pivot_z_m]],*axes)} for g in keys]}
            rows.append(row)
        cases.append({"mode":mode,"success":r["success"],"events":r["events"],"peak_N":r["peak_N"],"trace":rows})
        compact.append({"mode":mode,"trace":[{"t":f["t"],"v":f["views"],"f":f["fingers"]} for f in rows[::3]]})
    json_write(a.out/"P2_Six_View_Trace.json",{"schema":"openhand.piano.p2.replay.v1","policy_sha256":sha256(a.policy),
        "cases":cases,"scope":"MuJoCo body/site positions, force, actual key depths; 6 schematic orthographic views, no camera or acoustics; inactive key reference points nominal."})
    html=r"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>P2 双指协调回放</title><style>
body{font:16px system-ui;max-width:1000px;margin:auto;padding:16px;background:#121a23;color:#e1edf2}h1{font-size:23px}p{color:#bacad4}label,button{margin:4px}button,select{font:inherit;padding:8px}input{width:100%}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.card{border:1px solid #456;padding:7px;background:#1c2934;border-radius:7px}svg{width:100%;height:auto}#metrics{font:14px monospace;line-height:1.7;white-space:pre-wrap}@media(max-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
<h1>P2｜共享手掌双指协调</h1><p>实际仿真轨迹，两个独立三关节手指。P1 学习策略复用；高层目标事件按预定时序下达。六个正交语义视图，无声。</p>
<label>测试模式 <select id="level"><option>双指交替</option><option>左指重复</option><option>右指重复</option><option>双指同步</option></select></label><button id="play">播放</button><span id="time"></span><input id="seek" type="range" min="0" value="0"><pre id="metrics"></pre><div class="grid" id="views"></div><script>
const cases=__DATA__;const vs=['front','back','left','right','top','bottom'],labels=['前','后','左','右','上','下'];let idx=0,timer=null,level=0;const colors=['#66e5bd','#d9a4ff'];const el=id=>document.getElementById(id),fmt=x=>Number(x).toFixed(2);const frames=()=>cases[level].trace;
function xy(point,name){let [x,y]=point;let hx=name==='left'?0.04:name==='right'?-0.04:0;return [110+(x-hx)*1000,100-(y-.05)*1000]}
function draw(){let r=frames()[idx];el('seek').max=frames().length-1;el('seek').value=idx;el('time').textContent=fmt(r.t)+'s';el('metrics').textContent=r.f.map((f,i)=>['左指','右指'][i]+' · 力 '+fmt(f.force_N)+'N · 深度 '+fmt(f.depth_mm)+'mm · 键速 '+fmt(f.key_velocity_mm_s)+'mm/s').join('\n');
el('views').innerHTML=vs.map((name,i)=>{let v=r.v[name];let keys=v.keys.map(k=>{let [a,b]=k.points.map(x=>xy(x,name));let color=[62,64].includes(k.key)?'#f0bd67':(k.white?'#a5bac6':'#53707f');return '<path d="M'+a.join(' ')+' L'+b.join(' ')+'" stroke="'+color+'" stroke-width="5" stroke-linecap="round"/>'}).join('');let fingers=v.fingers.map((f,j)=>{let p=f.points.map(x=>xy(x,name));return '<polyline points="'+p.map(q=>q.join(',')).join(' ')+'" stroke="'+colors[j]+'" stroke-width="5" fill="none" stroke-linejoin="round"/>'+p.map(q=>'<circle cx="'+q[0]+'" cy="'+q[1]+'" r="3" fill="'+colors[j]+'"/>').join('')}).join('');return '<div class="card">'+labels[i]+'视图<svg viewBox="0 0 220 200"><path d="M0 100H220 M110 0V200" stroke="#304451" stroke-dasharray="3 4"/>'+keys+fingers+'</svg></div>'}).join('')}
function stop(){clearInterval(timer);timer=null;el('play').textContent='播放'}el('level').onchange=()=>{stop();level=el('level').selectedIndex;idx=0;draw()};el('seek').oninput=()=>{idx=+el('seek').value;draw()};el('play').onclick=()=>{if(timer){stop();return}if(idx>=frames().length-1)idx=0;el('play').textContent='暂停';timer=setInterval(()=>{if(idx>=frames().length-1){stop();return}idx++;draw()},15)};draw();</script></html>"""
    (a.out/"P2_Six_View_Replay.html").write_text(html.replace("__DATA__",json.dumps(compact,separators=(",",":"))),encoding="utf-8")
    print([(c["mode"],c["success"],c["peak_N"]) for c in cases])
if __name__=="__main__":main()
