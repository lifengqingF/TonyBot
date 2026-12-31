"""Render a silent P1 learned-policy replay, six orthographic semantic views."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import torch
from .piano_p1 import teacher_trial,FINGER_LENGTHS,NOTE
from .piano_p1_train import model,policy_fn,samples,TEST_SEED
from .piano import piano_geometry
from .common import json_write,sha256

# Each projection has the first vector on screen right, second screen up.
VIEWS={"front":((1,0,0),(0,0,1)),"back":((-1,0,0),(0,0,1)),
       "left":((0,1,0),(0,0,1)),"right":((0,-1,0),(0,0,1)),
       "top":((1,0,0),(0,1,0)),"bottom":((-1,0,0),(0,1,0))}
def project(points,right,up):
    return np.asarray(points).dot(np.asarray([right,up]).T).tolist()
def geometry(row,kw):
    keys=piano_geometry(60,64)
    k=next(x for x in keys if x.midi==NOTE)
    pos=np.array([k.x_m,kw["base_y"],kw["base_z"]]);points=[pos.tolist()]
    phi=0.
    for q,l in zip(row["q"],FINGER_LENGTHS):
        phi+=q;pos=pos+np.array([0,l*np.cos(phi),-l*np.sin(phi)]);points.append(pos.tolist())
    # Link geometry obtained from actual qpos and tip measured via MuJoCo site.
    assert np.linalg.norm(pos-np.array(row["tip"]))<2e-3
    key_data=[]
    for g in keys:
        dep=row["depth_mm"]*.001 if g.midi==NOTE else 0.
        # Schematic keys represented by their reference points + fixed pivot;
        # target reference point at measured vertical displacement.
        key_data.append({"note":g.midi,"white":g.white,"reference":[g.x_m,g.reference_y_m,g.top_z_m-dep],
          "pivot":[g.x_m,g.pivot_y_m,g.pivot_z_m],"width":g.width_m})
    return {**row,"links_xyz_m":points,"keys":key_data,
        "views":{name:{"links":project(points,*axes),
            "keys":[{"note":g["note"],"white":g["white"],"points":project([g["reference"],g["pivot"]],*axes)}
                    for g in key_data]} for name,axes in VIEWS.items()}}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--policy",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1)
    net=model();net.load_state_dict(torch.load(a.policy,weights_only=True,map_location="cpu"));net.eval()
    cases=[]
    for level,j,kw in samples(TEST_SEED,100):
        if j!=0:continue
        r=teacher_trial(**kw,policy=policy_fn(net),trace=True)
        cases.append({"level":level,"case_index":j,"success":r["success"],"events":r["events"],
            "peak_N":r["peak_N"],"trace":[geometry(row,kw) for row in r["trace"]]})
    out={"schema":"openhand.piano.p1.replay.v1","policy_sha256":sha256(a.policy),"cases":cases,
         "scope":"Measured MuJoCo qpos, actuator targets, fingertip and key force/depth/velocity; 6 orthographic schematic projections, not camera rendering. Surrounding key reference points nominal."}
    json_write(a.out/"P1_Six_View_Trace.json",out)
    # Inline visual without network or sound, downsample to 10ms for animation.
    compact=[{"level":c["level"],"trace":[{"t":r["t"],"v":r["views"],"q":r["q"],"f":r["force_N"],"d":r["depth_mm"],"s":r["key_velocity_mm_s"]} for r in c["trace"][::2]]} for c in cases]
    html=r"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>P1 单指关节语义回放</title><style>
body{font:16px system-ui;max-width:1000px;margin:auto;padding:16px;background:#121a23;color:#e1edf2}h1{font-size:23px}p{color:#bacad4}label,button{margin:4px}button,select{font:inherit;padding:8px}input{width:100%}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.card{border:1px solid #456;padding:7px;background:#1c2934;border-radius:7px}svg{width:100%;height:auto}#metrics{font:14px monospace;line-height:1.7}@media(max-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
<h1>P1｜单指关节六视图</h1><p>实际仿真数据、固定手掌，学习策略控制深度增量，IK 和位置伺服执行。琴键为参考点到铰链示意，无声回放。</p>
<label>触键速度 <select id="level"><option>轻</option><option>中</option><option>重</option></select></label><button id="play">播放</button><span id="time"></span><input id="seek" type="range" min="0" value="0"><pre id="metrics"></pre><div class="grid" id="views"></div><script>
const cases=__DATA__;const vs=['front','back','left','right','top','bottom'],labels=['前','后','左','右','上','下'];let idx=0,timer=null,level=0;
const el=id=>document.getElementById(id),fmt=x=>Number(x).toFixed(2);
const frames=()=>cases[level].trace;
function coordinates(point,name){let [x,y]=point;let horizontal=(name==='left'||name==='right')?(name==='left'?.04:-.04):0;let vertical=(name==='top'||name==='bottom')?.05:.05;return [110+(x-horizontal)*1050,100-(y-vertical)*1050]}
function draw(){const r=frames()[idx];el('seek').max=frames().length-1;el('seek').value=idx;el('time').textContent=fmt(r.t)+'s';el('metrics').textContent='触键力 '+fmt(r.f)+' N · 深度 '+fmt(r.d)+' mm · 键速 '+fmt(r.s)+' mm/s\nMCP/PIP/DIP '+r.q.map(x=>fmt(x*180/Math.PI)+'°').join('  ');
el('views').innerHTML=vs.map((name,i)=>{let v=r.v[name];let keys=v.keys.map(k=>{let [a,b]=k.points.map(x=>coordinates(x,name));let color=k.note===62?'#f0bd67':(k.white?'#a5bac6':'#53707f');return '<path d="M'+a.join(' ')+' L'+b.join(' ')+'" stroke="'+color+'" stroke-width="5" stroke-linecap="round"/><circle cx="'+a[0]+'" cy="'+a[1]+'" r="3" fill="'+color+'"/>'}).join('');let links=v.links.map(p=>coordinates(p,name));let finger='<polyline points="'+links.map(p=>p.join(',')).join(' ')+'" stroke="#66e5bd" stroke-width="5" fill="none" stroke-linejoin="round"/>'+links.map(p=>'<circle cx="'+p[0]+'" cy="'+p[1]+'" r="4" fill="#bdf6e5"/>').join('');return '<div class="card">'+labels[i]+'视图<svg viewBox="0 0 220 200"><path d="M0 100H220 M110 0V200" stroke="#304451" stroke-dasharray="3 4"/>'+keys+finger+'</svg></div>'}).join('')}
function stop(){clearInterval(timer);timer=null;el('play').textContent='播放'}el('level').onchange=()=>{stop();level=+el('level').selectedIndex;idx=0;draw()};el('seek').oninput=()=>{idx=+el('seek').value;draw()};el('play').onclick=()=>{if(timer){stop();return}if(idx>=frames().length-1)idx=0;el('play').textContent='暂停';timer=setInterval(()=>{if(idx>=frames().length-1){stop();return}idx++;draw()},12)};draw();</script></html>"""
    # Bottom view and top view use the same vertical world coordinate (+y)
    # with reversed horizontal projection, as declared in VIEWS.
    (a.out/"P1_Six_View_Replay.html").write_text(html.replace("__DATA__",json.dumps(compact,separators=(",",":"))),encoding="utf-8")
    print([(c["level"],c["success"],c["peak_N"]) for c in cases])
if __name__=="__main__":main()
