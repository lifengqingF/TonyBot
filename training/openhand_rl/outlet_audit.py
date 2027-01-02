"""Two synchronized clocks, independent measured return reactions. Shadow only."""
from math import sqrt
from pathlib import Path
import csv
import json
import sys
import numpy as np
from .load_detector import Observer


def compare(base,outlet,forecast,inject=None):
    from collections import deque
    up,down = deque(maxlen=5),deque(maxlen=5)
    active = {}
    fault = None
    # Pair by delivery time; proximal sample is 1 ms newer.
    streams = [{q[1]:q for q in rows} for rows in (base,outlet)]
    for now in range(6403,7901):
        pair = [s.get(now) for s in streams]
        if inject and now==6729:
            j,mode = inject
            pair[j] = {"lost":None,"late":[now-5,now,100],"full":[now-2-j,now,3000]}[mode]
        if any(q is None or q[0]!=now-2-j or q[1]!=now or not -50<q[2]<(3000,2000)[j]
               for j,q in enumerate(pair)):
            fault = fault or now
        if fault is None:
            up.append(pair[0][2]/(50*sqrt(2)))
            down.append(pair[1][2]/50)
            if len(up)==5:
                for samples,floor,delay in ((up,.15,4),(down,.25,5)):
                    margin = max(0.,samples[0]-samples[-1])*delay/4 if forecast else 0.
                    if samples[-1]<=floor+margin:
                        fault = now
        active[now] = fault is None and len(up)==5
    return active,fault


def audit(p):
    row = json.loads(p.read_text())["rows"][0]
    c = row["config"]
    base,outlet = c["beam"]["packets"],c["outlet"]["packets"]
    sensor = Observer()
    for packet in c["pad_meter"]["rows"]:
        sensor.receive(packet[1],packet)
        if sensor.detected[1]:
            break
    cue = sensor.detected[1]
    result = dict(file=p.name,cue=cue,faults=row["faults"],strict=row["sustained"],
                  physical_slack=row["drive"]["slack_steps"],pad=row["penetration_mm"],peak=row["peak_N"])
    times,left,right = np.array(c["beam"]["offline"]).T
    zero = (np.minimum(left,right)==0)&(times>=6600)&(times<7800)
    first = times[zero][0] if zero.any() else None
    result.update(first=first,zero=int(zero.sum()))
    for name,flag in (("flat",False),("rate",True)):
        active,trip = compare(base,outlet,flag)
        permitted = np.array([active.get(int(t),False) for t in times])
        allow = bool(cue and active[cue])
        result.update({name+"_"+k:v for k,v in dict(
            trip=trip,lead=first-trip if first and trip else None,
            false_ticks=int((zero&permitted).sum()),at_cue=allow,
            after_cue=int((zero&permitted&(times>=cue)).sum()) if allow else 0,
            through_6900=bool(allow and (trip is None or trip>6900)),
            through_release=bool(allow and (trip is None or trip>=7800))).items()})
    result["testable"] = active[6729]
    for j in range(2):
        for mode in ("lost","late","full"):
            states,stop = compare(base,outlet,True,(j,mode))
            result[str(j)+mode] = stop==6729 and not any(v for k,v in states.items() if k>=6729)
    return result


if __name__=="__main__":
    rows = [audit(p) for p in sorted(Path("artifacts/reduced18/beam-pair").glob("*.json"))]
    with open(sys.argv[1],"x",newline="") as out:
        w = csv.DictWriter(out,list(rows[0]),lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows))
