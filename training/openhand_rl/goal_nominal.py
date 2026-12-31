"""Preregistered 20-case nominal suite for V3: independent seed, same goal criteria."""
from __future__ import annotations
import argparse, json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from .model import Scenario
from .common import json_write, sha256
from .goal_env import GOALS

def nominal_cases(seed=20270101):
    rng=np.random.default_rng(seed)
    return [(f"nominal_{i:03d}",Scenario(friction=float(rng.uniform(.75,1.05)),
        mass=float(rng.uniform(.075,.125)),radius=float(rng.uniform(.029,.031)),
        offset_x=float(rng.uniform(-.001,.001)),offset_y=float(rng.uniform(-.001,.001)),
        force_noise=.015)) for i in range(20)]

def worker(args):
    import torch
    from . import goal_train as gt
    cases, seed, model, bc_model, path=args
    torch.set_num_threads(1)
    gt.fixture_scenarios=lambda s,n:cases
    report=gt.report_eval(gt.GoalSAC.load(model,device="cpu"),path,seed=seed,
                         bc_model=gt.GoalSAC.load(bc_model,device="cpu"))
    return report["cases"]

def summarize(results):
    rows=[]
    for m in ("fixed","force","goal_bc","goal_sac"):
        for g in (*GOALS,"SEQUENCE"):
            group=[x for x in results if x["method"]==m and x["goal"]==g]
            assert len(group)==20 and len({x["case"] for x in group})==20
            wins=[x for x in group if x["success"]];times=[x["completion_s"] for x in wins]
            reasons={}
            for x in group:
                if not x["success"]:reasons[x["reason"] or "unknown"]=reasons.get(x["reason"] or "unknown",0)+1
            forces=[x["peak_normal_N"] for x in group if x["peak_normal_N"] is not None]
            rows.append({"method":m,"goal":g,"cases":len(group),"successes":len(wins),
                "median_success_s":float(np.median(times)) if times else None,
                "p95_success_s":float(np.percentile(times,95)) if times else None,
                "median_peak_normal_N":float(np.median(forces)) if forces else None,
                "drops":sum(x["drop"] for x in group),"unsafe":sum(x["unsafe"] for x in group),
                "failure_reasons":reasons})
    return rows

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--run",type=Path,required=True);p.add_argument("--out",type=Path,required=True)
    p.add_argument("--seed",type=int,default=20270101);p.add_argument("--workers",type=int,default=4)
    a=p.parse_args()
    if a.out.exists():raise FileExistsError(a.out)
    a.out.mkdir(parents=True)
    state=json.loads((a.run/"state.json").read_text());assert state["status"]=="complete"
    model=a.run/state["latest"]/"model.zip";bc=a.run/"bc_model.zip"
    assert state["model_sha256"]==sha256(model)
    cases=nominal_cases(a.seed)
    json_write(a.out/"scenarios.json",{"seed":a.seed,"cases":[{"case":n,"scenario":s.json()} for n,s in cases]})
    args=[(cases[i:i+5],a.seed+i,model,bc,a.out/f"shard-{i//5}.json") for i in range(0,20,5)]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:out=list(pool.map(worker,args))
    results=[v for shard in out for v in shard];summary=summarize(results)
    gates={m:all(r["successes"]>=16 and r["drops"]==0 and r["unsafe"]==0 for r in summary if r["method"]==m) for m in ("fixed","force","goal_bc","goal_sac")}
    json_write(a.out/"nominal_evaluation.json",{"seed":a.seed,"model_sha256":sha256(model),
        "bc_sha256":sha256(bc),"summary":summary,"gates":gates,"cases":results,
        "notes":"20 fresh nominal cases sampled before stress results. All failures, including invalid starts, counted. 16/20 per goal and sequence, no drops or unsafe releases. No hardware validation."})
    print(json.dumps({"summary":summary,"gates":gates},indent=2))
if __name__=="__main__":main()
