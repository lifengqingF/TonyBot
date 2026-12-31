"""Adapt normal-digit policy to shorter fixed-palm geometry, preserve P1 and T1."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
import torch
from torch import nn
from .piano_thumb_t3 import FixedTask,fixtures,crossover,model
from .common import json_write,sha256,provenance
TRAIN_SEED=20270131
class Teacher(nn.Module):
    def forward(self,x):
        return torch.where(x[...,0:1]>.5,-x[...,1:2],torch.ones_like(x[...,0:1])*.8)
THUMB=None
def init_worker(thumb):
    global THUMB
    torch.set_num_threads(1);THUMB=model();THUMB.load_state_dict(torch.load(thumb,map_location="cpu",weights_only=True));THUMB.eval()
def work(job):
    mode,j,notes,level,speeds,cues,params,yaw=job
    if mode=="thumb_under":r=crossover(Teacher(),THUMB,params,notes,yaw,record_normal=True)
    else:
        task=FixedTask(Teacher(),THUMB,params,notes,yaw,record_normal=True)
        try:task.play(cues,speeds)
        except ValueError as e:task.error=str(e)
        r=task.report()
    return mode,j,r
def main():
    p=argparse.ArgumentParser();p.add_argument("--p1",type=Path,required=True);p.add_argument("--thumb",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True);p.add_argument("--workers",type=int,default=6);a=p.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    if (a.out/"normal_short_reach_policy.pt").exists():raise FileExistsError("policy exists")
    torch.set_num_threads(1)
    jobs=fixtures(TRAIN_SEED,9);rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(a.thumb,)) as pool:
        for m,j,r in pool.map(work,jobs,chunksize=1):
            rows.append((m,j,r))
            if len(rows)%10==0:print("teacher",len(rows),"/",len(jobs),flush=True)
    ex=[e for m,j,r in rows if r["success"] for e in r["normal_examples"]]
    rng=np.random.default_rng(TRAIN_SEED)
    # retain all action transitions and stratify dense samples for CPU.
    if len(ex)>100000:
        ix=rng.choice(len(ex),100000,replace=False);ex=[ex[i] for i in ix]
    x=torch.tensor(np.array([v[0] for v in ex]),dtype=torch.float32);y=torch.tensor(np.array([v[1] for v in ex]),dtype=torch.float32).reshape(-1,1)
    np.savez_compressed(a.out/"short_reach_demonstrations.npz",obs=x.numpy(),action=y.numpy())
    torch.manual_seed(TRAIN_SEED);net=model()
    net.load_state_dict(torch.load(a.p1,weights_only=True,map_location="cpu"))
    opt=torch.optim.AdamW(net.parameters(),lr=.0015);losses=[]
    for epoch in range(70):
        for ix in torch.randperm(len(x)).split(1024):
            loss=nn.functional.mse_loss(net(x[ix]),y[ix]);opt.zero_grad();loss.backward();opt.step()
        with torch.no_grad():losses.append(float(nn.functional.mse_loss(net(x),y)))
    torch.save(net.state_dict(),a.out/"normal_short_reach_policy.pt")
    json_write(a.out/"training.json",{"seed":TRAIN_SEED,"examples":len(ex),"episodes":len(rows),
        "teacher_success":sum(r["success"] for _,_,r in rows),"epochs":70,"losses":losses,
        "original_p1_sha256":sha256(a.p1),"thumb_policy_sha256":sha256(a.thumb),
        "model_sha256":sha256(a.out/"normal_short_reach_policy.pt"),"source":provenance(),
        "architecture":"14-48-48-1 short-reach adaptation initialized from P1, physical teacher rollout; T1 unchanged"})
    json_write(a.out/"teacher_train.json",{"cases":[{"mode":m,"index":j,**{k:v for k,v in r.items() if k not in ("trace","normal_examples")}} for m,j,r in rows]})
    print("adapted",len(ex),losses[0],losses[-1],sum(r["success"] for _,_,r in rows),flush=True)
if __name__=="__main__":main()
