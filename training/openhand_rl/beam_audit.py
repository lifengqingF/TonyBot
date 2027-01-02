"""Compare delayed, latched observation rules against the offline return pair."""
from pathlib import Path
import json
import sys
import csv
import numpy as np
from .line_guard import Monitor
from .load_detector import Observer


def playback(packets,conservative,fault=None,at=6729):
    guard = Monitor(conservative)
    allowed = {}
    for row in packets:
        now = row[1]
        if now==at and fault:
            row = {"loss":None,"stale":[now-3,now,row[2]],"sat":[now-2,now,3000]}[fault]
        allowed[now] = guard.update(now,row)
    return allowed,guard.trip


def audit(p):
    r = json.loads(p.read_text())["rows"][0]
    b = r["config"]["beam"]
    t,up,down = np.array(b["offline"]).T
    low = np.minimum(up,down)
    zero = t[low==0]
    first = float(zero[0]) if zero.size else None
    obs = Observer()
    for row in r["config"]["pad_meter"]["rows"]:
        obs.receive(row[1],row)
        if obs.detected[1] is not None:
            break
    touch = next((a*.5 for a,_,name,_ in r["contacts"] if name=="index_pad"),None)
    cue = obs.detected[1]
    result = dict(file=p.name,touch=touch,cushion=cue,slack=first,
                  slack_ticks=len(zero),distal_zero_while_prox_positive=int(((down==0)&(up>0)).sum()),
                  proximal_zero_while_dist_positive=int(((up==0)&(down>0)).sum()),
                  min_in=min(up),min_out=min(down),overestimate=max(up-down),underestimate=max(down-up),
                  max_return=r["config"]["route"]["limits"]["index_flex_return_in_N"][1],
                  max_pull=r["config"]["route"]["limits"]["index_flex_pull_in_N"][1],
                  peak_N=r["peak_N"],pad=r["penetration_mm"],clip=r["clipped"],
                  drive_slack=r["drive"]["slack_steps"],strict=r["sustained"],faults=r["faults"])
    for prefix,mode in (("low_",False),("margin_",True)):
        ok,trip = playback(b["packets"],mode)
        # Hold each integer-ms decision for both half-ms physics samples.
        flag = np.array([ok.get(int(ms),False) for ms in t])
        active = (t>=6600)&(t<7800)
        accepted = bool(cue and not obs.tripped and ok[cue])
        window = active & (t>=cue) if accepted else np.zeros_like(active)
        result.update({prefix+k:v for k,v in dict(
            trip=trip,lead=first-trip if first is not None and trip is not None else None,
            at_contact_cue=accepted,continuous=bool(accepted and np.all(flag[window])),
            false_permit_ticks=int((active&flag&(low==0)).sum()),
            after_cue_false_ticks=int((window&flag&(low==0)).sum()),
            rejected_taut_ticks=int((active&~flag&(low>0)).sum())).items()})
    for fault in ("loss","stale","sat"):
        flags,stop = playback(b["packets"],True,fault)
        result[fault+"_blocked"] = stop is not None and stop<=6729 and not any(v for k,v in flags.items() if k>=6729)
        result[fault+"_testable"] = stop==6729 and flags[6728] and ok[6729]
    return result


if __name__=="__main__":
    rows = [audit(p) for group in sys.argv[2:] for p in sorted(Path("artifacts/reduced18",group).glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        table = csv.DictWriter(out,list(rows[0]),lineterminator="\n")
        table.writeheader()
        table.writerows(rows)
    print(len(rows))
