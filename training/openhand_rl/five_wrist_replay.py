"""Export actual learned six-actuator sequence with six-view geometry and action data."""
from __future__ import annotations
import argparse,json,csv
from pathlib import Path
import numpy as np
import torch
from .five_wrist_goal import FiveWristEnv
from .five_wrist_train import FiveTargetNet,Policy,build_cases
from .model import CAMERAS
from .common import sha256,json_write

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed",type=int,default=20270104);p.add_argument("--case",type=int,default=6)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);torch.set_num_threads(1)
    name,scenario,angle,seed=build_cases("nominal",a.seed)[a.case]
    m=FiveTargetNet();m.load_state_dict(torch.load(a.policy,map_location="cpu",weights_only=True));m.eval();policy=Policy(m)
    e=FiveWristEnv();o,_=e.reset(seed=seed,options={"scenario":scenario,"angle_deg":angle})
    done=False;rows=[];table=[]
    with (a.out/"six_view_semantic_replay.jsonl").open("w") as out:
        while not done:
            n=len(rows);pre=e.info();targets=policy.target(o);action=policy.predict(o)
            geom=o["semantics"].reshape(2,len(CAMERAS),58)
            o2,r,done,_,info=e.step(action)
            row={"schema":"openhand.v5.replay.v1","sample":n,"time_s":round(n*e.control_dt,5),
                "goal":pre["goal"],"phase":pre["phase"],"goal_time_s":pre["time_s"],"views":{v:{"previous":geom[0,i].tolist(),"current":geom[1,i].tolist()} for i,v in enumerate(CAMERAS)},
                "force_history_normalized":o["force_history"].tolist(),"proprio":o["proprio"].tolist(),
                "target_force_N":(targets[:5]*3).tolist(),"target_drive_mm":(targets[5:10]*20).tolist(),"target_wrist_rate_norm":float(targets[10]),
                "six_actuator_action":action.tolist(),"post_step":info,"reward":r,"terminal":done}
            out.write(json.dumps(row,allow_nan=False)+"\n");rows.append(row)
            table.append({"time_s":row["time_s"],"goal":row["goal"],"phase":row["phase"],
                **{f"finger{i+1}_action":float(action[i]) for i in range(5)},"wrist_action":float(action[5]),
                "wrist_angle_deg":info["wrist_angle_deg"],"object_angle_goal_error_deg":info["object_goal_error_deg"],
                "clearance_mm":info["clearance_mm"],"local_drift_mm":info["local_drift_mm"],
                "peak_normal_N":info["peak_normal_N"],"floor_support_N":info["floor_support_N"]})
            o=o2
    with (a.out/"control_trace.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
    summary={"case":name,"seed":seed,"scenario":scenario.json(),"target_deg":angle,
        "policy_sha256":sha256(a.policy),"samples":len(rows),"control_period_s":e.control_dt,
        "physics_period_s":e.dt,"success":info["is_success"],"commands":info["completed_goals"],
        "schema":"openhand.v5.replay.v1","note":"Actual simulator-derived geometry and learned action on radial proxy; not camera image nor real hardware. External lift stage scripted."}
    json_write(a.out/"summary.json",summary)
    # Lightweight browser replay; all data from actual frames, no network dependency.
    compact=[{"t":r["time_s"],"g":r["goal"],"p":r["phase"],"v":[r["views"][v]["current"] for v in CAMERAS],
        "a":r["six_actuator_action"],"f":r["post_step"]["normal_N"],"w":r["post_step"]["wrist_angle_deg"],
        "c":r["post_step"]["clearance_mm"],"drift":r["post_step"]["local_drift_mm"]} for r in rows]
    head="""<!doctype html><html lang="zh"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>V5 五指＋转腕：学习策略回放</title><style>body{background:#111a23;color:#dae5e9;font:16px system-ui;margin:0;padding:18px;max-width:960px;margin:auto}h1{font-size:24px;margin:0 0 9px}p{color:#b1c4cc;line-height:1.5}.controls{display:flex;gap:10px;align-items:center;flex-wrap:wrap}button{padding:12px 18px;background:#3bdbb1;border:0;border-radius:6px;color:#10241d;font-weight:bold}input{flex:1;min-width:170px}#cards{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:8px;margin:15px 0}.card{background:#1d2a32;border:1px solid #36515a;border-radius:6px;padding:7px}svg{width:100%;height:auto}#status{font-size:16px;color:#b9eadd;margin-top:14px}#acts{font-family:monospace;color:#c8e3e9;line-height:1.5;overflow-wrap:anywhere;white-space:pre-line}@media(max-width:600px){#cards{grid-template-columns:repeat(2,minmax(0,1fr))}}</style>
<h1>五指＋转腕｜六视图语义回放</h1><p>真实 MuJoCo 仿真轨迹。五个指头及腕部动作由学习策略输出；手臂升降是预设的。径向五指代理，不代表人体手型或真实相机画面。</p>
<div class="controls"><button id="play">播放</button><input id="seek" type="range" min="0" value="0"><span id="count"></span></div><div id="status"></div><div id="cards"></div><div id="acts"></div><script>"""
    script=r"""const names=['前','后','左','右','上','下'];const colors=['#f4c15b','#65d2ce','#d6a0ff','#83c97d','#ff8f85'];let idx=0,timer=null;const seek=document.querySelector('#seek');seek.max=frames.length-1;
const map=x=>90+x*72;const y=x=>90-x*72;const fmt=x=>Number(x).toFixed(2);
function draw(){
 let r=frames[idx];seek.value=idx;document.querySelector('#count').textContent=(idx+1)+' / '+frames.length;
 document.querySelector('#status').textContent=fmt(r.t)+' s · '+r.g+' / '+r.p+' · 腕 '+fmt(r.w)+'° · 离地 '+fmt(r.c)+' mm · 局部漂移 '+fmt(r.drift)+' mm';
 document.querySelector('#cards').innerHTML=r.v.map((f,i)=>{
 const x1=map(f[7]),x2=map(f[9]),y1=y(f[10]),y2=y(f[8]);
 let shapes='<rect x="'+x1+'" y="'+y1+'" width="'+(x2-x1)+'" height="'+(y2-y1)+'" rx="3" fill="#4a87a8" opacity=".5" stroke="#b3dcf6"/>';
 for(let j=0;j<5;j++){let k=13+j*9,p=[];for(let l=0;l<3;l++)p.push(map(f[k+l*3])+','+y(f[k+l*3+1]));shapes+='<polyline points="'+p.join(' ')+'" fill="none" stroke="'+colors[j]+'" stroke-width="3" stroke-linecap="round"/>';shapes+='<circle cx="'+map(f[k+6])+'" cy="'+y(f[k+7])+'" r="3" fill="'+colors[j]+'"/>'}
 return '<div class="card">'+names[i]+'视图<svg viewBox="0 0 180 180"><path d="M0 90H180 M90 0V180" stroke="#35515c" stroke-dasharray="4 5"/>'+shapes+'</svg></div>'}).join('');
 document.querySelector('#acts').textContent='动作 [F1,F2,F3,F4,F5,腕]：'+r.a.map(fmt).join('，')+'\n实测接触力 N：'+r.f.map(fmt).join('，');
}
function tick(){idx++;if(idx>=frames.length){idx=frames.length-1;clearInterval(timer);timer=null;document.querySelector('#play').textContent='播放'}draw()}
seek.oninput=()=>{idx=+seek.value;draw()};document.querySelector('#play').onclick=()=>{if(timer){clearInterval(timer);timer=null;document.querySelector('#play').textContent='播放'}else{if(idx===frames.length-1)idx=0;timer=setInterval(tick,50);document.querySelector('#play').textContent='暂停'}};draw();</script></html>"""
    (a.out/"OpenHand_V5_Semantic_Replay.html").write_text(head+"const frames="+json.dumps(compact,separators=(",",":"))+";"+script,encoding="utf-8")
    e.close();print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
