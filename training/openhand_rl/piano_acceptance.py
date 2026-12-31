"""Silent, non-repertoire probe independence/rearm acceptance fixture.

Physics timestamps at 1 ms; command controller updated on 50 ms grid.
A force-limited scripted reference is established before policy training.
This tests vertical probes, not reach/transfer of an articulated five-finger hand.
"""
from __future__ import annotations
import argparse
from pathlib import Path
from dataclasses import dataclass,asdict
from typing import Iterable
import collections
import numpy as np
import mujoco
from .piano import Piano,PianoKeyParams
from .common import json_write,provenance

NOTES=(60,62,64,65,67)
CONTROL_DT=.05
PHYSICS_DT=.001
LOAD_N=.75
SLEW_N=.35
EVENT_WINDOW_S=.25  # dev-only 20 isolated: on115–154ms, off128–166ms
CONTACT_CAP_N=4.0   # simulation acceptance budget, not actual piano/finger limit

@dataclass(frozen=True)
class Cue:
    midi:int
    on:float
    off:float

def cases(phase=0.):
    def c(n,a,b):return Cue(n,a+phase,b+phase)
    independent=[(f"single_{n}",[c(n,.191,.771)]) for n in NOTES]
    return [*independent,("double_same",[c(64,.182,.712),c(64,1.103,1.693)]),
        ("alternate_adjacent",[c(60,.196,.666),c(62,.816,1.336),c(60,1.503,2.033),c(62,2.196,2.716)]),
        ("idle",[])]

def match_events(cues,events,window=EVENT_WINDOW_S):
    """One-to-one match chronological expected transitions to actual same-key/type.
    No future trigger may satisfy earlier cue outside its window; idle/wrong
    notes and repetitions without a release are counted explicitly.
    """
    expected=sorted([{"midi":c.midi,"type":typ,"cue_s":t} for c in cues
                     for typ,t in (("key_on",c.on),("key_off",c.off))],key=lambda x:x["cue_s"])
    actual=sorted(events,key=lambda x:x["time_s"]);unused=set(range(len(actual)));matches=[];missing=[]
    for cue in expected:
        candidates=[j for j in sorted(unused) if actual[j]["midi"]==cue["midi"] and actual[j]["type"]==cue["type"]
             and -1e-9<=actual[j]["time_s"]-cue["cue_s"]<=window+1e-9]
        if not candidates:missing.append(cue);continue
        j=candidates[0];unused.remove(j);event=actual[j]
        matches.append({**cue,"actual_s":event["time_s"],"latency_ms":1000*(event["time_s"]-cue["cue_s"])})
    extras=[actual[j] for j in sorted(unused)]
    expected_midi={x["midi"] for x in expected}
    wrong=[x for x in extras if x["midi"] not in expected_midi]
    ticks=[m["latency_ms"] for m in matches]
    return {"expected":len(expected),"observed":len(actual),"matches":matches,"missing":missing,
        "extras":extras,"wrong_keys":wrong,
        "median_latency_ms":float(np.median(ticks)) if ticks else None,
        "p95_abs_latency_ms":float(np.percentile(np.abs(ticks),95)) if ticks else None}

def run_case(name,cues,load=.75,params=PianoKeyParams()):
    p=Piano(60,72,params=params,probe_notes=NOTES,dt=PHYSICS_DT)
    force={n:0. for n in NOTES};max_contact=0.;breach_samples=0;wrong_contact_samples=0
    max_depth={n:0. for n in p.notes};events_at=[]
    end=max([c.off for c in cues]+[.6])+.65
    for i in range(round(end/p.dt)):
        t=i*p.dt
        if i%round(CONTROL_DT/p.dt)==0:
            active={c.midi for c in cues if c.on<=t<c.off}
            for n in NOTES:
                target=load if n in active else 0.
                force[n]=float(np.clip(force[n]+np.clip(target-force[n],-SLEW_N,SLEW_N),0,load))
        new=p.step(probe_forces_N=force)
        # At actual contact, inspect all key-probe pairs and forces. Do not
        # derive a timing label from browser rendering or the control grid.
        peak=max(p._contact.values());max_contact=max(max_contact,peak)
        if peak>CONTACT_CAP_N:breach_samples+=1
        attribution={}
        for contact in p.data.contact:
            a,b=int(contact.geom1),int(contact.geom2)
            key=p.key_geoms.get(a,p.key_geoms.get(b))
            probe=p.probe_geom.get(a,p.probe_geom.get(b))
            if key is not None and probe is not None:attribution.setdefault(key,set()).add(probe)
        wrong=any(any(pr!=key for pr in prs) for key,prs in attribution.items())
        wrong_contact_samples+=int(wrong)
        for e in new:events_at.append({**e,"probes_touching":sorted(attribution.get(e["midi"],[])),"contact_force_N":p._contact[e["midi"]]})
        for n in p.notes:max_depth[n]=max(max_depth[n],p.depth_m(n)*1000)
    score=match_events(cues,events_at)
    rearmed=all(not p._pressed[n] and p.depth_m(n)<.001 for n in p.notes)
    ok=not(score["missing"] or score["extras"] or wrong_contact_samples or breach_samples) and rearmed
    return {"name":name,"load_N":load,"cues":[asdict(c) for c in cues],"success":bool(ok),
        "peak_contact_N":max_contact,"force_breach_samples":breach_samples,"wrong_contact_samples":wrong_contact_samples,
        "rearmed":bool(rearmed),"max_depth_mm":max_depth,"score":score,"events":events_at}

def evaluate():
    # Frozen before evaluation: same three new cue phases and load settings
    # for the scripted baseline and future learned-policy comparison.
    settings=[(.007,.72),(.023,.75),(.041,.78)]
    results=[run_case(name,cues,load) for phase,load in settings for name,cues in cases(phase)]
    on=[m["latency_ms"] for r in results for m in r["score"]["matches"] if m["type"]=="key_on"]
    off=[m["latency_ms"] for r in results for m in r["score"]["matches"] if m["type"]=="key_off"]
    summary={"cases":len(results),"successes":sum(r["success"] for r in results),
        "expected_events":sum(r["score"]["expected"] for r in results),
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
    return {"schema":"openhand.piano.acceptance.v1","summary":summary,
        "physics_dt_s":PHYSICS_DT,"control_dt_s":CONTROL_DT,"event_window_s":EVENT_WINDOW_S,"contact_cap_N":CONTACT_CAP_N,
        "probe_load_ramp_N_per_control_step":SLEW_N,"settings":[{"cue_phase_s":p,"load_N":f} for p,f in settings],
        "development_only":{"cases":20,"misses":0,"on_ms":[115,154],"off_ms":[128,166],"peak_N":3.70074},
        "provenance":provenance(),"cases":results,
        "scope":"Silent independent fixed vertical probes. No learned policies, no articulated-hand reach/transfer, no real key force safety validation."}
def main():
    pa=argparse.ArgumentParser(description=__doc__);pa.add_argument("--out",type=Path,required=True);a=pa.parse_args()
    if a.out.exists():raise FileExistsError(a.out)
    report=evaluate();json_write(a.out,report);print(report["summary"])
if __name__=="__main__":main()
