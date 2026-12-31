"""Evaluate saved SAC checkpoints or baselines on the same repeatable holdout scenarios."""
from __future__ import annotations
import argparse,csv,json
from pathlib import Path
import numpy as np
from .env import OpenHandEnv,MAX_DELTA,DEFAULT_CONTROL_DT
from .model import Scenario,CAMERAS,reference_drive,sample_scenario
from .common import json_write,provenance,sha256

def fixture_scenarios(seed=12345,episodes=6):
    # Same exact object and input reference with different friction (V2).
    fixed=[
       ("v2_low",Scenario(friction=.08)),("v2_high",Scenario(friction=.8)),
       ("v2_offset",Scenario(friction=.8,offset_x=.008,offset_y=.004)),
       ("heavy",Scenario(friction=.5,mass=.25,radius=.032,offset_x=-.004)),
    ]
    rng=np.random.default_rng(seed)
    return fixed+[(f"holdout_{i:03d}",sample_scenario(rng)) for i in range(episodes)]

def fixed(env,obs):
    target=reference_drive(env.elapsed+env.control_dt)
    return np.array([np.clip((target-env.command)/(MAX_DELTA*env.control_dt/DEFAULT_CONTROL_DT),-1,1)],dtype=np.float32)
def force_heuristic(env,obs):
    # Inputs are only noisy observations, no mass/friction/true pose. A deliberately simple reference.
    if env.elapsed<.25:return np.zeros(1,dtype=np.float32)
    f=obs["force_history"][-9:-5]*12.
    err=4.5-f.sum()
    return np.array([np.clip(.22*err,-1,1)],dtype=np.float32)
def rollout(env,scenario,fn,seed):
    obs,info=env.reset(seed=seed,options={"scenario":scenario})
    total=0.;trace=[];done=False
    while not done:
        a=fn(env,obs)
        obs,r,terminated,truncated,info=env.step(a)
        total+=r;done=terminated or truncated
        trace.append({k:info.get(k) for k in ("time_s","drive_m","tension_N","normal_sum_N",
                "clearance_m","total_shift_m","floor_support_N")}|{"reward":float(r)})
    reason=("success" if info.get("is_success") else "no_lift_or_ground_support"
            if info.get("hold_floor") or (info.get("min_hold_clearance_m") or 0)<=.008
            else "hold_drift" if (info.get("hold_max_shift_m") or 0)>=.003
            else "relative_slip" if (info.get("total_shift_m") or 0)>=.015 else "other")
    return {"success":bool(info.get("is_success",False)),"failure_reason":reason,"reward":float(total),
            **{k:info.get(k) for k in ("clearance_m","min_hold_clearance_m","hold_max_shift_m",
                        "total_shift_m","peak_normal_N","max_branch_spread_mm","hold_floor")}},trace
def main(argv=None):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--method",choices=["fixed","force","noop","random","sac"],default="fixed")
    p.add_argument("--run-dir",type=Path,help="Trusted SAC run containing run_config.json/model.zip")
    p.add_argument("--out",type=Path,required=True);p.add_argument("--seed",type=int,default=10001)
    p.add_argument("--episodes",type=int,default=6,help="Additional randomized holdout cases (plus 4 fixed fixtures)")
    p.add_argument("--device",default="cpu");p.add_argument("--dt",type=float,default=.002)
    a=p.parse_args(argv)
    if a.out.exists() and any(a.out.iterdir()):raise FileExistsError("Choose a fresh evaluation directory.")
    a.out.mkdir(parents=True,exist_ok=True);rng=np.random.default_rng(a.seed)
    checkpoint_hash=None
    if a.method=="sac":
        if a.run_dir is None:p.error("--run-dir required with --method sac")
        from stable_baselines3 import SAC
        cfg=json.loads((a.run_dir/"run_config.json").read_text())
        ec=cfg["environment"]
        model=SAC.load(a.run_dir/"model.zip",device=a.device)
        checkpoint_hash=sha256(a.run_dir/"model.zip")
        choose=lambda env,obs:model.predict(obs,deterministic=True)[0]
    else:
        ec={"mode":"force","randomize":False,"dt":a.dt}
        choose={"fixed":fixed,"force":force_heuristic,"noop":lambda env,obs:np.zeros(1,dtype=np.float32),"random":lambda env,obs:rng.uniform(-1,1,1).astype(np.float32)}[a.method]
    env=OpenHandEnv(**ec);results=[];traces=[]
    try:
        for i,(name,scenario) in enumerate(fixture_scenarios(a.seed,a.episodes)):
            row,trace=rollout(env,scenario,choose,a.seed+i)
            results.append({"case":name,"scenario":scenario.json(),**row})
            traces.extend({"case":name,**t} for t in trace)
    finally:env.close()
    if traces:
        with (a.out/"trajectory.csv").open("w",newline="") as f:
            w=csv.DictWriter(f,fieldnames=list(traces[0]));w.writeheader();w.writerows(traces)
    summary={"method":a.method,"cases":len(results),"successes":sum(r["success"] for r in results),
            "success_rate":sum(r["success"] for r in results)/len(results),"seed":a.seed,
            "mean_reward":float(np.mean([r["reward"] for r in results])),"checkpoint_sha256":checkpoint_hash,
            "provenance":provenance(),"results":results}
    json_write(a.out/"evaluation.json",summary);print({k:v for k,v in summary.items() if k not in ("results","provenance")})
    return summary
if __name__=="__main__":main()
