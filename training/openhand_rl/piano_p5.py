"""P5 independent long continuous randomized moving-palm/key-load evaluation.

One physically simulated keyboard and hand instance throughout each run.
There are no resets between cue groups. Per-key gravitational counterweights
and static friction vary physically, not as a fake sensor or reward effect.
"""
from __future__ import annotations
import argparse,time,math
from dataclasses import asdict,replace
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import torch
from .piano import PianoKeyParams,piano_geometry
from .piano_p4 import FINGERS,KEY_MIN,KEY_MAX,MovingPiano,PARK,model,fixtures,run_groups,summarize
from .common import json_write,sha256,provenance
DEV_SEEDS=(20270118,)
FINAL_SEEDS=(20270119,20270120,20270121)
FINAL_GROUPS=112   # 2.70s / group, >=300 s in a single simulator episode

def scenario(seed,groups_n):
    rng=np.random.default_rng(seed)
    # Novel task succession, not replay of any training/dev episode.
    pool=[g for _,_,groups,_ in fixtures(seed+101,math.ceil(groups_n/2)) for g in groups]
    selected=rng.choice(len(pool),groups_n,replace=False)
    groups=[pool[int(i)] for i in selected]
    profiles={}
    for n in range(KEY_MIN,KEY_MAX+1):
        profiles[n]=PianoKeyParams(downweight_g=float(rng.uniform(44,56)),upweight_g=float(rng.uniform(20,30)),
            white_key_mass_kg=.035*float(rng.uniform(.92,1.08)),
            black_key_mass_kg=.022*float(rng.uniform(.92,1.08)),
            damping_Nm_s_per_rad=float(rng.uniform(.00125,.00175)))
    return groups,profiles

def splay_check():
    """Independent collision-checked open/close demonstration at lift height."""
    p=MovingPiano();degs=[np.array([0.,0.,0.,0.,0.]),np.array([.20,.10,0.,-.10,-.20]),
                          np.array([-.085,-.0425,0.,.0425,.085])]
    out=[];collision=wrong=0
    for mode,target in zip(("neutral","spread","close"),degs):
        for d,ang in enumerate(target):
            q=PARK.copy();q[0]=ang;p.set_digit(d,q)
        for _ in range(400):
            p.step();w,b,c,_=p.contacts({});wrong+=w;collision+=c
        tip=[p.data.site_xpos[p.tip[d]].tolist() for d in FINGERS]
        out.append({"mode":mode,"actual_splay_deg":[float(p.data.qpos[p.fq[d][0]]*180/math.pi) for d in FINGERS],
            "tip_lateral_span_mm":1000*(max(t[0] for t in tip)-min(t[0] for t in tip)),
            "tip_positions_m":tip,"cumulative_finger_contacts":collision,"cumulative_key_contacts":wrong})
    return {"modes":out,"finger_collision_samples":collision,"wrong_contacts":wrong,
            "success":bool(collision==0 and wrong==0 and out[1]["tip_lateral_span_mm"]>out[0]["tip_lateral_span_mm"]>out[2]["tip_lateral_span_mm"])}

NET=None
def init_worker(path):
    global NET
    torch.set_num_threads(1);NET=model()
    NET.load_state_dict(torch.load(path,map_location="cpu",weights_only=True));NET.eval()
def worker(job):
    seed,groups_n,record=job;groups,profiles=scenario(seed,groups_n)
    t0=time.perf_counter()
    r=run_groups(groups,NET,per_key_params=profiles,trace=record,trace_every=100)
    r["wall_seconds"]=time.perf_counter()-t0
    r["seed"]=seed;r["per_key_profiles"]={str(n):asdict(v) for n,v in profiles.items()}
    r["completed_press_count"]=len(r["targets"]);r["requested_press_count"]=sum(map(len,groups))
    r["accuracy"]=len(r["score"]["matches"])/(2*r["requested_press_count"])
    r["splay_range_deg"]=[float(min(t["actual_on_digit_q"][0] for t in r["targets"] if t["actual_on_digit_q"])*180/math.pi),
                          float(max(t["actual_on_digit_q"][0] for t in r["targets"] if t["actual_on_digit_q"])*180/math.pi)]
    r["actual_tip_span_mm_range"]=[float(min(t["actual_on_tip_span_mm"] for t in r["targets"] if t["actual_on_tip_span_mm"] is not None)),
                                    float(max(t["actual_on_tip_span_mm"] for t in r["targets"] if t["actual_on_tip_span_mm"] is not None))]
    r["long_gate"]=bool(r["sim_duration_s"]>=300 and r["accuracy"]>=.99 and r["success"] and
        r["completed_press_count"]==r["requested_press_count"])
    return r

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--policy",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);ap.add_argument("--suite",choices=("dev","test"),required=True)
    ap.add_argument("--workers",type=int,default=3);a=ap.parse_args()
    a.out.mkdir(parents=True,exist_ok=True)
    if (a.out/(a.suite+".json")).exists():raise FileExistsError(a.out)
    seeds,n=(DEV_SEEDS,24) if a.suite=="dev" else (FINAL_SEEDS,FINAL_GROUPS)
    results=[]
    with ProcessPoolExecutor(max_workers=min(a.workers,len(seeds)),initializer=init_worker,initargs=(a.policy,)) as pool:
        for r in pool.map(worker,[(s,n,a.suite=="test" and i==0) for i,s in enumerate(seeds)]):
            trace=r.pop("trace")
            if trace:json_write(a.out/f"long_trace_{r['seed']}.json",{"seed":r["seed"],"trace":trace,"events":r["events"],
                "scope":"100ms state sampling plus actual event timestamps (1ms); entire continuous run, no reset."})
            results.append(r)
            print("seed",r["seed"],"duration",r["sim_duration_s"],"presses",r["requested_press_count"],"accuracy",r["accuracy"],
                "peak",r["peak_N"],"wrong",r["wrong_contacts"],"inter",r["inter_finger_contacts"],"success",r["success"],flush=True)
    # P4 summarize expects episode-structure fields now present, plus long checks
    # and simulated elapsed time separately.
    summary=summarize(results)
    summary["continuous_sim_duration_s"]=[r["sim_duration_s"] for r in results]
    summary["long_gate_count"]=sum(r["long_gate"] for r in results)
    summary["accuracies"]=[r["accuracy"] for r in results]
    summary["splay_deg_range"]=[min(r["splay_range_deg"][0] for r in results),max(r["splay_range_deg"][1] for r in results)]
    summary["tip_span_mm_range"]=[min(r["actual_tip_span_mm_range"][0] for r in results),max(r["actual_tip_span_mm_range"][1] for r in results)]
    json_write(a.out/(a.suite+".json"),{"schema":"openhand.piano.p5.v1","suite":a.suite,"summary":summary,
        "policy_sha256":sha256(a.policy),"provenance":provenance(),"splay_check":splay_check(),
        "cases":results,"scope":"One continuous physical model per independent seed, 32 independently weighted keys, semantic+force learned digit policy with analytical wrist planner."})
    print(summary,flush=True)
if __name__=="__main__":main()
