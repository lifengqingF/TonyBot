"""Offline checks only. Report measured cues separately from simulated contacts."""
import csv
import json
from pathlib import Path
import sys
from .depth_audit import summarize


def at(samples, t, finger):
    history = [(s, r, points[finger]) for s, r, points in samples if r <= t and finger in points]
    if len(history)<3:
        return None
    s,r,xyz = history[-1]
    old,_,before = history[-3]
    return dict(capture=s,age=t-s,xyz=xyz,
                mm_s=[1000*(x-y)/(s-old) for x,y in zip(xyz,before)])


def review(path):
    row = summarize(path)
    r = json.loads(path.read_text())["rows"][0]
    cfg = r["config"]
    samples = cfg.get("observed_markers",{}).get("survey",[])
    expected = {(c["name"]+"_pad",c["midi"]) for c in r["task"]}
    wrong = [(i*.5,pad,int(key.split("_")[2])) for i,_,pad,key in r["contacts"]
             if key.startswith("piano_key_") and (pad,int(key.split("_")[2])) not in expected]
    onset = [round(e["time_s"]*1000,2) for e in r["events"] if e["type"]=="key_on"]
    row.update(permissions=cfg["permissions"],onset_ms=onset,
               first_wrong=min(wrong,default=None),last_step=max((v[1] for v in r["contacts"]),default=None),
               little4800=at(samples,4800,"little"),little4960=at(samples,4960,"little"),
               middle5700=at(samples,5700,"middle"),index6600=at(samples,6600,"index"),
               N_max=r["drive"]["tension_N"],N_min=r["drive"]["min_N"])
    return row


if __name__=="__main__":
    source = Path("artifacts/reduced18")
    paths = sorted(source.glob("steady-*/*.json"))+sorted(source.glob("span-fresh/*.json"))
    rows = [review(p) for p in paths]
    with open(sys.argv[1],"x",newline="") as out:
        writer = csv.DictWriter(out,fieldnames=list(rows[0]),lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    print(len(rows),sum(r["passed"] for r in rows))
