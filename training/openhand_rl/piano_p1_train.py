"""P1 imitation learning of single articulated finger depth increments.
No musical material; isolated key tests with randomized timing/dynamics.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from dataclasses import asdict
import numpy as np
import torch
from torch import nn
from .piano_p1 import teacher_trial, BASE_Y, BASE_Z
from .piano import PianoKeyParams
from .common import json_write,sha256,provenance

LEVELS=(.065,.11,.16)
# Key threshold-crossing speed, mm/s. Frozen before held-out evaluation.
BANDS=((50.,85.),(88.,135.),(135.,195.))
TRAIN_SEED=20270107
DEV_SEED=20270108
TEST_SEED=20270109
N_INPUT=14
def model():
    return nn.Sequential(nn.Linear(N_INPUT,48),nn.Tanh(),nn.Linear(48,48),nn.Tanh(),nn.Linear(48,1))

def samples(seed,per_level):
    rng=np.random.default_rng(seed)
    jobs=[]
    for level,speed in enumerate(LEVELS):
        for j in range(per_level):
            kwargs=dict(speed=float(speed*rng.uniform(.96,1.04)),on=float(rng.uniform(.13,.23)),
                hold=float(rng.uniform(.38,.52)),base_y=BASE_Y+float(rng.uniform(-.0007,.0007)),
                base_z=BASE_Z+float(rng.uniform(-.0007,.0007)),
                params=PianoKeyParams(downweight_g=float(rng.uniform(47.5,52.5)),
                    upweight_g=float(rng.uniform(23.75,26.25))))
            jobs.append((level,j,kwargs))
    return jobs

def score(result,level):
    vel=result["key_on_velocity_mm_s"]
    lo,hi=BANDS[level]
    return bool(result["success"] and len(vel)==1 and lo<=vel[0]<hi)

def teacher_job(job):
    level,j,kwargs=job
    r=teacher_trial(**kwargs,record=True)
    return level,j,kwargs,r

def policy_fn(m):
    # Real inference on each 5ms controller decision. No reference teacher
    # used to generate actions during inference.
    def fn(x):
        with torch.no_grad():
            return float(m(torch.from_numpy(x)).item())
    return fn

def save_eval(out,filename,results,seed,kind,policy_hash=None):
    rows=[]
    for level,j,kwargs,r in results:
        r={k:v for k,v in r.items() if k not in ("examples","trace")}
        rows.append(dict(level=level,index=j,settings={**kwargs,"params":asdict(kwargs["params"])},
                         band_pass=score(r,level),**r))
    summary={}
    for level in range(3):
        cases=[r for r in rows if r["level"]==level]
        velocities=[r["key_on_velocity_mm_s"][0] for r in cases if len(r["key_on_velocity_mm_s"])==1]
        summary[str(level)]={"count":len(cases),"physical_success":sum(r["success"] for r in cases),
            "band_pass":sum(r["band_pass"] for r in cases),"band":BANDS[level],
            "velocity_min":min(velocities) if velocities else None,"velocity_max":max(velocities) if velocities else None,
            "velocity_median":float(np.median(velocities)) if velocities else None}
    on=[m["latency_ms"] for r in rows for m in r["score"]["matches"] if m["type"]=="key_on"]
    off=[m["latency_ms"] for r in rows for m in r["score"]["matches"] if m["type"]=="key_off"]
    total={"trials":len(rows),"correct_event_trials":sum(r["success"] for r in rows),
           "full_success":sum(r["band_pass"] for r in rows),"expected_events":sum(r["score"]["expected"] for r in rows),
           "matched_events":sum(len(r["score"]["matches"]) for r in rows),
           "missing_events":sum(len(r["score"]["missing"]) for r in rows),
           "extra_events":sum(len(r["score"]["extras"]) for r in rows),
           "peak_contact_N":max(r["peak_N"] for r in rows),
           "force_breach_samples":sum(r["force_breach_samples"] for r in rows),
           "wrong_contact_samples":sum(r["wrong_samples"] for r in rows),
           "non_pad_samples":sum(r["nonpad_samples"] for r in rows),
           "all_rearmed":all(r["rearmed"] for r in rows),
           "on_median_ms":float(np.median(on)), "on_p95_ms":float(np.percentile(on,95)),
           "off_median_ms":float(np.median(off)),"off_p95_ms":float(np.percentile(off,95))}
    report={"schema":"openhand.piano.p1.v1","kind":kind,"seed":seed,"policy_sha256":policy_hash,
            "summary":total,"levels":summary,"provenance":provenance(),"trials":rows}
    json_write(out/filename,report); print(total,summary,flush=True)

def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("--out",type=Path,required=True);a.add_argument("--mode",choices=("train","dev","test"),required=True)
    args=a.parse_args();out=args.out;out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    if args.mode=="train":
        if (out/"policy.pt").exists():raise FileExistsError("policy already trained")
        jobs=samples(TRAIN_SEED,30)
        with ProcessPoolExecutor(max_workers=5) as pool:
            results=list(pool.map(teacher_job,jobs,chunksize=3))
        save_eval(out,"teacher_train.json",results,TRAIN_SEED,"demonstrations")
        examples=[ex for _,_,_,r in results if r["success"] for ex in r["examples"]]
        x=torch.tensor(np.array([e[0] for e in examples]),dtype=torch.float32)
        y=torch.tensor(np.array([e[1] for e in examples]),dtype=torch.float32).reshape(-1,1)
        assert x.shape[1]==N_INPUT,x.shape
        torch.manual_seed(TRAIN_SEED);m=model();opt=torch.optim.AdamW(m.parameters(),lr=.002)
        losses=[]
        for epoch in range(100):
            for ix in torch.randperm(len(x)).split(512):
                loss=nn.functional.mse_loss(m(x[ix]),y[ix])
                opt.zero_grad();loss.backward();opt.step()
            with torch.no_grad():losses.append(float(nn.functional.mse_loss(m(x),y)))
        torch.save(m.state_dict(),out/"policy.pt")
        json_write(out/"training.json",{"seed":TRAIN_SEED,"episodes":len(results),
            "examples":len(examples),"epochs":100,"losses":losses,"model_sha256":sha256(out/"policy.pt"),
            "architecture":"14→48→48→1 Tanh MLP; 5ms depth increment + IK/position servos",
            "provenance":provenance()})
        print("trained",len(examples),losses[0],losses[-1],flush=True)
        return
    seed,per_level=(DEV_SEED,16) if args.mode=="dev" else (TEST_SEED,100)
    m=model();m.load_state_dict(torch.load(out/"policy.pt",map_location="cpu",weights_only=True));m.eval()
    fn=policy_fn(m);results=[]
    for level,j,kw in samples(seed,per_level):
        r=teacher_trial(**kw,policy=fn);results.append((level,j,kw,r))
        if len(results)%30==0:print(args.mode,len(results),flush=True)
    save_eval(out,args.mode+".json",results,seed,args.mode,sha256(out/"policy.pt"))
if __name__=="__main__":main()
