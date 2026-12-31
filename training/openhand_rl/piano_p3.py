"""P3 fixed-palm five articulated digits: random single and concurrent key tasks.

Uses the P1 learned depth policy independently on each digit; numeric task
scheduler specifies cues. This is a parallel palmar arrangement, not an
opposed-thumb human model, and no repertoire/audio is generated.
"""
from __future__ import annotations
import argparse
from pathlib import Path
from dataclasses import asdict
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import torch
from .piano_p2 import trial,summarize,BASE_Y,BASE_Z,Cue,model
from .piano_p1_train import LEVELS,BANDS
from .piano import PianoKeyParams
from .common import json_write,sha256,provenance

NOTES=(60,62,64,65,67)
MODES=("random_single","random_mixed","five_repeat","variable_speed")
DEV_SEED=20270113
TEST_SEED=20270114
NET=None

def make_cases(seed,per_mode):
    rng=np.random.default_rng(seed);cases=[]
    for mode in MODES:
        for index in range(per_mode):
            if mode=="variable_speed":level=index%3
            elif mode=="random_mixed":level=1+index%2
            else:level=2
            speed=float(LEVELS[level]*rng.uniform(.96,1.04))
            t=float(rng.uniform(.131,.236));cues=[]
            if mode=="random_single":groups=[1]*10
            elif mode=="five_repeat":groups=[5]*8
            else:groups=rng.permutation([1,2,3,4,5]*2).tolist()
            for n in groups:
                if mode=="five_repeat":
                    keys=NOTES;hold=float(rng.uniform(.152,.168));interval=.25
                else:
                    keys=tuple(sorted(rng.choice(NOTES,n,replace=False).tolist()))
                    # Slow strikes need enough duration to cross the physical
                    # threshold before release; randomized gap still re-arms.
                    h=(.32,.22,.16)[level]
                    hold=float(h+rng.uniform(-.008,.008))
                    interval=hold+float(rng.uniform(.095,.14))
                cues.extend(Cue(int(k),t,t+hold) for k in keys);t+=interval
            kw={"params":PianoKeyParams(downweight_g=float(rng.uniform(47.5,52.5)),
                    upweight_g=float(rng.uniform(23.75,26.25))),
                "speed":speed,"base_y":BASE_Y+float(rng.uniform(-.0007,.0007)),
                "base_z":BASE_Z+float(rng.uniform(-.0007,.0007))}
            cases.append((mode,index,level,cues,kw))
    return cases

def rearm_gap(cues,score):
    # For every re-used digit, map the release to its exact preceding cue
    # and verify release threshold strictly before next command onset.
    off={(m["midi"],round(m["cue_s"],9)):m["actual_s"] for m in score["matches"] if m["type"]=="key_off"}
    gaps=[]
    for n in NOTES:
        seq=sorted([c for c in cues if c.midi==n],key=lambda c:c.on)
        for before,after in zip(seq,seq[1:]):
            t=off.get((n,round(before.off,9)))
            if t is None:return None
            gaps.append(1000*(after.on-t))
    return float(min(gaps)) if gaps else None

def init_worker(path):
    global NET
    torch.set_num_threads(1);NET=model()
    NET.load_state_dict(torch.load(path,map_location="cpu",weights_only=True));NET.eval()
def work(job):
    mode,index,level,cues,kw=job
    r=trial(cues,NET,notes=NOTES,**kw)
    gap=rearm_gap(cues,r["score"])
    v=[e["velocity_mm_s"] for e in r["events"] if e["type"]=="key_on"]
    lo,hi=BANDS[level]
    return {"mode":mode,"index":index,"level":level,"cues":[asdict(c) for c in cues],
        "settings":{**kw,"params":asdict(kw["params"])},
        **{k:v for k,v in r.items() if k!="trace"},
        "success":bool(r["success"] and (gap is None or gap>=0.)),
        "min_rearm_gap_ms":gap,"velocity_band_passes":sum(lo<=x<hi for x in v),
        "velocity_on_count":len(v)}

def p3_summary(rows):
    s=summarize(rows)
    s["peak_total_contact_N"]=max(r["peak_total_N"] for r in rows)
    s["minimum_repeat_release_gap_ms"]=min((r["min_rearm_gap_ms"] for r in rows
                                            if r["min_rearm_gap_ms"] is not None),default=None)
    s["velocity_band_passes"]=sum(r["velocity_band_passes"] for r in rows)
    s["velocity_on_count"]=sum(r["velocity_on_count"] for r in rows)
    phase=[0]*5;groups={str(n):0 for n in range(1,6)}
    on_by_note={n:[] for n in NOTES};sync_group_latencies={n:[] for n in NOTES}
    for r in rows:
        cue_counts={}
        for c in r["cues"]:cue_counts[round(c["on"],7)]=cue_counts.get(round(c["on"],7),0)+1
        for t,sz in cue_counts.items():
            phase[int((t*1000)%5)]+=1;groups[str(sz)]+=1
        for m in r["score"]["matches"]:
            if m["type"]=="key_on":
                on_by_note[m["midi"]].append(m["latency_ms"])
                if cue_counts[round(m["cue_s"],7)]>1:sync_group_latencies[m["midi"]].append(m["latency_ms"])
    s["phase_bins_0_to_4ms"]=phase;s["group_sizes"]=groups
    def stat(d):
        return {str(n):{"count":len(x),"min_ms":min(x) if x else None,
                        "median_ms":float(np.median(x)) if x else None,"max_ms":max(x) if x else None}
                for n,x in d.items()}
    s["per_digit_on_latency"]=stat(on_by_note);s["simultaneous_cue_latency"]=stat(sync_group_latencies)
    return s

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--policy",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);ap.add_argument("--suite",choices=("dev","test"),required=True)
    ap.add_argument("--workers",type=int,default=6);a=ap.parse_args()
    if a.out.exists():raise FileExistsError(a.out)
    seed,number=(DEV_SEED,6) if a.suite=="dev" else (TEST_SEED,25)
    cases=make_cases(seed,number);rows=[]
    with ProcessPoolExecutor(max_workers=a.workers,initializer=init_worker,initargs=(a.policy,)) as pool:
        for r in pool.map(work,cases,chunksize=1):
            rows.append(r)
            if len(rows)%10==0:print(len(rows),"/",len(cases),flush=True)
    summary=p3_summary(rows);by_mode={m:p3_summary([r for r in rows if r["mode"]==m]) for m in MODES}
    json_write(a.out,{"schema":"openhand.piano.p3.v1","suite":a.suite,"seed":seed,
        "policy_sha256":sha256(a.policy),"summary":summary,"by_mode":by_mode,
        "provenance":provenance(),"cases":rows,"scope":"Fixed palm, 5 parallel jointed fingers; P1 policy reused, deterministic scheduler; nominal simulation only."})
    print(summary,{m:{k:v for k,v in x.items() if k in ("trials","full_success","commanded_presses","matched_events","peak_N","peak_total_contact_N","max_sync_skew_ms","minimum_repeat_release_gap_ms","velocity_band_passes","velocity_on_count")} for m,x in by_mode.items()},flush=True)
if __name__=="__main__":main()
