"""T5 continuous final hand validation with independently randomized physical keys.

Each case is one MovingPiano instance and uninterrupted physics clock. Frozen
seed partitions support two-machine independent evaluation without sharing
model state. User-facing acceptance is >=99% exact events, >=300s, completed
targets, no unintended collision or cap breach, full rearm; keep T4 strict
motion and sync requirements. No music or audio.
"""
from __future__ import annotations
import argparse,math,time
from dataclasses import asdict
from pathlib import Path
import numpy as np
import torch
from .piano import PianoKeyParams
from .piano_p4 import KEY_MIN,KEY_MAX,run_groups
from .piano_thumb_t4 import fixtures,t4_summary,load
from .common import json_write,sha256,provenance

DEV_SEED=20270144
FINAL_SEEDS=(20270145,20270146,20270147)
FINAL_GROUPS=160
DEV_GROUPS=30

def scenario(seed,count):
    rng=np.random.default_rng(seed)
    pool=[g for _,_,groups,_ in fixtures(seed+101,math.ceil(count/2)) for g in groups]
    selected=rng.choice(len(pool),count,replace=False)
    groups=[pool[int(i)] for i in selected]
    profiles={}
    for n in range(KEY_MIN,KEY_MAX+1):
        profiles[n]=PianoKeyParams(downweight_g=float(rng.uniform(44,56)),
          upweight_g=float(rng.uniform(20,30)),white_key_mass_kg=.035*float(rng.uniform(.92,1.08)),
          black_key_mass_kg=.022*float(rng.uniform(.92,1.08)),damping_Nm_s_per_rad=float(rng.uniform(.00125,.00175)))
    return groups,profiles

def execute(seed,count,p1,short,thumb,trace=False,camera_monitor=None):
    groups,profiles=scenario(seed,count)
    t0=time.perf_counter()
    r=run_groups(groups,p1,opposed_thumb=True,thumb_net=thumb,short_net=short,
          adaptive_geometry=True,adaptive_motion=True,per_key_params=profiles,trace=trace,trace_every=100,camera_monitor=camera_monitor)
    elapsed=time.perf_counter()-t0
    requested=sum(map(len,groups));exact=len(r["score"]["matches"])
    accuracy=exact/(2*requested)
    targets=r["targets"]
    gate=bool(r["sim_duration_s"]>=300. and accuracy>=.99 and len(targets)==requested
        and r["success"] and not(r["wrong_contacts"] or r["nonpad_contacts"] or r["inter_finger_contacts"]
            or r["force_breach_samples"] or r["score"]["extras"]) and r["rearmed"])
    r["seed"]=seed;r["per_key_profiles"]={str(n):asdict(v) for n,v in profiles.items()}
    r["requested_press_count"]=requested;r["completed_press_count"]=len(targets)
    r["accuracy"]=accuracy;r["long_gate"]=gate;r["wall_seconds"]=elapsed
    r["sim_seconds_per_wall_second"]=r["sim_duration_s"]/elapsed
    return r

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument("--p1",type=Path,required=True)
    ap.add_argument("--short",type=Path,required=True);ap.add_argument("--thumb",type=Path,required=True)
    ap.add_argument("--out",type=Path,required=True);ap.add_argument("--seed",type=int,required=True)
    ap.add_argument("--trace",action="store_true");ap.add_argument("--camera-port",type=int);ap.add_argument("--camera-wait",type=float,default=0.);a=ap.parse_args()
    if a.seed not in (DEV_SEED,*FINAL_SEEDS):raise ValueError("unregistered seed")
    a.out.mkdir(parents=True,exist_ok=True);path=a.out/("seed_"+str(a.seed)+".json")
    if path.exists():raise FileExistsError(path)
    torch.set_num_threads(1)
    monitor=None
    try:
        if a.camera_port is not None:
            from .camera_stream import CameraMonitor
            monitor=CameraMonitor(port=a.camera_port)
            print("Live local training camera:",monitor.url,"(off by default)",flush=True)
            if a.camera_wait>0:monitor.wait_until_enabled(a.camera_wait)
        r=execute(a.seed,DEV_GROUPS if a.seed==DEV_SEED else FINAL_GROUPS,
            load(a.p1),load(a.short),load(a.thumb),trace=a.trace,camera_monitor=monitor)
    finally:
        if monitor is not None:monitor.close()
    trace=r.pop("trace");r.pop("thumb_examples",None)
    summary=t4_summary([r]);summary.update({"continuous_sim_duration_s":r["sim_duration_s"],
        "accuracy":r["accuracy"],"long_gate":r["long_gate"],"strict_all_motion_success":r["success"],
        "requested_press_count":r["requested_press_count"],"completed_press_count":r["completed_press_count"],
        "sim_seconds_per_wall_second":r["sim_seconds_per_wall_second"],"wall_seconds":r["wall_seconds"],
        "average_individual_press_events_per_sim_second":r["requested_press_count"]/r["sim_duration_s"]})
    meta={"schema":"openhand.thumb.t5.v1","seed":a.seed,"summary":summary,"source":provenance(),
       "p1_sha256":sha256(a.p1),"short_sha256":sha256(a.short),"thumb_sha256":sha256(a.thumb),
       "case":r,"scope":"One uninterrupted 25-axis physical simulator, all 32 per-key loads physically varied, actual contacts, analytic palm motion and three learned digit policies. No acoustic or real hardware."}
    json_write(path,meta)
    if trace:
        # Exact on/off events retained separately, compact 100ms state samples
        # plus frames at physical event boundaries.
        json_write(a.out/f"T5_long_trace_{a.seed}.json",{"schema":"openhand.thumb.t5.trace.v1","seed":a.seed,
            "summary":summary,"trace":trace,"events":r["events"]})
    print(summary,flush=True)
if __name__=="__main__":main()
