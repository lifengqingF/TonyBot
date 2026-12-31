"""S8 train a small phase-state residual with real simulator episodes via CEM."""
from __future__ import annotations
import argparse,json
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np
from . import piano_scale_bridge as b
from .piano import PianoKeyParams
from .common import json_write,provenance,sha256

def episode(job):
    i,seed,params,yaw,gap,w=job
    bridge=b.Bridge(*b.NETS,params,seed,initial_yaw=yaw)
    row=bridge.run(gap=gap,follow=gap,sequence=True,fast=True,early_mm=28,early_yaw=.12,
        cross_time=.015,cross_arch=.012,recovery_time=.02,recovery_prep=.75,index_lift=-.545,
        release_boost=3,release_extra=4,palm_ff=.22 if gap>=.325 else .30,
        palm_ff_damp=.0015 if gap>=.325 else .002,palm_ff_cap=.008,recovery_arch=.006,
        park_index=True,handoff=True,quick_release=True,coord=w)
    if i:row.pop('trace')
    return row

def batch(pool,seed,count,gap,w):
    rng=np.random.default_rng(seed)
    jobs=[]
    for i in range(count):
        params=PianoKeyParams(downweight_g=float(rng.uniform(44,56)),upweight_g=float(rng.uniform(20,30)))
        jobs.append((i,seed+i,params,float(rng.uniform(.16,.21)),gap,w))
    return list(pool.map(episode,jobs))
def score(rows,w):
    # Completion and absence of actual physical contacts dominate action
    # efficiency. No acceptance gate changes or credit for failed episodes.
    return sum(100*r['success']+4*len(r['observed'])-3*r['inter']-12*(r['wrong']+r['nonpad']+r['breach']) for r in rows)-.05*float(np.linalg.norm(w))

def main():
    a=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','wrist','out'):a.add_argument('--'+n,type=Path,required=True)
    a.add_argument('--weights',type=Path);a.add_argument('--thumb-brake',action='store_true');a.add_argument('--anticipatory-brake',action='store_true');a.add_argument('--seed',type=int,required=True);a.add_argument('--gap',type=float,default=.325)
    a.add_argument('--count',type=int,default=6);a.add_argument('--population',type=int,default=8);a.add_argument('--generations',type=int,default=3);a.add_argument('--workers',type=int,default=4)
    cfg=a.parse_args();paths=(cfg.p1,cfg.short,cfg.thumb,cfg.wrist)
    meta=dict(source=provenance(),gap=cfg.gap,seed=cfg.seed,count=cfg.count,policy_sha256=[sha256(p) for p in paths])
    with ProcessPoolExecutor(max_workers=cfg.workers,initializer=b.init_worker,initargs=paths) as pool:
        if cfg.weights:
            w=json.loads(cfg.weights.read_text())['weights'];rs=batch(pool,cfg.seed,cfg.count,cfg.gap,w)
            json_write(cfg.out,dict(**meta,weights=w,rows=rs,passed=sum(r['success'] for r in rs)))
            print('VALIDATION',sum(r['success'] for r in rs),'/',len(rs),flush=True)
            return
        rng=np.random.default_rng(8671);mean=np.array([.25,.35,.15,.15]);sd=np.array([.25,.25,.15,.15])
        if cfg.thumb_brake:
            mean=np.array([0.,.13,.25,.20,.5]);sd=np.array([.018,.06,.13,.12,.30])
        if cfg.anticipatory_brake:
            mean=np.array([0.,.13,.25,.20,.10,.5]);sd=np.array([.01,.045,.13,.10,.12,.28])
        records=[];best=None
        base=batch(pool,cfg.seed,cfg.count,cfg.gap,None)
        print('BASELINE',sum(r['success'] for r in base),'/',len(base),flush=True)
        for gen in range(cfg.generations):
            # Matched physical episodes are used only
            # for optimizer selection; final validation uses disjoint seeds.
            samples=[np.clip(mean,0,1)]+[np.clip(mean+sd*rng.normal(size=len(mean)),0,1) for _ in range(cfg.population-1)]
            if gen==0 and not cfg.thumb_brake and not cfg.anticipatory_brake:samples[0]=np.array([.25,0.,0.,0.])
            if best is not None:samples[0]=np.array(best['weights'])
            gen_rows=[]
            for j,w in enumerate(samples):
                rs=batch(pool,cfg.seed,cfg.count,cfg.gap,w.tolist());s=score(rs,w)
                record=dict(gen=gen,candidate=j,weights=w.tolist(),score=s,passed=sum(r['success'] for r in rs),rows=rs)
                gen_rows.append(record);records.append(record)
                if best is None or s>best['score']:best=record
                print(gen,j,record['passed'],len(rs),round(s,2),np.round(w,3).tolist(),flush=True)
            elite=sorted(gen_rows,key=lambda r:r['score'],reverse=True)[:max(2,cfg.population//3)]
            ew=np.array([r['weights'] for r in elite]);mean=ew.mean(axis=0);sd=np.maximum(.06,.65*sd+.35*ew.std(axis=0))
            json_write(cfg.out,dict(**meta,base=base,records=records,best=dict(weights=best['weights'],score=best['score'],passed=best['passed'])))
            json_write(cfg.out.with_suffix('.weights.json'),dict(**meta,weights=best['weights'],score=best['score'],passed=best['passed']))
if __name__=='__main__':main()
