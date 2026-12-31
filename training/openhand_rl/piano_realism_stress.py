"""R0 compare ideal and randomized actuator/sensor assumptions without changing acceptance."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from dataclasses import asdict
import numpy as np
from . import piano_scale_bridge as b
from .piano import PianoKeyParams
from .piano_realism import Realism,RealisticTendonPiano
from .common import json_write,provenance,sha256

def episode(job):
    i,seed,params,yaw,gap,profile=job
    factory=None if profile is None else lambda p,roll:RealisticTendonPiano(p,roll_net=roll,profile=profile,seed=seed)
    bridge=b.Bridge(*b.NETS,params,seed,initial_yaw=yaw,plant_factory=factory)
    row=bridge.run(gap=gap,follow=gap,sequence=True,fast=True,early_mm=25,early_yaw=.10,
        cross_time=.015,cross_arch=.012,recovery_time=.025,recovery_prep=.60,index_lift=-.545,
        release_boost=3,park_index=True,handoff=True,quick_release=True)
    if i:row.pop('trace')
    if profile is not None:row['realism']=bridge.p.realism_report()
    return row
def main():
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','wrist','out'):a.add_argument('--'+n,type=Path,required=True)
    a.add_argument('--seed',type=int,required=True);a.add_argument('--gap',type=float,default=.333);a.add_argument('--count',type=int,default=8);a.add_argument('--workers',type=int,default=4)
    cfg=a.parse_args();paths=(cfg.p1,cfg.short,cfg.thumb,cfg.wrist)
    rng=np.random.default_rng(cfg.seed);real_rng=np.random.default_rng(cfg.seed+100000)
    ideal_jobs=[];real_jobs=[]
    for i in range(cfg.count):
        params=PianoKeyParams(downweight_g=float(rng.uniform(44,56)),upweight_g=float(rng.uniform(20,30)));yaw=float(rng.uniform(.16,.21))
        common=(i,cfg.seed+i,params,yaw,cfg.gap);ideal_jobs.append((*common,None));real_jobs.append((*common,Realism.sample(real_rng)))
    with ProcessPoolExecutor(max_workers=cfg.workers,initializer=b.init_worker,initargs=paths) as pool:
        ideal=list(pool.map(episode,ideal_jobs));print('IDEAL',sum(r['success'] for r in ideal),'/',len(ideal),flush=True)
        rows=[]
        for i,r in enumerate(pool.map(episode,real_jobs)):
            rows.append(r);print(i,r['success'],r['failure'],r['observed'],r['inter'],flush=True)
        json_write(cfg.out,dict(source=provenance(),seed=cfg.seed,gap=cfg.gap,count=cfg.count,
            ideal=ideal,realistic=rows,ideal_pass=sum(r['success'] for r in ideal),realistic_pass=sum(r['success'] for r in rows),
            policy_sha256=[sha256(p) for p in paths]))
if __name__=='__main__':main()
