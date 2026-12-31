"""T6: continuous physical wrist shifts between timed numeric key phrases.
Each phrase's beat grid is fixed once spatially prepared. No score or audio.
The three trained digit policies are frozen; the scheduler is analytic.
"""
from __future__ import annotations
import argparse, math
from pathlib import Path
from dataclasses import asdict
import numpy as np
import torch
from .piano import PianoKeyParams,piano_geometry
from .piano_p4 import run_groups
from .piano_thumb_t4 import load
from .common import json_write,sha256,provenance
DEV=20270148
TEST=20270149
def scenario(seed,phrases):
    rng=np.random.default_rng(seed)
    whites=[k.midi for k in piano_geometry(48,79) if k.white]
    groups=[];patterns=[]
    for i in range(phrases):
        j=int(rng.integers(1,len(whites)-5));yaw=float(rng.choice([-1,1])*rng.uniform(.17,.26))
        notes=whites[j:j+5]
        groups.append([(d,n,yaw,.12) for d,n in enumerate(notes)])
        beat=float(rng.choice([.30,.34,.38]));pattern=[]
        for k in range(8):
            selected=list(range(5)) if k==0 else sorted(map(int,rng.choice(5,int(rng.integers(1,5)),replace=False)))
            pattern.append((k*beat,.16,selected))
        patterns.append(pattern)
    profiles={n:PianoKeyParams(downweight_g=float(rng.uniform(44,56)),upweight_g=float(rng.uniform(20,30))) for n in range(48,80)}
    return groups,patterns,profiles
def analyze(r):
    lookup={}
    for t in r['beat_targets']:
        for typ,name in [('key_on','on'),('key_off','off')]:
            lookup[(t['midi'],typ,round(t['command_'+name],7))]=t[name]
    err={'key_on':[],'key_off':[]}
    for m in r['score']['matches']:
        k=(m['midi'],m['type'],round(m['cue_s'],7))
        if k in lookup:err[m['type']].append(1000*(m['actual_s']-lookup[k]))
    def stat(e):
        return dict(count=len(e),median_ms=float(np.median(e)) if e else None,p95_abs_ms=float(np.percentile(np.abs(e),95)) if e else None,max_abs_ms=float(max(np.abs(e))) if e else None)
    on=stat(err['key_on']);off=stat(err['key_off'])
    gate=bool(r['success'] and on['count']==off['count']==len(r['beat_targets']) and on['p95_abs_ms']<=20 and on['max_abs_ms']<=35 and off['p95_abs_ms']<=20 and off['max_abs_ms']<=35)
    return dict(physical_success=r['success'],rhythm_gate=gate,presses=len(r['beat_targets']),on=on,off=off,sim_seconds=r['sim_duration_s'],sync_ms=r['max_group_sync_ms'],peak_N=r['peak_N'],phase_count=len(r['phrase_windows']))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('p1','short','thumb','out'):p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--seed',type=int,choices=(DEV,TEST),required=True);p.add_argument('--phrases',type=int,required=True)
    a=p.parse_args();torch.set_num_threads(1);groups,patterns,profiles=scenario(a.seed,a.phrases)
    r=run_groups(groups,load(a.p1),opposed_thumb=True,thumb_net=load(a.thumb),short_net=load(a.short),adaptive_motion=True,adaptive_geometry=True,per_key_params=profiles,timed_phrases=patterns)
    r.pop('trace');r.pop('thumb_examples');s=analyze(r)
    s['requested_presses']=sum(len(g[2]) for pat in patterns for g in pat)
    s['rhythm_gate']=s['rhythm_gate'] and s['requested_presses']==s['presses'] and s['phase_count']==len(groups)
    json_write(a.out,dict(source=provenance(),seed=a.seed,summary=s,case=r,profiles={n:asdict(x) for n,x in profiles.items()},policy_hashes={k:sha256(getattr(a,k)) for k in ('p1','short','thumb')}))
    print(s,flush=True)
if __name__=='__main__':main()
