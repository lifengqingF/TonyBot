"""Actual T2 learned pinch, lift, hold, lower and release six-view replay."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
import torch
from .thumb_pinch import run_pinch,scene_xml
from .thumb_pinch_train import PinchNet,specs,TEST_SEED
from .piano_p1_replay import VIEWS
from .common import json_write,sha256
def main():
    ap=argparse.ArgumentParser();ap.add_argument("--policy",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    net=PinchNet();net.load_state_dict(torch.load(a.policy,weights_only=True,map_location="cpu"));net.eval();torch.set_num_threads(1)
    def policy(obs):
        with torch.no_grad():return float(net(torch.from_numpy(obs)).item())
    spec=specs(TEST_SEED,100)[0];r=run_pinch(spec,policy=policy,trace=True);assert r["success"]
    d={"schema":"openhand.thumb.t2.replay.v1","policy_sha256":sha256(a.policy),"spec":r["spec"],
       "table_top":scene_xml(spec)[1],"result":{k:v for k,v in r.items() if k not in ("trace","examples")},
       "views":VIEWS,"trace":r["trace"],"scope":"Actual physical free-body block and hand states, normal forces at two pads, six orthographic representations."}
    compact=json.dumps(d,separators=(",",":"),allow_nan=False)
    (a.out/"T2_Pinch_Six_View_Trace.json").write_text(compact,encoding="utf8")
    html=r"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>T2 对掌捏取回放</title><style>
body{font:16px system-ui;max-width:1000px;margin:auto;padding:16px;background:#121a23;color:#e1edf2}h1{font-size:23px}p{color:#bacad4}button{font:inherit;padding:8px}input{width:100%}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.card{border:1px solid #456;padding:7px;background:#1c2934;border-radius:7px}svg{width:100%;height:auto}#metrics{font:14px monospace;line-height:1.7;white-space:pre-wrap}@media(max-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
<h1>T2｜拇食指对掌捏取</h1><p>真实物理物体、重力和接触。学习模型根据力觉调整双指间距，腕部轨迹仍是解析控制。实际捏取、提起、保持、放回和释放。</p><button id="play">播放</button><span id="time"></span><input id="seek" type="range" min="0" value="0"><pre id="metrics"></pre><div class="grid" id="views"></div><script>
const data=__DATA__,frames=data.trace,vs=['front','back','left','right','top','bottom'],labels=['前','后','左','右','上','下'];let idx=0,timer=null;const colors=['#f6a65d','#66e5bd','#d9a4ff','#8ab3ff','#ff8f85'];const el=id=>document.getElementById(id),fmt=x=>Number(x).toFixed(2),dot=(p,v)=>p.reduce((a,x,i)=>a+x*v[i],0);
function xy(p,name){let [right,up]=data.views[name],q=p.map((x,i)=>x-[0,.0,.14][i]);return [110+dot(q,right)*1250,105-dot(q,up)*1250]}
function blockCorners(r){let a=data.spec.half,z=a*.6,mat=r.object_rotation;const local=[];for(let x of [-a,a])for(let y of [-a,a])for(let zz of [-z,z])local.push([x,y,zz]);return local.map(p=>mat.map((row,i)=>dot(p,row)+r.object[i]))}
function draw(){let r=frames[idx];el('seek').max=frames.length-1;el('seek').value=idx;el('time').textContent=fmt(r.t)+'s';el('metrics').textContent=r.phase+' · 提升 '+fmt((r.object[2]-data.result.start_object[2])*1000)+'mm · 拇指/食指 '+r.force_N.map(fmt).join(' / ')+'N\n桌面支持力 '+fmt(r.support_N)+'N，间距 '+fmt(r.gap_mm)+'mm';
el('views').innerHTML=vs.map((name,i)=>{let p=blockCorners(r).map(x=>xy(x,name));let edges=[];for(let j=0;j<8;j++)for(let k of [1,2,4])if(j<(j^k))edges.push([p[j],p[j^k]]);let obj=edges.map(([a,b])=>'<path d="M'+a.join(' ')+' L'+b.join(' ')+'" stroke="#f4c15b" stroke-width="3"/>').join('');let fingers=r.fingers.map((f,j)=>{let q=f.links.map(x=>xy(x,name));return '<polyline points="'+q.map(x=>x.join(',')).join(' ')+'" stroke="'+colors[j]+'" stroke-width="4" fill="none" stroke-linejoin="round"/>'+q.map(x=>'<circle cx="'+x[0]+'" cy="'+x[1]+'" r="2.5" fill="'+colors[j]+'"/>').join('')}).join('');let t=xy([0,0,data.table_top],name),table=['front','back','left','right'].includes(name)?'<path d="M0 '+t[1]+'H220" stroke="#72899b" stroke-width="5"/>':'';return '<div class="card">'+labels[i]+'视图<svg viewBox="0 0 220 210">'+table+obj+fingers+'</svg></div>'}).join('')}
function stop(){clearInterval(timer);timer=null;el('play').textContent='播放'}el('seek').oninput=()=>{idx=+el('seek').value;draw()};el('play').onclick=()=>{if(timer){stop();return}if(idx>=frames.length-1)idx=0;el('play').textContent='暂停';timer=setInterval(()=>{if(idx>=frames.length-1){stop();return}idx++;draw()},15)};draw();</script></html>"""
    (a.out/"T2_Pinch_Six_View_Replay.html").write_text(html.replace("__DATA__",compact),encoding="utf8")
    print("replay",len(r["trace"]),r["lift_m"],r["peak_per_pad_N"],r["returned_released"])
if __name__=="__main__":main()
