"""Air reversal estimates from delayed observations. No contact classifier."""
import csv
import json
import sys
from pathlib import Path
import numpy as np


def features(rows,frames,start,sign):
    # Use already delivered telemetry and a pre-turn median of relative height.
    x = np.asarray(rows)
    if not np.all(x[:,6]) or not np.all(np.diff(x[:,0])==1) or not np.all(x[:,1]==x[:,0]+3):
        return None
    pitch = 4.4*np.unwrap(x[:,2]*np.pi/8192)
    at = {t:i for i,t in enumerate(x[:,0])}
    visible = [(t,r,f["index"][2]-f["middle"][2]) for t,r,f in frames
               if "index" in f and "middle" in f and 0<=r-t<=40]
    baseline = [z for t,r,z in visible if start-80<=t<start and r<=start]
    if len(baseline)<2:
        return None
    origin = np.median(baseline)
    samples = []
    for t,r,z in visible:
        if not start<=t<start+440:
            continue
        samples.append((t,r,(origin-z)*sign))
        if len(samples)>=2 and samples[-2][0]==t-20 and min(samples[-2][2],samples[-1][2])>=1.:
            first = samples[-2][0]
            i,j = at[start],at[first]
            return dict(first_ms=first,confirmed_ms=r,delta_mm=sign*(pitch[j]-pitch[i]),
                        travel_mm=float(np.abs(np.diff(pitch[i:j+1])).sum()),
                        current_A=x[j,3],change_mm=samples[-2][2])
    return None


def audit(path):
    row = json.loads(path.read_text())["rows"][0]
    c = row["config"]
    rev = c["reverse"]
    frames = c["observed_markers"]["survey"]
    gaps = [t for t in range(1300,3420,20) if not any(s==t and "index" in f and "middle" in f for s,_,f in frames)]
    v = [a for a,b in c["semantic"]["samples"] if 1300<=a["views"][0]["capture_ms"]<3420]
    unseen = [sum(not any(item["label"]=="index" and item["status"]=="visible"
                          for item in packet["views"][j]["features"]) for packet in v) for j in range(3)]
    tag = path.stem.split("-")[-1]
    for start,sign in ((1600,1),(2050,-1),(2500,1),(2950,-1)):
        hit = features(rev["rows"],frames,start,sign)
        yield dict(file=path.name,variant=tag,start=start,missing=gaps,not_visible=unseen,
                   stop=rev["stop"],contacts=len(row["contacts"]),events=len(row["events"]),
                   closest_mm=1000*rev.get("nearest_m",[float("nan")])[0],
                   low_N=c["route"]["limits"]["index_flex_return_in_N"][0],
                   slack=row["drive"]["slack_steps"],clip=row["clipped"],limit=row["limit"],
                   faults=row["faults"],status="UNKNOWN",**(hit or {}))


if __name__=="__main__":
    rows = [r for group in sys.argv[2:] for p in sorted(Path("artifacts/reduced18",group).glob("*.json"))
            for r in audit(p)]
    fields = list(dict.fromkeys(k for row in rows for k in row))
    with open(sys.argv[1],"x",newline="") as out:
        w = csv.DictWriter(out,fields,lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    print(len(rows))
