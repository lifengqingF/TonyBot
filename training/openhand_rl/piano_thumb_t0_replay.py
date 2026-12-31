"""T0 actual thumb open/opposition motion in six semantic views."""
from __future__ import annotations
import argparse,json
from pathlib import Path
import numpy as np
def main():
    a=argparse.ArgumentParser();a.add_argument("--trace",type=Path,required=True);a.add_argument("--out",type=Path,required=True)
    p=a.parse_args();d=json.loads(p.trace.read_text())
    frames=[{"t":round(r["t"],4),"phase":r["phase"],"palm":np.round(r["palm"],5).tolist(),
          "digits":[{"id":f["id"],"q":np.round(f["q"],5).tolist(),"links":np.round(f["links"],5).tolist()} for f in r["digits"]]}
            for r in d["trace"][::2]]
    html=r"""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>T0 拇指与对掌</title><style>
body{font:16px system-ui;max-width:1000px;margin:auto;padding:16px;background:#121a23;color:#e1edf2}h1{font-size:23px}p{color:#bacad4}label,button{margin:4px}button{font:inherit;padding:8px}input{width:100%}.grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px}.card{border:1px solid #456;padding:7px;background:#1c2934;border-radius:7px}svg{width:100%;height:auto}#metrics{font:14px monospace;line-height:1.7;white-space:pre-wrap}@media(max-width:600px){.grid{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
<h1>T0｜拇指对掌与轴向旋转</h1><p>橙色拇指有掌骨及两个指节、三个CMC活动轴。真实仿真轨迹，食指逐步靠近拇指，未接触物体。六正交语义视图。</p>
<button id="play">播放</button><span id="time"></span><input id="seek" type="range" min="0" value="0"><pre id="metrics"></pre><div class="grid" id="views"></div><script>
const frames=__DATA__,vs=[[[1,0,0],[0,0,1]],[[-1,0,0],[0,0,1]],[[0,1,0],[0,0,1]],[[0,-1,0],[0,0,1]],[[1,0,0],[0,1,0]],[[-1,0,0],[0,1,0]]],labels=['前','后','左','右','上','下'];let idx=0,timer=null;const colors=['#f6a65d','#66e5bd','#d9a4ff','#8ab3ff','#ff8f85'];const el=id=>document.getElementById(id),fmt=x=>Number(x).toFixed(2),dot=(p,v)=>p.reduce((a,x,i)=>a+x*v[i],0);
function coord(p,k){let [r,u]=vs[k];let o=[0,0.0,.14];let q=p.map((x,i)=>x-o[i]);return [110+dot(q,r)*1250,105-dot(q,u)*1250]}
function draw(){let r=frames[idx];el('seek').max=frames.length-1;el('seek').value=idx;el('time').textContent=fmt(r.t)+'s';let th=r.digits[0],ix=r.digits[1],a=th.links.at(-1),b=ix.links.at(-1),gap=Math.hypot(...a.map((x,i)=>x-b[i]))*1000;el('metrics').textContent=r.phase+' · 拇食指尖距 '+fmt(gap)+' mm\n拇指 CMC 对掌 / 屈伸 / 轴转 / MCP / IP：'+th.q.map(x=>fmt(x*180/Math.PI)+'°').join(' / ');
el('views').innerHTML=vs.map((v,k)=>{let fingers=r.digits.map((f,j)=>{let p=f.links.map(x=>coord(x,k));return '<polyline points="'+p.map(q=>q.join(',')).join(' ')+'" stroke="'+colors[j]+'" stroke-width="5" fill="none" stroke-linejoin="round"/>'+p.map(q=>'<circle cx="'+q[0]+'" cy="'+q[1]+'" r="3" fill="'+colors[j]+'"/>').join('')}).join('');let p=[[-.06,-.04,.14],[.06,-.04,.14]].map(x=>coord(x,k));let palm='<path d="M'+p[0].join(' ')+' L'+p[1].join(' ')+'" stroke="#86b6dc" stroke-width="8"/>';return '<div class="card">'+labels[k]+'视图<svg viewBox="0 0 220 210"><path d="M0 105H220 M110 0V210" stroke="#304451" stroke-dasharray="3 4"/>'+palm+fingers+'</svg></div>'}).join('')}
function stop(){clearInterval(timer);timer=null;el('play').textContent='播放'}el('seek').oninput=()=>{idx=+el('seek').value;draw()};el('play').onclick=()=>{if(timer){stop();return}if(idx>=frames.length-1)idx=0;el('play').textContent='暂停';timer=setInterval(()=>{if(idx>=frames.length-1){stop();return}idx++;draw()},20)};draw();</script></html>"""
    p.out.write_text(html.replace("__DATA__",json.dumps(frames,separators=(",",":"),allow_nan=False)),encoding="utf-8")
if __name__=="__main__":main()
