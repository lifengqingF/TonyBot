"""T2 learned force-feedback pinch controller from physical demonstrations."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import torch
from torch import nn
from .thumb_pinch import run_pinch,ObjectSpec
from .common import json_write,sha256,provenance

TRAIN_SEED=20270126
DEV_SEED=20270127
TEST_SEED=20270128
def specs(seed,num):
    rng=np.random.default_rng(seed)
    return [ObjectSpec(half=float(rng.uniform(.0055,.0065)),mass=float(rng.uniform(.007,.015)),
        friction=float(rng.uniform(.8,1.0)),dx=float(rng.uniform(-.00035,.00035)),
        dy=float(rng.uniform(-.00030,.00030))) for _ in range(num)]

class PinchNet(nn.Module):
    def __init__(self):
        super().__init__()
        self.register_buffer("scale",torch.tensor([1.,30.,1.,1.,1.,8.,20.,5.]))
        self.net=nn.Sequential(nn.Linear(8,48),nn.Tanh(),nn.Linear(48,48),nn.Tanh(),nn.Linear(48,1))
    def forward(self,x):
        return self.net(x/self.scale)

POLICY=None
RECORD=False
def init_worker(path,record):
    global POLICY,RECORD
    RECORD=record;torch.set_num_threads(1);POLICY=None
    if path is not None:
        net=PinchNet();net.load_state_dict(torch.load(path,map_location="cpu",weights_only=True));net.eval()
        def fn(x):
            with torch.no_grad():return float(net(torch.from_numpy(x)).item())
        POLICY=fn
def work(spec):
    return run_pinch(spec,policy=POLICY,record=RECORD)
def summary(rows):
    lifts=[r["lift_m"]*1000 for r in rows]
    acquired=[r["acquired_s"] for r in rows if r["acquired_s"] is not None]
    return {"trials":len(rows),"success":sum(r["success"] for r in rows),
       "acquired":sum(r["acquired_s"] is not None and r["acquired_s"]<1 for r in rows),
       "returned_released":sum(r["returned_released"] for r in rows),
       "peak_pad_N":max(r["peak_per_pad_N"] for r in rows),"peak_pair_N":max(r["peak_pair_N"] for r in rows),
       "force_breach_samples":sum(r["force_breach_samples"] for r in rows),
       "wrong_object_contacts":sum(r["wrong_object_contacts"] for r in rows),
       "inter_finger_contacts":sum(r["inter_finger_contacts"] for r in rows),
       "hand_table_contacts":sum(r["hand_table_contacts"] for r in rows),
       "min_lift_mm":min(lifts),"median_lift_mm":float(np.median(lifts)),
       "max_hold_slip_mm":1000*max(r["hold_slip_m"] for r in rows),
       "min_hold_valid_fraction":min(r["hold_good_samples"]/max(1,r["hold_samples"]) for r in rows),
       "median_acquire_s":float(np.median(acquired)) if acquired else None,
       "p95_acquire_s":float(np.percentile(acquired,95)) if acquired else None}
def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--mode",choices=("train","dev","test"),required=True);ap.add_argument("--workers",type=int,default=6)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    torch.set_num_threads(1)
    if a.mode=="train":
        if (a.out/"pinch_policy.pt").exists():raise FileExistsError("policy exists")
        seed,num,path,record=TRAIN_SEED,100,None,True
    else:
        seed,num=(DEV_SEED,24) if a.mode=="dev" else (TEST_SEED,100)
        path=a.out/"pinch_policy.pt";record=False
        if (a.out/(a.mode+".json")).exists():raise FileExistsError(a.mode)
    rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(path,record)) as pool:
        for r in pool.map(work,specs(seed,num),chunksize=1):
            rows.append(r)
            if len(rows)%20==0:print(a.mode,len(rows),"/",num,flush=True)
    s=summary(rows);print(s,flush=True)
    json_write(a.out/("teacher_train.json" if record else a.mode+".json"),
        {"schema":"openhand.thumb.t2.v1","mode":a.mode,"seed":seed,"summary":s,
         "policy_sha256":sha256(path) if path else None,"source":provenance(),
         "cases":[{k:v for k,v in r.items() if k not in ("examples","trace")} for r in rows],
         "scope":"Small low-profile rectangular block; physical free joint; actual palm lift with contact-feedback index gap; fixed thumb opposition pose. No hardware."})
    if record:
        examples=[e for r in rows if r["success"] for e in r["examples"]]
        x=torch.tensor(np.array([e[0] for e in examples]),dtype=torch.float32)
        y=torch.tensor(np.array([e[1] for e in examples]),dtype=torch.float32).reshape(-1,1)
        np.savez_compressed(a.out/"pinch_demonstrations.npz",obs=x.numpy(),action=y.numpy())
        torch.manual_seed(TRAIN_SEED);net=PinchNet();opt=torch.optim.AdamW(net.parameters(),lr=.002)
        losses=[]
        for epoch in range(70):
            for ix in torch.randperm(len(x)).split(1024):
                pred=net(x[ix]);target=y[ix]
                # Give acquisition (large action) extra coverage.
                weight=1+5*torch.abs(target)
                loss=torch.mean(weight*(pred-target)**2)
                opt.zero_grad();loss.backward();opt.step()
            with torch.no_grad():losses.append(float(nn.functional.mse_loss(net(x),y)))
        torch.save(net.state_dict(),a.out/"pinch_policy.pt")
        json_write(a.out/"training.json",{"seed":seed,"examples":len(examples),"teacher_episodes":len(rows),
            "teacher_successes":s["success"],"epochs":70,"losses":losses,"model_sha256":sha256(a.out/"pinch_policy.pt"),
            "architecture":"8 normalized semantic/contact features, 48-48 tanh MLP, 5ms learned gap increment; outer palm trajectory/IK analytical",
            "source":provenance()})
        print("trained",len(examples),losses[0],losses[-1],flush=True)
if __name__=="__main__":main()
