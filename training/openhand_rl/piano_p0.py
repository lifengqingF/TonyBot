"""P0: bounded semantic/force probe controller and frozen acceptance run.

Actual physical contacts only; no audio or musical repertoire. The 1 ms
event matcher and 4 N simulation cap are imported unchanged from the original
fixture. This is a deterministic teacher/servo, NOT a trained neural policy.
"""
from __future__ import annotations
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from pathlib import Path
import numpy as np
from .common import json_write,provenance
from .piano import Piano,PianoKeyParams
from .piano_acceptance import (
    NOTES,PHYSICS_DT,EVENT_WINDOW_S,CONTACT_CAP_N,Cue,cases,match_events,
)
CONTROL_DT=.01
DAMPING_N_S_M=2.
FORCE_TAPER_START_N=3.
FORCE_TAPER_GAIN=.2
FINAL_SEED=20270106
FINAL_EPISODES=200
PRESSES_PER_EPISODE=5

def command(load,active,tip_velocity,contact_force):
    """Downward-only loading with velocity feedback and force soft guard.

    Actual contact force remains unmodified for acceptance. A simulator peak
    over the cap is a failure even when the subsequent command goes to zero.
    """
    if not active:return 0.
    return float(np.clip(load-DAMPING_N_S_M*max(0.,tip_velocity)
        -FORCE_TAPER_GAIN*max(0.,contact_force-FORCE_TAPER_START_N),0.,load))

def run_case(name,cues,load,params=PianoKeyParams()):
    p=Piano(60,72,params,probe_notes=NOTES,dt=PHYSICS_DT)
    force={n:0. for n in NOTES};peak=0.;breach=wrong=0
    events_at=[];end=max([c.off for c in cues]+[.6])+.65
    for i in range(round(end/p.dt)):
        t=i*p.dt
        if i%round(CONTROL_DT/p.dt)==0:
            active={c.midi for c in cues if c.on<=t<c.off}
            for n in NOTES:
                force[n]=command(load,n in active,p.data.qvel[p.probe_daddr[n]],p._contact[n])
        new=p.step(probe_forces_N=force)
        force_now=max(p._contact.values())
        peak=max(peak,force_now);breach+=int(force_now>CONTACT_CAP_N)
        attribution={}
        for contact in p.data.contact:
            a,b=int(contact.geom1),int(contact.geom2)
            key=p.key_geoms.get(a,p.key_geoms.get(b));probe=p.probe_geom.get(a,p.probe_geom.get(b))
            if key is not None and probe is not None:attribution.setdefault(key,set()).add(probe)
        wrong+=int(any(any(probe!=key for probe in probes) for key,probes in attribution.items()))
        for e in new:events_at.append({**e,"probes_touching":sorted(attribution.get(e["midi"],[])),
            "contact_force_N":p._contact[e["midi"]]})
    score=match_events(cues,events_at);rearmed=all(not p._pressed[n] and p.depth_m(n)<.001 for n in p.notes)
    ok=not(score["missing"] or score["extras"] or breach or wrong) and rearmed
    return {"name":name,"load_N":load,"params":asdict(params),"cues":[asdict(c) for c in cues],
        "success":bool(ok),"peak_contact_N":peak,"force_breach_samples":breach,
        "wrong_contact_samples":wrong,"rearmed":bool(rearmed),"score":score,"events":events_at}

def _job(args):return run_case(*args)
def frozen_jobs():
    """1000 non-musical random isolated presses, each with a release.
    Independent randomized command-grid alignment, order and hold/gap, nominal
    down/up weight and commanded load. Every episode starts settled and is
    checked for final rearm. No tuning on this suite."""
    rng=np.random.default_rng(FINAL_SEED)
    jobs=[]
    for i in range(FINAL_EPISODES):
        # Repetition is intentional; includes successive same probe.
        order=rng.choice(NOTES,PRESSES_PER_EPISODE,replace=True)
        t=float(rng.uniform(.13,.24));cues=[]
        for n in order:
            off=t+float(rng.uniform(.33,.54));cues.append(Cue(int(n),t,off))
            t=off+float(rng.uniform(.27,.40))
        load=float(rng.uniform(.72,.81))
        jobs.append((f"nominal_{i:03d}",cues,load,PianoKeyParams()))
    return jobs

def old_jobs():
    return [(f"regression_{name}_{phase}",cues,load,PianoKeyParams())
        for phase,load in [(.007,.72),(.023,.75),(.041,.78)] for name,cues in cases(phase)]

def summarize(results):
    on=[m["latency_ms"] for r in results for m in r["score"]["matches"] if m["type"]=="key_on"]
    off=[m["latency_ms"] for r in results for m in r["score"]["matches"] if m["type"]=="key_off"]
    pressed=sum(len(r["cues"]) for r in results)
    return {"cases":len(results),"successes":sum(r["success"] for r in results),
        "commanded_presses":pressed,"expected_events":sum(r["score"]["expected"] for r in results),
        "matched_events":sum(len(r["score"]["matches"]) for r in results),
        "missing_events":sum(len(r["score"]["missing"]) for r in results),
        "extra_events":sum(len(r["score"]["extras"]) for r in results),
        "wrong_key_events":sum(len(r["score"]["wrong_keys"]) for r in results),
        "wrong_contact_samples":sum(r["wrong_contact_samples"] for r in results),
        "force_breach_samples":sum(r["force_breach_samples"] for r in results),
        "peak_contact_N":max(r["peak_contact_N"] for r in results),
        "all_rearmed":all(r["rearmed"] for r in results),
        "on_median_ms":float(np.median(on)),"on_p95_ms":float(np.percentile(on,95)),
        "off_median_ms":float(np.median(off)),"off_p95_ms":float(np.percentile(off,95))}

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--out",type=Path,required=True);cli.add_argument("--suite",choices=["regression","nominal"],required=True)
    cli.add_argument("--workers",type=int,default=4);a=cli.parse_args()
    if a.out.exists():raise FileExistsError(a.out)
    jobs=old_jobs() if a.suite=="regression" else frozen_jobs()
    results=[]
    with ProcessPoolExecutor(max_workers=a.workers) as pool:
        for r in pool.map(_job,jobs,chunksize=2):
            results.append(r)
            if len(results)%20==0:print(len(results),"/",len(jobs),flush=True)
    report={"schema":"openhand.piano.p0.v1","suite":a.suite,"summary":summarize(results),
       "seed":FINAL_SEED if a.suite=="nominal" else None,"physics_dt_s":PHYSICS_DT,
       "control_dt_s":CONTROL_DT,"event_window_s":EVENT_WINDOW_S,"contact_cap_N":CONTACT_CAP_N,
       "controller":{"damping_N_s_per_m":DAMPING_N_S_M,"force_taper_start_N":FORCE_TAPER_START_N,
                     "force_taper_gain":FORCE_TAPER_GAIN},"provenance":provenance(),"cases":results,
       "scope":"Deterministic fixed vertical probe controller; no neural policy or articulated hand."}
    json_write(a.out,report);print(report["summary"],flush=True)
if __name__=="__main__":main()
