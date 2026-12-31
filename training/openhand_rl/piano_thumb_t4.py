"""T4 new thumb and mobile wrist, accelerated analytic clearance planning.

Physical reachability screens and measured servo settle; normal P1 and
short-reach T3 digits plus separate thumb policy. No audio. The hand and
keys remain real dynamics; static screening never modifies live data.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from dataclasses import asdict
import numpy as np
import torch
from torch import nn
from .piano_p4 import fixtures as p4_fixtures,run_groups,summarize,MODES,model
from .common import json_write,sha256,provenance

TRAIN_SEED=20270136
DEV_SEED=20270137
TEST_SEED=20270138
class Teacher(nn.Module):
    def forward(self,x):return torch.where(x[...,0:1]>.5,-x[...,1:2],torch.ones_like(x[...,0:1])*.8)
def fixtures(seed,per):
    # Same established 32-key palm movement task families; half pair groups
    # deliberately use the distinct thumb morphology, not two normal digits.
    out=[]
    for mode,i,groups,params in p4_fixtures(seed,per):
        if mode in ("black_pair","mixed_pair") and i%2==0:
            groups=[[(d,n,yaw,speed) for d,(_,n,yaw,speed) in zip((0,1),g)] for g in groups]
        out.append((mode,i,groups,params))
    return out

P1=None;SHORT=None;THUMB=None;RECORD=False
def load(path):
    net=model();net.load_state_dict(torch.load(path,map_location="cpu",weights_only=True));net.eval();return net
def init_worker(p1,short,thumb,record):
    global P1,SHORT,THUMB,RECORD
    torch.set_num_threads(1);P1=load(p1);SHORT=load(short)
    THUMB=Teacher() if thumb is None else load(thumb);RECORD=record
def work(job):
    mode,i,groups,params=job
    r=run_groups(groups,P1,params=params,opposed_thumb=True,thumb_net=THUMB,short_net=SHORT,
                 adaptive_geometry=True,adaptive_motion=True,record_thumb=RECORD)
    return {"mode":mode,"index":i,"params":asdict(params),**{k:v for k,v in r.items() if k!="trace"}}
def t4_summary(rows):
    s=summarize(rows)
    ts=[t for r in rows for t in r["targets"] if t["digit"]==0]
    s["thumb_targets"]=len(ts);s["thumb_black_targets"]=sum(t["black"] for t in ts)
    s["thumb_white_targets"]=sum(not t["black"] for t in ts)
    s["thumb_onsets"]=sum(t["actual_on_pose"] is not None for t in ts)
    return s
def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--p1",type=Path,required=True);ap.add_argument("--short",type=Path,required=True)
    ap.add_argument("--thumb",type=Path,required=True);ap.add_argument("--out",type=Path,required=True)
    ap.add_argument("--mode",choices=("train","dev","test","transfer_dev"),required=True);ap.add_argument("--workers",type=int,default=6)
    a=ap.parse_args();a.out.mkdir(parents=True,exist_ok=True);torch.set_num_threads(1)
    if a.mode=="train":seed,per,thumb,record=TRAIN_SEED,20,None,True
    elif a.mode=="transfer_dev":seed,per,thumb,record=20270135,5,a.thumb,False
    elif a.mode=="dev":seed,per,thumb,record=DEV_SEED,6,a.out/"thumb_mobile_policy.pt",False
    else:seed,per,thumb,record=TEST_SEED,25,a.out/"thumb_mobile_policy.pt",False
    filename="teacher_train.json" if record else a.mode+".json"
    if (a.out/filename).exists():raise FileExistsError(a.out/filename)
    jobs=fixtures(seed,per);rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(a.p1,a.short,thumb,record)) as pool:
        for r in pool.map(work,jobs,chunksize=1):
            rows.append(r)
            if len(rows)%10==0:print(a.mode,len(rows),"/",len(jobs),flush=True)
    s=t4_summary(rows);by={m:t4_summary([r for r in rows if r["mode"]==m]) for m in MODES}
    json_write(a.out/filename,{"schema":"openhand.thumb.t4.v1","mode":a.mode,"seed":seed,"summary":s,"by_mode":by,
       "p1_sha256":sha256(a.p1),"short_sha256":sha256(a.short),
       "thumb_policy_sha256":sha256(thumb) if thumb else None,"source":provenance(),
       "cases":[{k:v for k,v in r.items() if k!="thumb_examples"} for r in rows],
       "scope":"Physical 25-axis new thumb, analytic adaptive palm clearance and reach screening; low-level learned digit policy. No real hardware."})
    print(s,{m:{k:v for k,v in r.items() if k in ("episodes","full_success","requested_presses","matched_events","wrong_contacts","inter_finger_contacts","max_simultaneous_skew_ms")} for m,r in by.items()},flush=True)
    if record:
        ex=[v for r in rows if r["success"] for v in r["thumb_examples"]]
        x=torch.tensor(np.array([v[0] for v in ex]),dtype=torch.float32);y=torch.tensor(np.array([v[1] for v in ex]),dtype=torch.float32).reshape(-1,1)
        assert len(x)>1000
        np.savez_compressed(a.out/"thumb_mobile_demonstrations.npz",obs=x.numpy(),action=y.numpy())
        torch.manual_seed(TRAIN_SEED);net=load(a.thumb);net.train();opt=torch.optim.AdamW(net.parameters(),lr=.0015)
        losses=[]
        for e in range(85):
            for ix in torch.randperm(len(x)).split(512):
                loss=nn.functional.mse_loss(net(x[ix]),y[ix]);opt.zero_grad();loss.backward();opt.step()
            with torch.no_grad():losses.append(float(nn.functional.mse_loss(net(x),y)))
        torch.save(net.state_dict(),a.out/"thumb_mobile_policy.pt")
        json_write(a.out/"training.json",{"seed":seed,"examples":len(ex),"teacher_episodes":len(rows),
            "teacher_success":s["full_success"],"epochs":85,"losses":losses,
            "original_thumb_sha256":sha256(a.thumb),"model_sha256":sha256(a.out/"thumb_mobile_policy.pt"),
            "source":provenance(),"architecture":"14-48-48-1, adapted prior thumb on actual mobile/short/mixed reach teacher traces"})
        print("trained",len(ex),losses[0],losses[-1],flush=True)
if __name__=="__main__":main()
