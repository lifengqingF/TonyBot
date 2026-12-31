"""T7 fixed-clock transition development and evaluation. Numeric cues only."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from dataclasses import asdict
import numpy as np
import torch
from .piano_thumb_t4 import load,fixtures
from .piano_thumb_t6 import analyze
from .piano_p4 import run_groups
from .common import json_write,sha256,provenance
DEV=20270153
TEST=20270151
def cases(seed,per):
    # Same randomized geometry classes as T4. Both groups are immutable on one physics clock.
    jobs=[]
    for mode,i,groups,params in fixtures(seed,per):
        groups=[[(d,n,yaw,.12) for d,n,yaw,_ in g] for g in groups[:2]]
        patterns=[]
        for group in groups:
            ds=[t[0] for t in group]
            held=ds[0]
            pattern=[(0.,.56,[held])]
            if len(ds)>1:
                others=[d for d in ds if d!=held]
                pattern.extend([(0.,.16,others),(.36,.16,others)])
            patterns.append(pattern)
        jobs.append((mode,i,groups,patterns,params))
    return jobs
def run(job,p1,short,thumb,gap,strategy):
    fast=strategy!="serial"
    mode,i,groups,patterns,params=job
    starts=[2.2,2.2+.56+gap]
    r=run_groups(groups,p1,params=params,opposed_thumb=True,thumb_net=thumb,short_net=short,
        adaptive_motion=True,adaptive_geometry=True,timed_phrases=patterns,global_starts=starts,fast_transition=fast,overlap_transition=strategy=="overlap")
    s=analyze(r);expected=sum(len(x[2]) for pat in patterns for x in pat)
    s['requested_presses']=expected;s['rhythm_gate']=bool(s['rhythm_gate'] and s['presses']==expected and s['phase_count']==2)
    s['deadline_misses']=sum(d['slack_s']<-.001000001 for d in r['deadlines'])
    s['minimum_slack_s']=min((d['slack_s'] for d in r['deadlines']),default=None)
    # First post-transition onset precision measured against original absolute start.
    matches=[m for m in r['score']['matches'] if m['type']=='key_on' and abs(m['cue_s']-(starts[1]-.105))<1e-7]
    s['boundary_on_errors_ms']=[1000*(m['actual_s']-starts[1]) for m in matches]
    r.pop('trace');r.pop('thumb_examples')
    return dict(mode=mode,index=i,gap_s=gap,fast=fast,strategy=strategy,summary=s,case=r,params=asdict(params),planned_starts=starts)
NETS=None
def init_worker(p1,short,thumb):
    global NETS
    torch.set_num_threads(1);NETS=[load(n) for n in (p1,short,thumb)]
def work(args):
    job,gap,fast=args
    return run(job,*NETS,gap,fast)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--seed',type=int,choices=(DEV,TEST),required=True);p.add_argument('--per',type=int,required=True)
    p.add_argument('--gaps',type=float,nargs='+',required=True);p.add_argument('--strategies',nargs='+',choices=['serial','fast','overlap'],required=True)
    p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    jobs=cases(a.seed,a.per);rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(a.p1,a.short,a.thumb)) as pool:
        for fast in a.strategies:
            for gap in a.gaps:
                start=len(rows)
                rows.extend(pool.map(work,[(job,gap,fast) for job in jobs]))
                block=rows[start:];print(fast,gap,'pass',sum(x['summary']['rhythm_gate'] for x in block),'/',len(block),'deadline_misses',sum(x['summary']['deadline_misses'] for x in block),flush=True)
                json_write(a.out,dict(source=provenance(),seed=a.seed,rows=rows,policy_hashes={n:sha256(getattr(a,n)) for n in ('p1','short','thumb')}))
if __name__=='__main__':main()
