"""T8 faster physical transition and repeat-aware numeric clock tests."""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from dataclasses import asdict
import torch
from .piano_thumb_t7 import cases as t7_cases
from .piano_thumb_t4 import load
from .piano_thumb_t6 import analyze
from .piano_p4 import run_groups
from .common import json_write,sha256,provenance
def cases(seed,per,repeat):
    jobs=[]
    for mode,i,groups,patterns,params in t7_cases(seed,per):
        if repeat:
            for pat in patterns:
                for j,(t,h,ds) in enumerate(pat):
                    if t>0:pat[j]=(0.25,h,ds)
        jobs.append((mode,i,groups,patterns,params))
    return jobs
NETS=None
def init_worker(p1,short,thumb):
    global NETS
    torch.set_num_threads(1);NETS=[load(n) for n in (p1,short,thumb)]
def work(args):
    job,gap,direct,lead=args;mode,i,groups,patterns,params=job;p1,short,thumb=NETS
    starts=[2.2,2.2+.56+gap]
    r=run_groups(groups,p1,params=params,opposed_thumb=True,thumb_net=thumb,short_net=short,
        adaptive_motion=True,adaptive_geometry=True,timed_phrases=patterns,global_starts=starts,
        fast_transition=True,overlap_transition=True,direct_transition=direct,repeat_lead=lead)
    s=analyze(r);expected=sum(len(x[2]) for pat in patterns for x in pat)
    s['requested_presses']=expected;s['rhythm_gate']=bool(s['rhythm_gate'] and s['presses']==expected and s['phase_count']==2)
    s['deadline_misses']=sum(d['slack_s']<-.001000001 for d in r['deadlines'])
    s['minimum_slack_s']=min((d['slack_s'] for d in r['deadlines']),default=None)
    s['boundary_on_errors_ms']=[1000*(m['actual_s']-starts[1]) for m in r['score']['matches'] if m['type']=='key_on' and abs(m['cue_s']-(starts[1]-.105))<1e-7]
    r.pop('trace');r.pop('thumb_examples')
    return dict(mode=mode,index=i,gap_s=gap,direct=direct,repeat_lead=lead,summary=s,case=r,params=asdict(params),planned_starts=starts)
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('p1','short','thumb','out'):p.add_argument('--'+n,type=Path,required=True)
    p.add_argument('--seed',type=int,required=True);p.add_argument('--per',type=int,required=True)
    p.add_argument('--gaps',type=float,nargs='+',required=True);p.add_argument('--leads',type=float,nargs='+',default=[0.])
    p.add_argument('--direct',action='store_true');p.add_argument('--repeat',action='store_true')
    p.add_argument('--workers',type=int,default=4);a=p.parse_args()
    jobs=cases(a.seed,a.per,a.repeat);rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(a.p1,a.short,a.thumb)) as pool:
        for gap in a.gaps:
            for lead in a.leads:
                start=len(rows);rows.extend(pool.map(work,[(job,gap,a.direct,lead or None) for job in jobs]))
                b=rows[start:];print('direct',a.direct,'repeat',a.repeat,'lead',lead,'gap',gap,'pass',sum(x['summary']['rhythm_gate'] for x in b),'/',len(b),'deadline misses',sum(x['summary']['deadline_misses'] for x in b),flush=True)
                json_write(a.out,dict(source=provenance(),seed=a.seed,repeat=a.repeat,rows=rows,policy_hashes={n:sha256(getattr(a,n)) for n in ('p1','short','thumb')}))
if __name__=='__main__':main()
