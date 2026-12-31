"""T1 thumb-specific imitation learner and independent velocity-band tests.

Actual articulated thumb and full five-digit hand in MuJoCo, physical key
contacts. Analytic wrist planner; thumb-specific MLP learned from measured
teacher trajectory observations and applied depth increments. Other digits
retain their prior learned controller.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
import numpy as np
import torch
from torch import nn
from .piano import PianoKeyParams,piano_geometry
from .piano_p4 import KEY_MIN,KEY_MAX,run_groups,model
from .piano_p1_train import BANDS,N_INPUT
from .common import json_write,sha256,provenance

SPEEDS={False:(.065,.11,.15),True:(.06,.10,.14)}
TRAIN_SEED=20270123
DEV_SEED=20270124
TEST_SEED=20270125

class Teacher(nn.Module):
    def forward(self,x):
        return torch.where(x[...,0:1]>.5,-x[...,1:2],torch.ones_like(x[...,0:1])*.8)

def samples(seed,per_cohort):
    rng=np.random.default_rng(seed);keys=piano_geometry(KEY_MIN,KEY_MAX)
    cohorts=[]
    for black in (False,True):
        choices=[k.midi for k in keys if (not k.white)==black]
        for level in range(3):
            for i in range(per_cohort):
                n=int(rng.choice(choices));speed=float(SPEEDS[black][level]*rng.uniform(.97,1.03))
                yaw=float(rng.choice([-1,1])*rng.uniform(.16,.30))
                params=PianoKeyParams(downweight_g=float(rng.uniform(47.5,52.5)),
                   upweight_g=float(rng.uniform(23.75,26.25)))
                cohorts.append((black,level,i,n,yaw,speed,params))
    return cohorts

NET=None
THUMB=None
RECORD=False
def init_worker(p1,thumb,record):
    global NET,THUMB,RECORD
    torch.set_num_threads(1);NET=model()
    NET.load_state_dict(torch.load(p1,map_location="cpu",weights_only=True));NET.eval()
    RECORD=record
    if thumb is None:THUMB=Teacher()
    else:
        THUMB=model();THUMB.load_state_dict(torch.load(thumb,map_location="cpu",weights_only=True));THUMB.eval()
def worker(case):
    black,level,i,n,yaw,speed,params=case
    r=run_groups([[(0,n,yaw,speed)]],NET,params=params,opposed_thumb=True,thumb_net=THUMB,record_thumb=RECORD)
    velocity=[e["velocity_mm_s"] for e in r["events"] if e["type"]=="key_on"]
    lo,hi=BANDS[level]
    return {"black":black,"level":level,"index":i,"note":n,"commanded_speed_m_s":speed,"yaw_rad":yaw,
        "params":asdict(params),"full_success":bool(r["success"] and len(velocity)==1 and lo<=velocity[0]<hi),
        "velocity_mm_s":velocity,**{k:v for k,v in r.items() if k!="trace"}}
def summarize(rows):
    per={}
    for black in (False,True):
        for level in range(3):
            cases=[r for r in rows if r["black"]==black and r["level"]==level]
            v=[r["velocity_mm_s"][0] for r in cases if len(r["velocity_mm_s"])==1]
            per[("black" if black else "white")+f"_{level}"]={"count":len(cases),"full_success":sum(r["full_success"] for r in cases),
                "physical_success":sum(r["success"] for r in cases),"band":BANDS[level],
                "velocity_min":min(v,default=None),"velocity_max":max(v,default=None),"velocity_median":float(np.median(v)) if v else None}
    ons=[m["latency_ms"] for r in rows for m in r["score"]["matches"] if m["type"]=="key_on"]
    off=[m["latency_ms"] for r in rows for m in r["score"]["matches"] if m["type"]=="key_off"]
    return {"trials":len(rows),"full_success":sum(r["full_success"] for r in rows),"physical_success":sum(r["success"] for r in rows),
       "expected_events":sum(r["score"]["expected"] for r in rows),"matched_events":sum(len(r["score"]["matches"]) for r in rows),
       "missing_events":sum(len(r["score"]["missing"]) for r in rows),"extra_events":sum(len(r["score"]["extras"]) for r in rows),
       "peak_contact_N":max(r["peak_N"] for r in rows),"force_breach_samples":sum(r["force_breach_samples"] for r in rows),
       "wrong_contacts":sum(r["wrong_contacts"] for r in rows),"nonpad_contacts":sum(r["nonpad_contacts"] for r in rows),
       "inter_finger_contacts":sum(r["inter_finger_contacts"] for r in rows),"all_rearmed":all(r["rearmed"] for r in rows),
       "on_median_ms_after_ready":float(np.median(ons)) if ons else None,
       "on_p95_ms_after_ready":float(np.percentile(ons,95)) if ons else None,
       "off_median_ms":float(np.median(off)) if off else None,"off_p95_ms":float(np.percentile(off,95)) if off else None,
       "cohorts":per}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--p1",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--mode",choices=("train","dev","test"),required=True)
    p.add_argument("--workers",type=int,default=6);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    if a.mode=="train":
        if (a.out/"thumb_policy.pt").exists():raise FileExistsError("thumb policy already trained")
        seed,per=TRAIN_SEED,20;path=None;record=True
    else:
        seed,per=(DEV_SEED,8) if a.mode=="dev" else (TEST_SEED,50)
        path=a.out/"thumb_policy.pt";record=False
        if (a.out/(a.mode+".json")).exists():raise FileExistsError(a.mode)
    jobs=samples(seed,per);rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(a.p1,path,record)) as pool:
        for i,r in enumerate(pool.map(worker,jobs,chunksize=1)):
            rows.append(r)
            if (i+1)%20==0:print(a.mode,i+1,"/",len(jobs),flush=True)
    summary=summarize(rows)
    filename="teacher_train.json" if record else a.mode+".json"
    json_write(a.out/filename,{"schema":"openhand.piano.thumb.t1.v1","mode":a.mode,"seed":seed,
        "summary":summary,"p1_sha256":sha256(a.p1),"thumb_policy_sha256":sha256(path) if path else None,
        "source":provenance(),"cases":[{k:v for k,v in r.items() if k!="thumb_examples"} for r in rows],
        "scope":"Actual thumb contact and applied learned depth command; analytic wrist and IK, nominal sim only."})
    print(summary,flush=True)
    if record:
        ex=[x for r in rows if r["full_success"] for x in r["thumb_examples"]]
        x=torch.tensor(np.array([v[0] for v in ex]),dtype=torch.float32)
        y=torch.tensor(np.array([v[1] for v in ex]),dtype=torch.float32).reshape(-1,1)
        assert x.shape[1]==N_INPUT
        np.savez_compressed(a.out/"thumb_demonstrations.npz",obs=x.numpy(),action=y.numpy())
        torch.manual_seed(TRAIN_SEED);m=model();opt=torch.optim.AdamW(m.parameters(),lr=.002)
        losses=[]
        for epoch in range(100):
            for idx in torch.randperm(len(x)).split(512):
                loss=nn.functional.mse_loss(m(x[idx]),y[idx]);opt.zero_grad();loss.backward();opt.step()
            with torch.no_grad():losses.append(float(nn.functional.mse_loss(m(x),y)))
        torch.save(m.state_dict(),a.out/"thumb_policy.pt")
        json_write(a.out/"training.json",{"seed":seed,"examples":len(ex),"teacher_episodes":len(rows),
           "teacher_full_success":summary["full_success"],"epochs":100,"losses":losses,
           "architecture":"14-48-48-1 Tanh independently trained thumb depth increments, 5ms",
           "model_sha256":sha256(a.out/"thumb_policy.pt"),"p1_unchanged_sha256":sha256(a.p1),"provenance":provenance()})
        print("trained",len(ex),losses[0],losses[-1],flush=True)
if __name__=="__main__":main()
