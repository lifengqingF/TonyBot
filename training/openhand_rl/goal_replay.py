"""Export a real goal-policy simulation replay with every control observation/action."""
from __future__ import annotations
import argparse,json,csv
from pathlib import Path
import numpy as np
import torch
from .goal_hybrid import TargetNet,HybridPolicy,INPUT_KEYS
from .goal_env import GoalEnv
from .goal_nominal import nominal_cases
from .model import CAMERAS
from .common import json_write,sha256

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--policy",type=Path,required=True)
    p.add_argument("--seed",type=int,default=20270103)
    p.add_argument("--case",type=int,default=0)
    p.add_argument("--out",required=True,type=Path)
    a=p.parse_args();a.out.mkdir(parents=True,exist_ok=False);torch.set_num_threads(1)
    name,scenario=nominal_cases(a.seed)[a.case]
    net=TargetNet();net.load_state_dict(torch.load(a.policy,map_location="cpu",weights_only=True));net.eval()
    policy=HybridPolicy(net);env=GoalEnv(sequence=True)
    obs,_=env.reset(seed=a.seed+a.case,options={"scenario":scenario,"goal":"GRASP"})
    done=False;index=0;table=[]
    with (a.out/"six_view_semantic_replay.jsonl").open("w") as f:
        while not done:
            with torch.inference_mode():
                inp={k:torch.from_numpy(obs[k]).unsqueeze(0) for k in INPUT_KEYS}
                target=net(inp)[0].numpy()
            action=policy.predict(obs)[0];prior=env.info()
            next_obs,reward,done,_,info=env.step(action)
            views=obs["semantics"].reshape(2,len(CAMERAS),49)
            # Record raw normalized per-view geometry for both current and previous
            # sample (layout as README); sensor data is separate.
            row={"schema":"openhand.control.replay.v1","sample":index,
                "time_s":round(index*env.control_dt,6),"goal":prior["goal"],"phase":prior["phase"],
                "goal_elapsed_s":prior["time_s"],"views":{v:{"previous":views[0,i].tolist(),"current":views[1,i].tolist()} for i,v in enumerate(CAMERAS)},
                "force_history_normalized":obs["force_history"].tolist(),"proprio_normalized":obs["proprio"].tolist(),
                "learned_target_normal_N":float(target[0]*12),"learned_target_drive_m":float(target[1]*.020),
                "motor_action":float(action[0]),"post_step":info,"reward":float(reward),"terminal":done}
            f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+"\n")
            table.append({"sample":index,"time_s":row["time_s"],"goal":row["goal"],"phase":row["phase"],
                "motor_action":row["motor_action"],"target_force_N":row["learned_target_normal_N"],
                "drive_m":info["drive_m"],"contact_N":info["normal_sum_N"],"clearance_m":info["clearance_m"],
                "hold_drift_m":info["hold_drift_m"],"floor_support_N":info["floor_support_N"],
                "stage_position_m":info["stage_position_m"],"terminal":done})
            obs=next_obs;index+=1
    with (a.out/"control_trace.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=list(table[0]));w.writeheader();w.writerows(table)
    summary={"case":name,"scenario":scenario.json(),"seed":a.seed+a.case,"policy_sha256":sha256(a.policy),
        "samples":index,"control_period_s":env.control_dt,"physics_period_s":env.dt,
        "success":info["is_success"],"completed":info["completed_goals"],"terminal":info,
        "explanation":"Replay uses learned force/drive targets, bounded analytic tendon servo, scripted vertical stage, simulator truth geometry; six views are semantic vectors, not camera detections."}
    json_write(a.out/"replay_summary.json",summary);env.close();print(json.dumps(summary,indent=2))
if __name__=="__main__":main()
