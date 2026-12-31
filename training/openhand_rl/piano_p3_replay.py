"""Five-finger silent six-view schematic from actual simulator trace."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import torch
from .piano_p3 import NOTES,TEST_SEED,make_cases
from .piano_p2 import trial,model
from .piano import piano_geometry
from .piano_p1_replay import VIEWS,project
from .common import sha256
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--policy",type=Path,required=True)
    a.add_argument("--out",type=Path,required=True);p=a.parse_args()
    p.out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1)
    net=model();net.load_state_dict(torch.load(p.policy,weights_only=True,map_location="cpu"));net.eval()
    keys=piano_geometry(min(NOTES)-2,max(NOTES)+2);cases=[]
    for mode,index,level,cues,kw in make_cases(TEST_SEED,25):
        if index!=0:continue
        r=trial(cues,net,notes=NOTES,trace=True,**kw)
        assert r["success"],mode
        rows=[]
        for row in r["trace"][::3]:
            depths={f["key"]:f["depth_mm"]*.001 for f in row["fingers"]}
            views={}
            for name,axes in VIEWS.items():
                views[name]={"fingers":[{"key":f["key"],"points":np.round(project(f["links"],*axes),5).tolist()}
                   for f in row["fingers"]],"keys":[{"key":g.midi,"white":g.white,
                    "points":np.round(project([[g.x_m,g.reference_y_m,g.top_z_m-depths.get(g.midi,0)],
                                              [g.x_m,g.pivot_y_m,g.pivot_z_m]],*axes),5).tolist()} for g in keys]}
            rows.append({"t":round(row["t"],5),"v":views,
                "f":[{"key":f["key"],"links":np.round(f["links"],6).tolist(),
                    "q":np.round(f["q"],6).tolist(),"ctrl":np.round(f["ctrl"],6).tolist(),
                    "force_N":round(f["force_N"],5),"depth_mm":round(f["depth_mm"],5),
                    "key_velocity_mm_s":round(f["key_velocity_mm_s"],5)} for f in row["fingers"]]})
        cases.append({"mode":mode,"speed_level":level,"success":r["success"],"events":r["events"],
            "peak_N":r["peak_N"],"peak_total_N":r["peak_total_N"],"trace":rows})
    manifest={"schema":"openhand.piano.p3.replay.v1","policy_sha256":sha256(p.policy),
              "cases":cases,"scope":"Actual MuJoCo body/site positions, forces and key depth, rounded for geometric display. 6 projections; event timestamps at 1ms. Fixed palm parallel articulated fingers; nonactive key references nominal."}
    (p.out/"P3_Six_View_Trace.json").write_text(json.dumps(manifest,separators=(",",":"),allow_nan=False),encoding="utf-8")
    html=r"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>P3 五指协调回放</title><style>
body{font:16px system-ui;max-width:1000px;margin:auto;padding:16px;background:#121a23;color:#e1edf2}h1{font-size:23px}p{color:#bacad4}label,button{margin:4px}button,select{font:inherit;padding:8px}input{width:100%}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.card{border:1px solid #456;padding:7px;background:#1c2934;border-radius:7px}svg{width:100%;height:auto}#metrics{font:14px monospace;line-height:1.7;white-space:pre-wrap}@media(max-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
<h1>P3｜五指独立控制</h1><p>实际仿真轨迹。固定手掌的五个平行关节式手指，复用 P1 学习策略；高层目标事件按预定时序下达。六个正交语义视图，无声。</p>
<label>测试模式 <select id="level"><option>随机单指</option><option>随机1–5指</option><option>五指快速重复</option><option>不同力度等级</option></select></label><button id="play">播放</button><span id="time"></span><input id="seek" type="range" min="0" value="0"><pre id="metrics"></pre><div class="grid" id="views"></div><script>
const cases=__DATA__;const vs=['front','back','left','right','top','bottom'],labels=['前','后','左','右','上','下'];let idx=0,timer=null,level=0;const colors=['#66e5bd','#d9a4ff','#f4c15b','#8ab3ff','#ff8f85'];const el=id=>document.getElementById(id),fmt=x=>Number(x).toFixed(2);const frames=()=>cases[level].trace;
function xy(point,name){let [x,y]=point;let hx=name==='left'?0.04:name==='right'?-0.04:0;return [110+(x-hx)*950,100-(y-.05)*950]}
function draw(){let r=frames()[idx];el('seek').max=frames().length-1;el('seek').value=idx;el('time').textContent=fmt(r.t)+'s';el('metrics').textContent=r.f.map((f,i)=>'指'+(i+1)+' · 力 '+fmt(f.force_N)+'N · 深度 '+fmt(f.depth_mm)+'mm · 键速 '+fmt(f.key_velocity_mm_s)+'mm/s').join('\n');
el('views').innerHTML=vs.map((name,i)=>{let v=r.v[name];let keys=v.keys.map(k=>{let [a,b]=k.points.map(x=>xy(x,name));let color=[60,62,64,65,67].includes(k.key)?'#f0bd67':(k.white?'#a5bac6':'#53707f');return '<path d="M'+a.join(' ')+' L'+b.join(' ')+'" stroke="'+color+'" stroke-width="4" stroke-linecap="round"/>'}).join('');let fingers=v.fingers.map((f,j)=>{let p=f.points.map(x=>xy(x,name));return '<polyline points="'+p.map(q=>q.join(',')).join(' ')+'" stroke="'+colors[j]+'" stroke-width="4" fill="none" stroke-linejoin="round"/>'+p.map(q=>'<circle cx="'+q[0]+'" cy="'+q[1]+'" r="3" fill="'+colors[j]+'"/>').join('')}).join('');return '<div class="card">'+labels[i]+'视图<svg viewBox="0 0 220 200"><path d="M0 100H220 M110 0V200" stroke="#304451" stroke-dasharray="3 4"/>'+keys+fingers+'</svg></div>'}).join('')}
function stop(){clearInterval(timer);timer=null;el('play').textContent='播放'}el('level').onchange=()=>{stop();level=el('level').selectedIndex;idx=0;draw()};el('seek').oninput=()=>{idx=+el('seek').value;draw()};el('play').onclick=()=>{if(timer){stop();return}if(idx>=frames().length-1)idx=0;el('play').textContent='暂停';timer=setInterval(()=>{if(idx>=frames().length-1){stop();return}idx++;draw()},15)};draw();</script></html>"""
    (p.out/"P3_Six_View_Replay.html").write_text(html.replace("__DATA__",json.dumps(cases,separators=(",",":"),allow_nan=False)),encoding="utf-8")
    print([(c["mode"],c["success"],len(c["events"])) for c in cases])
if __name__=="__main__":main()
