"""Six-view actual new-thumb fixed-palm and undercrossing replay."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import torch
from .piano_thumb_t3 import model,fixtures,TEST_SEED,FixedTask,crossover
from .piano import piano_geometry
from .piano_p4 import KEY_MIN,KEY_MAX
from .piano_p1_replay import VIEWS
from .common import sha256
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--normal",type=Path,required=True);ap.add_argument("--thumb",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    n=model();t=model()
    for net,path in ((n,a.normal),(t,a.thumb)):net.load_state_dict(torch.load(path,map_location="cpu",weights_only=True));net.eval()
    keys=[{"note":k.midi,"white":k.white,"x":k.x_m,"y":k.reference_y_m,"z":k.top_z_m,"py":k.pivot_y_m,"pz":k.pivot_z_m} for k in piano_geometry(KEY_MIN,KEY_MAX)]
    cases=[]
    for mode,j,notes,level,speeds,cues,params,yaw in fixtures(TEST_SEED,25):
        if j!=0:continue
        if mode=="thumb_under":r=crossover(n,t,params,notes,yaw,trace=True,speed=.12*speeds[0]/.15)
        else:
            f=FixedTask(n,t,params,notes,yaw,trace=True);f.play(cues,speeds);r=f.report()
        assert r["success"],mode
        rows=[]
        for fr in r["trace"][::2]:
            rows.append({"t":round(fr["t"],5),"phase":fr["phase"],"palm":np.round(fr["palm"],6).tolist(),
                "digits":[{"id":d["id"],"key":d["key"],"q":np.round(d["q"],6).tolist(),"links":np.round(d["links"],6).tolist()} for d in fr["digits"]],
                "contacts":[{**x,"force_N":round(x["force_N"],5),"depth_mm":round(x["depth_mm"],5)} for x in fr["contacts"]]})
        cases.append({"mode":mode,"notes":notes,"events":r["events"],"trace":rows})
    data={"schema":"openhand.thumb.t3.replay.v1","normal_sha256":sha256(a.normal),"thumb_sha256":sha256(a.thumb),
          "views":VIEWS,"keys":keys,"cases":cases,"scope":"Actual fixed physical palm, separate learned depth policies and analytical adjacent undercrossing; 20ms visual samples, 1ms key events."}
    compact=json.dumps(data,separators=(",",":"),allow_nan=False);(a.out/"T3_Six_View_Trace.json").write_text(compact)
    html=r"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>T3 五指协调及拇指穿指</title><style>
body{font:16px system-ui;max-width:1000px;margin:auto;padding:16px;background:#121a23;color:#e1edf2}h1{font-size:23px}p{color:#bacad4}button,select{font:inherit;padding:8px}input{width:100%}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.card{border:1px solid #456;padding:7px;background:#1c2934;border-radius:7px}svg{width:100%;height:auto}#metrics{font:14px monospace;line-height:1.7;white-space:pre-wrap}@media(max-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
<h1>T3｜拇指与四指协调 / 邻键穿指</h1><p>实际MuJoCo轨迹，橙色拇指使用T1模型，四指使用短掌距适配模型。拇指穿过抬高的食指下方并按下其相邻键，手掌保持原位。六视图无声。</p><select id="mode"><option>随机单指</option><option>随机多指</option><option>五指同时重复</option><option>不同触键速度</option><option>拇指穿指</option></select><button id="play">播放</button><span id="time"></span><input id="seek" type="range" min="0" value="0"><pre id="metrics"></pre><div class="grid" id="views"></div><script>
const data=__DATA__,cases=data.cases,vs=['front','back','left','right','top','bottom'],labels=['前','后','左','右','上','下'];let idx=0,timer=null,mode=0;const colors=['#f6a65d','#66e5bd','#d9a4ff','#8ab3ff','#ff8f85'];const el=id=>document.getElementById(id),fmt=x=>Number(x).toFixed(2);const frames=()=>cases[mode].trace;const dot=(p,v)=>p.reduce((a,x,i)=>a+x*v[i],0);function xy(p,name,r){let [right,up]=data.views[name],q=p.map((x,i)=>x-[r.palm[0],0.035,.06][i]);return [110+dot(q,right)*1100,105-dot(q,up)*1100]}
function draw(){let r=frames()[idx];el('seek').max=frames().length-1;el('seek').value=idx;el('time').textContent=fmt(r.t)+'s';el('metrics').textContent=r.phase+' · 拇指键 '+r.digits[0].key+'\n'+r.contacts.map(f=>'键'+f.key+': '+fmt(f.force_N)+'N / '+fmt(f.depth_mm)+'mm').join('\n');
let cs=new Map(r.contacts.map(x=>[x.key,x]));el('views').innerHTML=vs.map((v,i)=>{let ksvg=data.keys.map(k=>{let c=cs.get(k.note),dep=c?c.depth_mm/1000:0;let [a,b]=[[k.x,k.y,k.z-dep],[k.x,k.py,k.pz]].map(x=>xy(x,v,r));return '<path d="M'+a.join(' ')+' L'+b.join(' ')+'" stroke="'+(c?'#f4c15b':k.white?'#a5bac6':'#53707f')+'" stroke-width="4"/>'}).join('');let fingers=r.digits.map((f,j)=>{let q=f.links.map(x=>xy(x,v,r));return '<polyline points="'+q.map(x=>x.join(',')).join(' ')+'" stroke="'+colors[j]+'" stroke-width="4" fill="none" stroke-linejoin="round"/>'+q.map(x=>'<circle cx="'+x[0]+'" cy="'+x[1]+'" r="3" fill="'+colors[j]+'"/>').join('')}).join('');return '<div class="card">'+labels[i]+'视图<svg viewBox="0 0 220 210">'+ksvg+fingers+'</svg></div>'}).join('')}
function stop(){clearInterval(timer);timer=null;el('play').textContent='播放'}el('mode').onchange=()=>{stop();mode=el('mode').selectedIndex;idx=0;draw()};el('seek').oninput=()=>{idx=+el('seek').value;draw()};el('play').onclick=()=>{if(timer){stop();return}if(idx>=frames().length-1)idx=0;el('play').textContent='暂停';timer=setInterval(()=>{if(idx>=frames().length-1){stop();return}idx++;draw()},20)};draw();</script></html>"""
    (a.out/"T3_Six_View_Replay.html").write_text(html.replace("__DATA__",compact),encoding="utf8")
    print([(c["mode"],len(c["events"]),len(c["trace"])) for c in cases])
if __name__=="__main__":main()
